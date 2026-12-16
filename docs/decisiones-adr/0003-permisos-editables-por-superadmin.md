# 0003. Permisos por rol editables desde la aplicación

| | |
|---|---|
| **Estado** | Propuesta |
| **Fecha** | 2026-12-12 |
| **Afecta** | Backend (permisos) y frontend (pantalla de administración) |
| **Autor** | alelex10 |
| **Relacionado** | [Usuarios y roles](../../backend/doc/3-usuarios-y-roles.md) |

## Pregunta

**¿El Superadmin necesita cambiar, desde la aplicación, qué puede hacer cada rol?**

Por ejemplo: decidir desde una pantalla que el rol Seguridad también pueda gestionar residentes, sin pedírselo al equipo de desarrollo.

## Contexto

El backend ya eligió cómo se definen los permisos (ver [Usuarios y roles, sección 4](../../backend/doc/3-usuarios-y-roles.md#4-administrador-y-superadmin-comparten-vistas)):

- Cada usuario tiene un campo `role`.
- Un mapa en el código, `ROLE_PERMISSIONS`, define qué permisos tiene cada rol.
- Las vistas declaran el permiso que necesitan (`required_permission`) y nunca preguntan por el rol.

Con eso, esto es lo que el Superadmin puede hacer y lo que no:

| Acción del Superadmin | ¿Funciona hoy? | Por qué |
|-----------------------|----------------|---------|
| Asignar o cambiar el rol de un usuario | Sí | `role` es un campo en la base. Alcanza con un endpoint protegido |
| Desactivar una cuenta | Sí | Es el campo `is_active` del usuario |
| Cambiar qué permisos tiene un rol | **No** | El mapa está en el código: hace falta un commit y un deploy |
| Darle a un usuario puntual un permiso que su rol no tiene | **No** | Los permisos dependen solo del rol |

Esta decisión trata las dos últimas filas.

## Opciones

### Opción 1: no entra (recomendada para el MVP)

Los permisos de cada rol los define el equipo de desarrollo. Si el cliente pide un cambio, se edita `ROLE_PERMISSIONS`, se revisa en un PR y se despliega.

**Costo en código:** ninguno. Es lo que ya está decidido.

### Opción 2: entra

El mapa de permisos pasa del código a una tabla de la base, y el Superadmin la edita desde una pantalla.

#### Qué cambia en el código

| Pieza | Cambio |
|-------|--------|
| Modelo | Tabla nueva que relaciona rol y permiso (propia, como en el ejemplo de abajo, o con los grupos de Django) |
| Datos iniciales | Migración de datos que carga los permisos actuales en cada base: la local de cada integrante y la de producción |
| `has_app_permission` | Consulta la tabla en lugar del diccionario |
| API | Endpoints para listar y editar los permisos de cada rol, protegidos con un permiso propio, por ejemplo `manage_permissions` |
| Frontend | Pantalla de administración de permisos para el Superadmin. Los menús y botones se arman con los permisos que devuelve la API |
| Tests | Casos para la edición de permisos y para los riesgos de la tabla de abajo |

Boceto ilustrativo, no implementado:

```python
# accounts/models.py
class RolePermission(models.Model):
    role = models.CharField(max_length=20, choices=User.Role.choices)
    permission = models.CharField(max_length=50)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["role", "permission"], name="unique_role_permission"
            )
        ]
```

```python
# accounts/permissions.py
# Before: return permission in ROLE_PERMISSIONS.get(user.role, set())
def has_app_permission(user, permission):
    return RolePermission.objects.filter(
        role=user.role, permission=permission
    ).exists()
```

#### Qué no cambia

**Las vistas.** Siguen declarando `required_permission = "manage_residents"` y no saben de dónde sale la respuesta. Esto se cumple solo si hasta ese momento se respetó la regla de la [recomendación](#recomendación).

#### Riesgos a resolver si entra

| Riesgo | Qué hay que hacer |
|--------|-------------------|
| **Bloqueo:** el Superadmin se quita a sí mismo el permiso de editar permisos y nadie puede revertirlo desde la aplicación | El backend tiene que impedir ese cambio |
| **Trazabilidad:** un permiso cambia y nadie sabe quién lo cambió | Registrar quién cambió qué permiso y cuándo |
| **Token:** si los permisos se guardan dentro del token JWT, un cambio recién se aplica cuando el token se renueva | Consultar los permisos en el backend en cada petición, no guardarlos en el token |
| **Rendimiento:** cada petición protegida hace una consulta más a la base | Aceptable para el volumen del MVP. Si hace falta, se cachea |

## Preguntas para el cliente

1. ¿Quién decide qué puede hacer cada rol: el cliente o el equipo de desarrollo?
2. ¿Con qué frecuencia cambiarían esos permisos?
3. ¿Los permisos son iguales en todos los edificios, o cada edificio los configura distinto?
4. ¿Hace falta darle a un usuario puntual un permiso que su rol no tiene?

> **Atención con la pregunta 3:** si cada edificio configura sus propios permisos, el cambio es bastante más grande. La tabla necesita el edificio, y `has_app_permission` tiene que saber sobre qué edificio es cada operación. En ese caso **las vistas sí cambian**, porque tienen que pasar el edificio.

## Recomendación

**No entra en el MVP.** Se vuelve a evaluar cuando el cliente lo pida. Mientras tanto, la puerta queda abierta si se respetan dos reglas desde hoy:

1. **Backend:** las vistas nunca preguntan por el rol (`if user.role == "admin"`). Siempre declaran el permiso que necesitan.
2. **Frontend:** los menús y botones se muestran según los permisos que devuelve la API, no según el nombre del rol. El rol solo decide a qué dashboard se entra.

Con esas dos reglas, pasar a la opción 2 toca una función del backend, suma piezas nuevas (tabla, endpoints, pantalla) y no obliga a reescribir lo que ya existe.

## Decisión

Completar cuando se resuelva.

| | |
|---|---|
| **Resultado** | — |
| **Fecha** | — |
| **Quién decidió** | — |
| **Motivo** | — |
