# Usuarios: implementación paso a paso

Este documento sigue el orden en que se construye la base de usuarios. El diseño completo —roles y permisos— está en [3-usuarios-y-roles.md](./3-usuarios-y-roles.md). Acá va solo lo implementado, paso por paso, con el porqué de cada pieza.

Estado al escribir esto: la app `accounts`, el modelo `User` propio, el registro en `/admin`, la cuenta técnica, el campo `role`, la asignación usuario ↔ edificio, el mapa de permisos y su aplicación en las vistas de edificios y de zonas están implementados.

## Paso 1: una app `accounts` para el usuario

```bash
cd backend
uv run python manage.py startapp accounts
```

**Para qué:** `startapp` crea la carpeta `accounts/` con los archivos vacíos de siempre (`models.py`, `admin.py`, `views.py`, `tests.py`, `migrations/`). El usuario vive en su propia app, separada de `structure`, porque es una responsabilidad distinta: una cosa son los edificios y otra quién se autentica.

Después se agrega `"accounts"` a `INSTALLED_APPS` en `config/settings.py`.

**Para qué:** Django solo conoce las apps que están en `INSTALLED_APPS`. Sin esa línea no encuentra ni los modelos ni las migraciones de `accounts`.

## Paso 2: el modelo `User` propio

```python
# accounts/models.py
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    pass
```

**Para qué:** `AbstractUser` es una clase abstracta de Django. No tiene tabla propia: le presta todos sus campos al modelo hijo. Por eso `User` queda igual al usuario por defecto sin escribir casi nada. Lo que ya trae:

| Grupo | Campos |
|-------|--------|
| Identidad | `username`, `email`, `first_name`, `last_name` |
| Contraseña | `password` (siempre hasheada, nunca texto plano) |
| Estado y permisos | `is_active`, `is_staff`, `is_superuser`, `groups`, `user_permissions` |
| Fechas | `date_joined`, `last_login` |

Además trae el manager `UserManager`, con `create_user()` y `create_superuser()` ya escritos.

El modelo arrancó vacío a propósito. Su valor está en lo que viene: cuando haga falta un campo extra (`role`, `empresa`, `avatar`), se agrega acá con una migración normal y todo lo demás sigue funcionando igual.

```python
# config/settings.py
AUTH_USER_MODEL = "accounts.User"
```

**Para qué:** le dice a todo Django “este es tu modelo de usuario” en lugar del de por defecto. Las relaciones hacia el usuario (por ejemplo, quién creó una bitácora) van a apuntar a esta tabla.

Con esa línea, todas las abstracciones de autenticación de Django quedan disponibles sin escribir nada más:

| Pieza | Qué te da |
|-------|-----------|
| `django.contrib.auth` | Login, logout, sesiones por cookie, `login_required` |
| `request.user` | Django resuelve el usuario logueado en cada request |
| Passwords | `set_password()` / `check_password()` con hasheo automático |
| Permisos | `is_staff`, `is_superuser`, `has_perm()`, `groups`, `user_permissions` |
| `createsuperuser` | `manage.py createsuperuser` ya crea usuarios en esta tabla |
| Admin | El panel `/admin` funciona con este modelo (paso 4) |
| Relaciones | `ForeignKey` / `ManyToManyField` apuntando a usuarios usan `settings.AUTH_USER_MODEL` |
| DRF | `IsAuthenticated` y el resto de autenticación de Django REST Framework funcionan sin cambios |

O sea: el modelo arrancó idéntico al de Django (`pass` no agrega nada), pero ya quedó bajo control propio.

> **Importante:** `AUTH_USER_MODEL` se define antes del primer `migrate`. Cambiarlo con migraciones y datos ya creados obliga a reescribir claves foráneas a mano. Si una base local ya se migró con el usuario por defecto, se borra con `docker compose down -v` y se vuelve a migrar.

### Una sola clase de usuario: los roles son datos, no clases

Hay **una sola clase**, `User`: un administrador, un residente y un guardia son instancias de la misma clase, diferenciados por el valor de sus campos. Y hay **una sola tabla**, `accounts_user`, con las mismas columnas para todas las filas. Lo que cambia es el valor de cada fila:

| username | `role` | `is_staff` | `is_superuser` |
|----------|--------|-----------|----------------|
| cuenta técnica | `admin` (o el rol que se elija) | `true` | `true` |
| usuario administrador | `admin` | `false` | `false` |
| usuario de seguridad | `security` | `false` | `false` |
| usuario residente | `resident` | `false` | `false` |

**Dónde vive la lógica por rol, si no hay clases por rol:**

- El rol en sí: un campo con `TextChoices` del modelo (paso 6).
- Qué puede hacer cada rol: el mapa `ROLE_PERMISSIONS` y `has_app_permission` (paso 7), sin tocar la entidad.
- Datos extra propios de un rol, cuando aparezcan: modelos aparte relacionados con `User` (por ejemplo, las asignaciones a edificio), nunca subclases del usuario.

Regla para recordar: **la identidad es una clase y una tabla; los tipos de usuario son datos** (rol, flags, grupos, permisos).

## Paso 3: la migración

```bash
uv run python manage.py makemigrations accounts
uv run python manage.py migrate
```

Son dos comandos distintos:

- **`makemigrations`** lee el modelo y genera un archivo Python en `accounts/migrations/` que describe la tabla `accounts_user`. Recién acá nace el archivo versionado.
- **`migrate`** aplica ese archivo contra la base: ejecuta el SQL y crea la tabla.

**Para qué:** sin `makemigrations` no hay registro del cambio; sin `migrate`, el registro existe pero la tabla no.

## Paso 4: registrar el usuario en `/admin`

`/admin` es el panel de administración que Django ya trae. Es una página web que sirve el mismo servidor que sirve la API, en `http://127.0.0.1:8000/admin/`. La ruta ya está cableada en `config/urls.py` (`path("admin/", admin.site.urls)`). Por cada modelo registrado, Django genera solo el listado, el buscador y los formularios de alta, edición y baja.

No es parte del producto: el usuario final usa el frontend en React. `/admin` es una herramienta de desarrollo, y solo entra quien tiene `is_staff=True`.

Registrar un modelo es agregarlo a la lista de modelos visibles en ese panel:

```python
# accounts/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User

admin.site.register(User, UserAdmin)
```

**Para qué dos cosas en una línea:**

| Argumento | Qué decide |
|-----------|------------|
| `User` | Qué modelo se muestra. Sin registrar, la tabla existe y la API funciona, pero el panel no la ve. |
| `UserAdmin` | Cómo se muestra. Es el `ModelAdmin` que Django ya trae configurado para usuarios: campos correctos en el formulario, contraseña hasheada al crear y pantalla de cambio de contraseña. |

Como el modelo arrancó sin campos propios, alcanzó `UserAdmin` tal cual. Cuando después se sumó `role` (paso 6), hubo que crear una subclase para mostrar ese campo.

Registrar **no** crea tablas, **no** genera migraciones y **no** cambia la API. Es solo visibilidad en el panel.

## Paso 5: la cuenta técnica

```bash
uv run python manage.py createsuperuser
```

**Para qué:** crea la cuenta de desarrollo del equipo. Internamente usa `UserManager.create_superuser()`, que fuerza `is_staff=True` e `is_superuser=True`. Con esa cuenta se entra a `/admin`.

Sirve para tres cosas:

- Ver y corregir los datos que la API va guardando mientras se desarrolla.
- Cargar datos de prueba sin construir pantallas.
- Crear los primeros usuarios de la aplicación a mano, hasta que exista el flujo de invitaciones (fuera de este PR).

El comando pide también el `role` (ver `REQUIRED_FIELDS` en el paso 6): no hay cuentas sin rol. En `/admin` la cuenta ve todo por ser superusuario; en la API tiene solo los permisos de su rol, sobre los edificios que tenga asignados.

## Paso 6: el campo `role`

El modelo deja de estar vacío. El `role` es el primer atributo de negocio: distingue Administrador, Residente y Seguridad/Recepción dentro de la aplicación.

```python
# accounts/models.py
from typing import ClassVar

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower

EMAIL_TAKEN_MESSAGE = "Ya existe un usuario con ese email."


class Role(models.TextChoices):
    ADMIN = "admin", "Administrator"
    RESIDENT = "resident", "Resident"
    SECURITY = "security", "Security / Reception"


class User(AbstractUser):
    # Defined at module level so Meta can build the constraint from it.
    Role = Role

    first_name = models.CharField("first name", max_length=150)
    last_name = models.CharField("last name", max_length=150)
    email = models.EmailField(
        "email address",
        unique=True,
        error_messages={"unique": EMAIL_TAKEN_MESSAGE},
    )
    role = models.CharField(max_length=20, choices=Role.choices)

    # Asked by createsuperuser: technical accounts also need an explicit role.
    REQUIRED_FIELDS: ClassVar[list[str]] = ["email", "role"]

    class Meta(AbstractUser.Meta):
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values),
                name="accounts_user_role_valid",
            ),
            # unique=True alone would accept "Ana@x.com" next to "ana@x.com",
            # but login looks up the email ignoring case.
            models.UniqueConstraint(
                Lower("email"),
                name="accounts_user_email_ci_unique",
                violation_error_message=EMAIL_TAKEN_MESSAGE,
            ),
        ]
```

**Para qué cada pieza:**

- **`first_name`, `last_name` y `email` redefinidos:** `AbstractUser` los declara con `blank=True`. Sin ese `blank`, los formularios y los serializers exigen un valor. Es validación, no restricción de la base: el ORM directo todavía puede guardar un nombre vacío.
- **`unique=True` en `email`:** la base rechaza dos usuarios con el mismo email, y el formulario muestra el error en el campo.
- **`UniqueConstraint(Lower("email"))`:** `unique=True` distingue mayúsculas, así que aceptaría `Ana@x.com` junto a `ana@x.com`. Esta restricción compara en minúsculas y rechaza el segundo. Se agregó después, en la migración `0004_user_email_ci_unique`.
- **`Role` a nivel de módulo:** así `Meta` arma la restricción con `Role.values` en vez de repetir los strings. El alias `Role = Role` mantiene `User.Role` disponible.
- **`TextChoices`:** los valores que se guardan en la base son strings cortos (`"admin"`), las etiquetas son las legibles, y en el código se usa `User.Role.ADMIN` en vez de strings sueltos repartidos. Un typo en un string suelto es un bug silencioso; con el enum no compila.
- **`choices=Role.choices`:** Django ofrece esos valores en formularios y en el admin, y valida contra ellos en formularios.
- **Sin `blank=True`:** todo usuario tiene uno de los tres roles.
- **`CheckConstraint`:** `choices` es solo validación de Python. La restricción hace que la base también rechace `'banana'` o `''`, aunque se guarde por ORM o por SQL. Crear un usuario sin rol falla con `IntegrityError`.
- **`REQUIRED_FIELDS`:** son los campos que `createsuperuser` pide además de `username` y contraseña.
- **`max_length=20`:** sobra para el valor más largo (`"security"`, 8), pero deja lugar a roles futuros sin otra migración.

Sumar el campo lleva su migración (`0002`), igual que en el paso 3. Como `role` es obligatorio, `makemigrations` pide un valor por defecto para las filas existentes: se eligió `'resident'`, el rol con menos permisos. Es un default de una sola vez para la migración, por eso no va en el modelo.

> **Importante:** `0001` y `0002` se regeneraron durante la revisión del PR, antes de llegar a `main`. Si una base local ya las tenía aplicadas, hay que [borrarla y volver a migrar](2-postgresql.md#cuándo-conviene-borrar-la-base).

Para que el campo se vea en el admin hay que crear una subclase de `UserAdmin`: el formulario de edición se arma desde `fieldsets` y el de alta desde `add_fieldsets`; un campo que no está en ninguno de los dos no aparece, aunque exista en el modelo.

```python
# accounts/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + ((None, {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {"fields": ("first_name", "last_name", "email", "role")}),
    )


admin.site.register(User, CustomUserAdmin)
```

El alta suma también nombre, apellido y email porque el formulario de Django no los incluye. Sin el email, cada usuario creado desde `/admin` quedaría con `''` y el segundo chocaría contra `unique=True`.

## Paso 7: permisos por rol en código

**Para qué:** según la decisión del diseño, las vistas preguntan por un **permiso**, nunca por el rol. Este paso crea el único lugar donde se define qué puede hacer cada rol: cuando cambie una regla o se sume un rol, se toca solo este archivo y ninguna vista.

Los permisos son miembros de un enum `Permission`, nunca strings sueltos repartidos por el código. Un typo en un string suelto es un bug silencioso (el permiso nunca matchea y todo da 403); con el enum, el typo explota al importar.

```python
# accounts/permissions.py
from django.db import models
from rest_framework.permissions import BasePermission

from .models import User


class Permission(models.TextChoices):
    VIEW_ZONES = "view_zones", "View zones"
    MANAGE_ZONES = "manage_zones", "Manage zones"
    VIEW_BUILDINGS = "view_buildings", "View buildings"
    MANAGE_BUILDINGS = "manage_buildings", "Manage buildings"
    MANAGE_RESIDENTS = "manage_residents", "Manage residents"
    VIEW_LOGBOOK = "view_logbook", "View logbook"
    EDIT_LOGBOOK = "edit_logbook", "Edit logbook"
    VIEW_UNITS = "view_units", "View units"
    MANAGE_UNITS = "manage_units", "Manage units"


# Single place that maps each role to what it can do.
ROLE_PERMISSIONS = {
    User.Role.ADMIN: frozenset(
        {
            Permission.VIEW_ZONES,
            Permission.MANAGE_ZONES,
            Permission.VIEW_BUILDINGS,
            Permission.MANAGE_BUILDINGS,
            Permission.MANAGE_RESIDENTS,
            Permission.VIEW_LOGBOOK,
            Permission.EDIT_LOGBOOK,
            Permission.VIEW_UNITS,
            Permission.MANAGE_UNITS,
        }
    ),
    User.Role.SECURITY: frozenset(
        {
            Permission.VIEW_LOGBOOK,
            Permission.EDIT_LOGBOOK,
        }
    ),
    User.Role.RESIDENT: frozenset(
        {
            Permission.VIEW_UNITS,
        }
    ),
}


def has_app_permission(user, permission):
    return permission in ROLE_PERMISSIONS.get(getattr(user, "role", None), frozenset())
```

**Decisiones de código:**

- `Permission` es un `TextChoices` de Django, igual que `Role`. Cada miembro es una tupla `(value, label)`: el valor es el string corto que se compara, la etiqueta es la legible. Como los miembros *son* strings, el lookup contra el `role` que viene de la base sigue funcionando.
- Los valores del mapa son `frozenset`, no `set`: los permisos son constantes y así ningún código puede mutar el mapa global durante la vida del servidor.
- `getattr(user, "role", None)`: un `AnonymousUser` no tiene atributo `role`; con acceso directo explotaría con `AttributeError`. Acá devuelve `None`, que no está en el mapa, y el resultado es `False`.
- **Deny by default:** rol desconocido o ausente → conjunto vacío → sin permisos.
- Este mapa vive en memoria del proceso: no hay tabla de permisos de aplicación en la base. Cambiar un permiso requiere deploy (opción A del diseño). No confundir con los permisos automáticos de Django (`add_*`, `change_*`, `view_*` por modelo), que son otra cosa.

## Paso 8: asignaciones usuario ↔ edificio

**Para qué:** el permiso dice *si podés entrar*; la asignación dice *a qué edificios*. Una usuaria puede estar asignada a dos torres, y eso no entra en un `ForeignKey` (que guarda **un solo** edificio por usuario). Por eso va un `ManyToManyField`: Django crea una tablita intermedia con una fila por cada par usuario↔edificio. María queda con dos filas, Juan con una, la cuenta técnica con cero.

La relación vive en `accounts` — la app de usuarios — y apunta a `structure`: la asignación es alcance del usuario, no definición del edificio. `structure` no sabe nada de usuarios; `accounts` sí necesita saber de edificios.

```python
# accounts/models.py
    buildings = models.ManyToManyField(
        "structure.Building",
        blank=True,
        related_name="users",
    )
```

- **`"structure.Building"`** — el modelo al que apunta, como string `"app.Modelo"`. Es la referencia *lazy* de Django: no importa nada, resuelve cuando carga todo. Así se evitan imports circulares entre apps.
- **`blank=True`** — permite cero edificios. Sin esto el admin obligaría a asignar al menos uno, y una cuenta técnica puede no tener ninguno. Ojo: `blank` es validación de formularios, no de base.
- **`related_name="users"`** — el nombre del camino inverso. Desde el usuario: `user.buildings.all()`. Desde el edificio: `building.users.all()` (sin esto, el default feo sería `building.user_set`).

Sumar el campo lleva su migración (`0003`), igual que en el paso 3.

## Paso 9: aplicar los permisos en las vistas

**Para qué:** hasta acá los permisos existían pero ninguna vista los pedía. Ahora cada vista declara qué permiso necesita, y la clase `HasAppPermission` responde si el rol del usuario lo tiene. La vista pregunta por permiso, nunca por rol: mañana, cuando se sume un rol nuevo, no hay que tocar ninguna vista — solo el mapa.

El problema concreto: una generic view agrupa operaciones con el mismo permiso. `ListCreateAPIView` atiende GET (listar) y POST (crear) en una sola clase; `RetrieveUpdateDestroyAPIView` atiende GET (detalle), PUT/PATCH (editar) y DELETE (borrar). Con un solo `required_permission` por vista, leer obligaría a tener el permiso de escritura, o viceversa. Por eso el permiso se resuelve **por método**: lectura (`GET`, `HEAD`, `OPTIONS` — los `SAFE_METHODS` de DRF, que no modifican nada) pide `view_*`; escritura pide `manage_*`.

Reparto de responsabilidades de DRF:

| Paso | Quién | Qué decide |
|------|-------|-----------|
| 1 | `get_permissions()` del mixin | **Qué** permiso corresponde a este método — no el sí/no, solo cuál preguntar |
| 2 | `HasAppPermission.has_permission()` | **Si** el rol del usuario tiene ese permiso en `ROLE_PERMISSIONS` |
| 3 | `get_queryset()` de la vista | **Qué** filas ve ese usuario (el alcance por edificios asignados) |

```python
# accounts/permissions.py
class HasAppPermission(BasePermission):
    """Allows access when the user's role grants the permission given to this instance."""

    def __init__(self, required_permission):
        self.required_permission = required_permission

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        return has_app_permission(user, self.required_permission)
```

El permiso viaja **en la instancia**: la vista crea la instancia con el permiso que corresponde a cada método. La firma de `has_permission` sigue recibiendo `view` porque DRF lo exige, pero ya no se usa.

Ese `get_permissions()` no se repite en cada vista: vive una sola vez en `ViewManagePermissionMixin`, y cada vista solo declara qué permiso pide para leer y cuál para escribir.

```python
# accounts/permissions.py
class ViewManagePermissionMixin:
    view_permission = None
    manage_permission = None

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [HasAppPermission(self.view_permission)]
        return [HasAppPermission(self.manage_permission)]
```

```python
# structure/views.py
from accounts.permissions import Permission, ViewManagePermissionMixin


class BuildingListView(ViewManagePermissionMixin, generics.ListCreateAPIView):
    view_permission = Permission.VIEW_BUILDINGS
    manage_permission = Permission.MANAGE_BUILDINGS
    queryset = Building.objects.all()
    serializer_class = BuildingSerializer

    def get_queryset(self):
        return Building.objects.filter(users=self.request.user)
```

`BuildingDetailView` usa el mismo patrón (`view_buildings` para GET, `manage_buildings` para PUT/PATCH/DELETE) y filtra igual. La diferencia visible: en la de detalle, DRF usa ese mismo queryset para buscar el objeto por su `pk`, así que un edificio no asignado da **404**, no 403.

`ZoneListView` y `ZoneDetailView` usan el mismo mixin, con `view_zones` para GET y `manage_zones` para POST/PUT/PATCH/DELETE. Su alcance es por los edificios asignados a la usuaria: solo ven las zonas que tienen al menos un edificio con esa usuaria asignada (`buildings__users`), con `distinct()` para no repetir una zona con varios de sus edificios.

**El flujo completo de una petición, paso a paso:**

```text
1. Llega un GET a /api/buildings/
   → get_permissions() del mixin ve que GET está en SAFE_METHODS
   → devuelve [HasAppPermission(VIEW_BUILDINGS)]

2. DRF llama has_permission() sobre esa instancia
   → ¿el rol del usuario tiene view_buildings en ROLE_PERMISSIONS?
        no → 403 Forbidden, la vista ni arranca

3. Llega un POST a /api/buildings/
   → POST NO está en SAFE_METHODS
   → devuelve [HasAppPermission(MANAGE_BUILDINGS)]

4. has_permission() pregunta por manage_buildings
   → si el rol no lo tiene → 403, aunque tenga view_buildings
```

Dos capas distintas, no confundirlas:

- **Permiso** (403): ¿podés entrar a la vista? Lo decide `ROLE_PERMISSIONS` según tu rol.
- **Alcance** (404 en detalle, lista recortada en listado): ¿qué filas ves adentro? Lo decide `get_queryset()` filtrando por los edificios asignados.

Ejemplo que las separa: una residente asignada a la Torre A, sin `view_buildings`, recibe 403 al listar — la asignación no alcanza sin el permiso. Y un admin con permiso pero sin la Torre B asignada recibe 404 al pedir su detalle — el permiso alcanza para entrar, pero ese edificio para él no existe.

## Qué sigue (todavía no implementado)

1. **Mismo patrón en el resto de las vistas** (#13): `UnitListView` y `UnitDetailView` todavía no tienen permisos. Las de zonas ya los tienen, igual que las de edificios.
2. **Login, JWT e invitaciones** (#12): quedan fuera de este PR a propósito. La parte de JWT se implementó después; ver [9-autenticacion-jwt.md](./9-autenticacion-jwt.md). Las invitaciones están en [10-usuarios-e-invitaciones.md](./10-usuarios-e-invitaciones.md).
