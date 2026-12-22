# Usuarios y roles

Este documento define cómo se modelan los usuarios del backend. Se completa a medida que el equipo toma decisiones. **Estado: en definición. Todavía no hay nada implementado.**

## Resumen

| Tema | Estado |
|------|--------|
| Tabla de usuarios | Una sola tabla, con un modelo `User` propio que hereda de `AbstractUser`. Pendiente de implementar |
| Usuarios de desarrollo | Cuentas técnicas con `is_staff` e `is_superuser`. Entran a `/admin` y llevan un rol explícito, como cualquier usuario |
| Roles del MVP | Administrador, Residente y Seguridad/Recepción (un solo rol). Superadmin queda para una etapa posterior |
| Cómo se definen los permisos de cada rol | **Decidido (2026-12-12):** rol en el usuario + permisos por rol en código, la opción A de la [sección 4](#4-administrador-y-superadmin-comparten-vistas) |

Los datos verificados en este documento corresponden a Django 6.1.4 y Django REST Framework 3.18.3, las versiones fijadas en `uv.lock`.

## 1. Una sola tabla de usuarios

Django tiene **un único modelo de usuario**. Las cuentas de los desarrolladores y las de los usuarios de la aplicación viven en la misma tabla. Lo que las diferencia son los valores de algunos campos, no el modelo.

Ese modelo tiene que ser propio desde el principio:

```python
# accounts/models.py
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    pass  # the role field is added in section 4
```

```python
# config/settings.py
AUTH_USER_MODEL = "accounts.User"
```

> **Importante:** `AUTH_USER_MODEL` se define **antes del primer `migrate`**. La documentación de Django advierte que cambiarlo cuando ya hay migraciones y datos exige mucho trabajo manual, porque afecta todas las claves foráneas hacia el usuario. Si una base local ya se migró con el usuario por defecto, se borra con `docker compose down -v` y se vuelve a migrar.

## 2. Usuarios de desarrollo y usuarios de la aplicación

### Los campos que los diferencian

| Campo | Qué hace en Django | Cuenta de desarrollo | Usuario de la aplicación |
|-------|--------------------|----------------------|--------------------------|
| `is_active` | Si es `False`, la cuenta no puede autenticarse | `True` | `True` (`False` = cuenta desactivada) |
| `is_staff` | Permite entrar al panel `/admin` | `True` | `False` |
| `is_superuser` | Tiene **todos** los permisos sin que se le asignen | `True` | `False` |
| `role` (propio) | Rol de negocio dentro de la aplicación. Obligatorio | Uno de los tres roles, elegido al crearla | Administrador, Residente o Seguridad/Recepción |
| `email` | Obligatorio y único | Obligatorio | Obligatorio |
| `first_name`, `last_name` | Obligatorios en formularios y en la API | `createsuperuser` no los pide | Obligatorios |

### Para qué sirve la cuenta de desarrollo

Es una cuenta técnica para el equipo, no para los clientes. Se crea con:

```bash
uv run python manage.py createsuperuser
```

Ese comando pide `username`, `email`, `role` y contraseña, y crea el usuario con `is_staff=True` e `is_superuser=True`. Con esa cuenta se entra a `http://127.0.0.1:8000/admin/`, un panel que Django genera solo a partir de los modelos. Sirve para:

- Ver qué datos guardó la API mientras se desarrolla.
- Cargar o corregir datos de prueba sin construir pantallas.
- Crear los primeros administradores mientras no exista el flujo de invitaciones.

El rol y `is_superuser` actúan en lugares distintos:

- **En `/admin`**, un superusuario ve y edita todo, sin importar su rol.
- **En la API**, los permisos salen solo de `role`. Una cuenta técnica con rol `admin` tiene los permisos de administrador, limitados a los edificios que tenga asignados.

`/admin` no es parte del producto. Los usuarios de la aplicación usan el frontend en React, que consume la API.

### Por qué el Superadmin del negocio no es un `is_superuser`

Son dos cosas distintas con nombres parecidos:

- **`is_superuser`** es un permiso técnico. Para un usuario activo con ese campo, `user.has_perm(...)` devuelve `True` siempre, sin consultar nada más. Además, junto con `is_staff`, da acceso completo a todas las tablas desde `/admin`.
- **Superadmin** es un rol de negocio: el dueño o la empresa que administra los edificios.

Si al Superadmin del negocio se le diera `is_superuser`, podría editar cualquier registro de la base desde `/admin` y saltearía todos los controles de permisos. Por eso el Superadmin, cuando se implemente, va a ser un valor más del campo `role`, con `is_staff=False` e `is_superuser=False`.

## 3. Rol, permiso y grupo

Son tres conceptos distintos. No son alternativas entre sí:

| Concepto | Pregunta que responde | Dónde vive | Cuántos por usuario |
|----------|-----------------------|------------|---------------------|
| **Rol** | ¿Quién es este usuario en el edificio? | Es un concepto del negocio. Se guarda en un campo propio (`role`) | Uno |
| **Permiso** | ¿Qué acción puede hacer? | Tabla `Permission` de Django | Muchos |
| **Grupo** | ¿Qué conjunto de permisos tiene? | Tabla `Group` de Django | Muchos |

### Permisos de Django

Cuando se corre `migrate`, Django crea solo cuatro permisos por cada modelo: `add`, `change`, `delete` y `view`. Se consultan así:

```python
user.has_perm("logbook.view_entry")  # app "logbook", modelo "Entry"
```

También se pueden declarar permisos propios en el `Meta.permissions` de un modelo, por ejemplo `invite_user`.

### Grupos de Django

Un grupo es un conjunto de permisos con nombre, guardado en la base. Un usuario puede pertenecer a varios grupos y recibe todos los permisos de cada uno. Por ejemplo, el grupo "Administradores" con los permisos `view_entry` y `change_entry`.

### Límite de los permisos de Django: no conocen el edificio

Los permisos de Django son **por tipo de modelo, no por registro**. Pueden expresar "el administrador puede ver bitácoras", pero no "el administrador puede ver **solo las bitácoras de su edificio**". Ese alcance siempre se resuelve en código, filtrando las consultas. Esto vale para cualquiera de las dos opciones de la sección 4.

## 4. Administrador y Superadmin comparten vistas

### El problema

Si cada vista pregunta por el rol, la misma condición se repite en todas las vistas:

```python
if request.user.role in ("admin", "superadmin"):  # repetido en cada vista
    ...
```

Cuando se sume el Superadmin, o un rol nuevo, habría que buscar y editar todas esas condiciones.

### La solución, sin importar la herramienta

**Las vistas preguntan por un permiso, no por un rol.** La vista dice "necesito `manage_residents`". La relación entre roles y permisos se define en **un solo lugar**. Agregar el Superadmin pasa a ser darle los permisos del administrador más los suyos, sin tocar las vistas.

Ese único lugar puede estar en el código (opción A) o en la base (opción B).

### Opción A: rol en el usuario y permisos por rol en código (elegida)

Boceto ilustrativo, no implementado:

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

```python
# accounts/permissions.py
from rest_framework.permissions import BasePermission

from accounts.models import User

# Single place that maps each role to what it can do.
ROLE_PERMISSIONS = {
    User.Role.ADMIN: {"manage_residents", "view_logbook", "edit_logbook"},
    User.Role.SECURITY: {"view_logbook", "edit_logbook"},
    User.Role.RESIDENT: {"view_own_unit"},
}


def has_app_permission(user, permission):
    return permission in ROLE_PERMISSIONS.get(user.role, set())


class HasAppPermission(BasePermission):
    """Allows access when the user's role grants view.required_permission."""

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and has_app_permission(
            user, view.required_permission
        )
```

```python
# An API view declares the permission it needs, never the role.
class ResidentViewSet(ModelViewSet):
    permission_classes = [HasAppPermission]
    required_permission = "manage_residents"
```

Para sumar el Superadmin más adelante, alcanza con agregar el valor al `Role` y una línea al mapa:

```python
User.Role.SUPERADMIN: ROLE_PERMISSIONS[User.Role.ADMIN] | {"manage_admins"},
```

| A favor | En contra |
|---------|-----------|
| Todo está en git: se revisa en el PR y se prueba con tests | Cambiar los permisos de un rol requiere un deploy |
| No hay datos que cargar en cada base | `/admin` no muestra estos permisos |
| El campo garantiza un solo rol por usuario | — |
| El frontend recibe un único rol para elegir el dashboard | — |

### Opción B: grupos de Django

Cada rol es un grupo con permisos de Django. Las vistas consultan `user.has_perm(...)` o usan `DjangoModelPermissions` de DRF. Para compartir vistas, los grupos Administradores y Superadmin reciben los mismos permisos, y Superadmin recibe además los suyos.

| A favor | En contra |
|---------|-----------|
| Viene con Django | Los grupos son **datos**, no código: hay que crearlos en cada base (la local de cada integrante, la de producción) con una migración de datos. Si se crean a mano, solo existen en la base de quien los creó |
| Los permisos se pueden editar desde `/admin` sin deploy | Un usuario puede estar en varios grupos: "un rol por usuario" no queda garantizado y hay que validarlo |
| | El frontend igual necesita un único rol para elegir el dashboard, así que habría que deducirlo del grupo |
| | Los permisos automáticos son altas, bajas y modificaciones por modelo. Acciones de negocio como invitar a un usuario necesitan permisos propios |
| | `DjangoModelPermissions` de DRF no exige el permiso `view` en las peticiones `GET`: hay que configurarlo aparte |

### Por qué se eligió la opción A

- El MVP tiene tres roles y cada usuario tiene uno solo.
- El equipo está aprendiendo Django: lo que está en el código se entiende y se revisa más fácil que lo que está en la base.
- El problema de las vistas compartidas se resuelve igual de bien con las dos opciones, porque se resuelve preguntando por permisos y no por roles.
- Si más adelante el cliente necesita editar permisos sin deploy, se puede pasar a la opción B. Si las vistas siempre consultan a través de `has_app_permission`, el cambio queda concentrado en esa función.

## Pendientes

Decisiones del equipo. Las marcadas ya están tomadas; el resto sigue abierto.

- [x] **Opción A o B** de la sección 4: se eligió la opción A (2026-12-12).
- [x] **Seguridad y Recepción:** son un solo rol, `security` (2026-12-12).
- [x] **Rol de las cuentas técnicas:** llevan un rol explícito, igual que el resto (2026-12-22). En la API tienen los permisos de ese rol; `is_superuser` solo cuenta en `/admin`.
- [ ] **Alcance por edificio y unidad:** definir cómo se relaciona cada usuario con sus edificios o unidades, y cómo se filtran las consultas.
- [ ] **Superadmin:** definir en qué etapa se suma y qué permisos tiene además de los del administrador.
- [ ] **Permisos editables desde la aplicación:** en consulta con el cliente. Ver [ADR 0003](../../docs/decisiones-adr/0003-permisos-editables-por-superadmin.md).
- [ ] **Sesión:** confirmar JWT (`djangorestframework-simplejwt` ya está en las dependencias) o sesiones de Django.
