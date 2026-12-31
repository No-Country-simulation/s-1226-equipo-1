# Usuarios e invitaciones: paso a paso

En Ediflow nadie se registra solo. Un admin **invita** a una persona por email y esa persona **activa** su cuenta con el link que recibe. El admin decide el rol y las asignaciones; la persona elige su username y su contraseña.

Este documento explica cómo está construido ese flujo y por qué. Los roles y permisos están en [3-usuarios-y-roles.md](./3-usuarios-y-roles.md) y el login en [9-autenticacion-jwt.md](./9-autenticacion-jwt.md).

## El flujo completo

```text
Admin                          Backend                               Persona invitada
  │ POST /api/invitations/        │                                         │
  │ email, rol, edificios ──────► │ guarda la invitación (hash del token)   │
  │                               │ manda el mail con el link ────────────► │
  │                               │                                         │
  │                               │ ◄──── POST /api/invitations/activate/ ──│
  │                               │       token, username, nombre, clave    │
  │                               │ crea la cuenta y gasta la invitación    │
  │                               │                                         │
  │                               │ ◄──────────── POST /api/auth/login/ ────│
```

| Endpoint | Quién puede | Qué hace |
|----------|-------------|----------|
| `GET /api/users/` | Admin | Lista las cuentas |
| `GET /api/users/<id>/` | Admin | Detalle de una cuenta |
| `PATCH` o `PUT /api/users/<id>/` | Admin | Cambia rol, edificios y unidades |
| `POST /api/invitations/` | Admin | Crea la invitación y manda el mail |
| `POST /api/invitations/activate/` | Cualquiera con un token válido | Crea la cuenta |

## Probarlo desde Swagger

No hace falta el frontend ni un servidor de mail: en desarrollo, Django **imprime el mail en la terminal** del `runserver`.

1. Levantar la base y el servidor:

   ```bash
   cd backend
   cp .env.example .env    # solo la primera vez
   docker compose up -d
   uv run python manage.py migrate
   uv run python manage.py runserver
   ```

2. Si todavía no hay un admin, crearlo con `uv run python manage.py createsuperuser` y rol `admin`.
3. Abrir `http://127.0.0.1:8000/api/schema/swagger-ui/`, ejecutar `POST /api/auth/login/` y copiar el `access`.
4. Pegarlo en **Authorize**. Vence a los 5 minutos: si después aparece un 401, repetir el login.
5. Ejecutar `POST /api/invitations/`:

   ```json
   { "email": "maria@example.com", "role": "resident" }
   ```

6. En la terminal del servidor, buscar el link del mail y **limpiar el token** (ver abajo).
7. Ejecutar `POST /api/invitations/activate/`:

   ```json
   {
     "token": "<token copiado>",
     "username": "maria",
     "first_name": "Maria",
     "last_name": "Lopez",
     "password": "una-clave-larga-81"
   }
   ```

8. Responde 201. Ya se puede hacer login con `maria@example.com` y esa contraseña.

El mail se imprime solo si el `.env` no define otro `EMAIL_BACKEND`.

### Limpiar el token de la terminal

La terminal muestra el mail codificado para viajar por internet (*quoted-printable*): el signo `=` aparece como `=3D` y las líneas largas se cortan con un `=` al final.

```text
http://localhost:5173/activate?token=3DpQWHabc...TP85=
CCOPU
```

1. Borrar el `3D` que quedó pegado después de `token=`.
2. Borrar el `=` del final de la línea y unirla con la siguiente.

El token queda `pQWHabc...TP85CCOPU`. Un token nunca contiene `=`; si quedó alguno, falta limpiarlo. Copiado sin limpiar, la API responde "La invitación no es válida.".

Esto pasa solo al mirar el mail en la terminal. Un cliente de correo lo decodifica y el link funciona con un clic.

## Paso 1: administrar usuarios

`UserListView` y `UserDetailView` usan `UserAdminSerializer` y piden el permiso `manage_users`, que solo tiene el rol `admin`:

```python
def get_permissions(self):
    return [HasAppPermission(Permission.MANAGE_USERS)]
```

| Decisión | Por qué |
|----------|---------|
| `username` y `email` son de solo lectura | Identifican a la persona. El admin administra el acceso, no la identidad |
| No hay `POST` | Las cuentas nacen únicamente de una invitación |
| No hay `DELETE` | No se borran cuentas por esta vía |
| `buildings` y `units` conservan la entrada compatible | El administrador reemplaza asignaciones dentro de sus edificios; las asignaciones de otros edificios se preservan y no se devuelven |

### Alcance y coherencia de asignaciones

Las asignaciones que modifica un administrador quedan limitadas a sus propios edificios. La API rechaza con 400 cualquier edificio o unidad que el administrador no tenga en su alcance.

Cada unidad asignada debe pertenecer a uno de los edificios que tendrá el usuario o la invitación. Al editar un solo campo, el backend compara el cambio con el otro campo guardado:

- `PATCH` solo con `units`: cada unidad debe pertenecer a un edificio ya asignado al usuario.
- `PATCH` solo con `buildings`: no se puede quitar un edificio si quedan unidades asignadas en él.
- Si el `PATCH` incluye ambos campos, valida el conjunto completo antes de guardar cualquiera. Una petición inválida no cambia el rol ni las asignaciones.
- Un `PATCH` de otros campos, por ejemplo solo `role`, no bloquea cuentas que ya tengan asignaciones heredadas inconsistentes; no corrige esos datos automáticamente.
- Una invitación con unidades debe incluir los edificios correspondientes. Si los ids no pasan la validación, la invitación no se guarda ni se envía el correo.

La validación opera sobre usuarios y unidades existentes sin crear usuarios duplicados ni una tabla de roles. `UnitResident` guarda un vínculo por usuario y unidad con `relationship_type` (`owner` o `resident`), `is_primary` e `is_active`. Una persona puede ser propietaria de una unidad y residente de otra; el rol de la cuenta no se duplica ni reemplaza esos vínculos. Los administradores pueden consultar y modificar relaciones solo en sus edificios asignados. El campo legado `units` sigue aceptando IDs; una relación nueva por ese campo se crea como `resident`, mientras que `unit_relationships` permite indicar el tipo y los indicadores.

## Paso 2: el modelo `Invitation`

| Campo | Para qué |
|-------|----------|
| `email`, `role`, `buildings`, `units` | Lo que tendrá la cuenta al crearse |
| `token_hash` | Permite reconocer el token sin guardarlo |
| `expires_at` | Vence a las 72 horas |
| `used_at` | Vacío mientras no se usó. Al activarse guarda cuándo |
| `created_by`, `created_at` | Quién invitó y cuándo |

**Por qué se guarda un hash y no el token:** el token funciona como una llave. Si alguien leyera la tabla y el token estuviera en claro, podría activar cuentas ajenas. Con el hash SHA-256 solo se puede **comparar**: se calcula el hash del token recibido y se busca esa fila.

```python
@staticmethod
def hash_token(raw_token):
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
```

Está en el modelo porque lo usan dos lugares, crear y activar, y los dos tienen que calcularlo igual.

SHA-256 alcanza acá porque el token es largo y aleatorio (`secrets.token_urlsafe(32)`), imposible de adivinar por fuerza bruta. Una contraseña elegida por una persona sí necesita un hash lento, y de eso se ocupa Django.

## Paso 3: crear la invitación

`InvitationCreateSerializer` recibe solo lo que decide el admin. El resto lo completa la vista en `perform_create`:

```python
raw_token = secrets.token_urlsafe(32)
invitation = serializer.save(
    token_hash=Invitation.hash_token(raw_token),
    expires_at=timezone.now() + timedelta(hours=72),
    created_by=self.request.user,
)
```

Después arma el link con `FRONTEND_URL` y manda el mail. El token en claro existe solo en ese mail: no se guarda ni aparece en la respuesta de la API.

Un email que ya tiene cuenta se rechaza con 400, sin distinguir mayúsculas.

## Paso 4: activar la cuenta

### La vista es pública

```python
class InvitationActivateView(generics.CreateAPIView):
    serializer_class = InvitationActivateSerializer
    authentication_classes: ClassVar = []
    permission_classes: ClassVar = [AllowAny]
```

- **`AllowAny`:** la persona todavía no tiene cuenta. Lo que la habilita es el token.
- **`authentication_classes = []`:** DRF autentica **antes** de revisar permisos. Si el navegador mandara un JWT vencido, respondería 401 sin llegar a `AllowAny`.

### Las validaciones, en orden

`InvitationActivateSerializer.validate` corta en el primer problema. Todos responden 400:

| Situación | Campo | Mensaje |
|-----------|-------|---------|
| El token no existe | `token` | La invitación no es válida. |
| Ya se usó | `token` | La invitación ya fue usada. |
| Pasaron las 72 horas | `token` | La invitación venció. |
| Hay otra más nueva para ese email | `token` | La invitación fue reemplazada por una más nueva. |
| El email ya tiene cuenta | `email` | Ya existe un usuario con ese email. |
| El username está ocupado | `username` | Ya existe un usuario con ese nombre. |
| La contraseña es débil | `password` | Los mensajes de Django |

Antes de esta lista, cada campo comprueba su formato: obligatorio, largo máximo y caracteres permitidos.

**Por qué el username se revisa después del token:** el endpoint es público. Si respondiera "ese nombre ya existe" sin un token válido, cualquiera podría averiguar qué usuarios hay.

**Por qué existe `UsernameField`:** al guardar, Django normaliza el username. Por ejemplo, `ｂｏｓｓ`, con letras anchas, se guarda como `boss`. El campo normaliza **antes** de validar; si no, un nombre parecería libre y después chocaría en la base con un 500.

**Por qué una invitación nueva reemplaza a la anterior:** si se invita a alguien como `admin` por error y se lo vuelve a invitar como `resident`, el primer link no puede seguir dando acceso de admin. No se marca nada en la fila vieja: se comprueba si hay otra más nueva para el mismo email.

```python
Invitation.objects.filter(email__iexact=invitation.email, pk__gt=invitation.pk).exists()
```

### Crear la cuenta una sola vez

```python
@transaction.atomic
def create(self, validated_data):
    invitation = validated_data.pop("invitation")
    claimed = Invitation.objects.filter(pk=invitation.pk, used_at__isnull=True).update(
        used_at=timezone.now()
    )
    if not claimed:
        raise serializers.ValidationError(...)
    ...
```

- **El `update` con `used_at__isnull=True`:** dos pedidos simultáneos pueden pasar las validaciones a la vez. La base deja que solo uno modifique la fila; el otro recibe `0` y se rechaza.
- **`@transaction.atomic`:** si algo falla al crear la cuenta, también se deshace el `update`. La invitación no queda gastada.
- **El email, el rol y las asignaciones salen de la invitación**, nunca del body. Mandar `"role": "admin"` no tiene efecto.

## Configuración del mail

| Variable | Para qué | En desarrollo |
|----------|----------|---------------|
| `EMAIL_BACKEND` | Cómo se mandan los mails | Consola |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_TIMEOUT` | Datos del servidor SMTP | No se usan con la consola |
| `DEFAULT_FROM_EMAIL` | Remitente | `Ediflow <no-reply@localhost>` |
| `FRONTEND_URL` | Base del link de activación | `http://localhost:5173` |

Estos valores por defecto valen mientras `DEBUG` sea `True`, que hoy está fijo en `config/settings.py`. Con `DEBUG = False`, los mails salen por SMTP y `FRONTEND_URL` pasa a ser obligatoria.

## Tests

```bash
uv run python manage.py test accounts.tests.InvitationActivateEndpointTests
```

| Clase en `accounts/tests.py` | Qué cubre |
|------------------------------|-----------|
| `UserAdminEndpointTests` | Permisos, cambio de rol, asignaciones y campos inmutables |
| `InvitationCreateEndpointTests` | Permisos, token, mail y datos inválidos |
| `InvitationActivateSerializerTests` | Reglas de validación y creación de la cuenta |
| `InvitationActivateEndpointTests` | El recorrido completo por HTTP, desde invitar hasta el login |

## Limitaciones conocidas

- La pantalla `/activate` del frontend todavía no existe.
- La invitación se guarda antes de mandar el mail. Si el envío falla, la API responde 500, la fila queda y el link anterior de esa persona, si tenía uno, deja de servir. Se resuelve volviendo a invitar.
- Dos invitaciones para el mismo username activadas en el mismo instante pueden responder 500. La base impide la cuenta duplicada.
- No hay un endpoint para listar o cancelar invitaciones.
