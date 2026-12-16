# Usuarios: implementación paso a paso

Este documento sigue el orden en que se construye la base de usuarios. El diseño completo —roles y permisos— está en [3-usuarios-y-roles.md](./3-usuarios-y-roles.md). Acá va solo la implementación, paso por paso, con el porqué de cada pieza.

La numeración de este documento es correlativa a la construcción. En el issue #27, el campo `role` es el paso 3, los permisos el paso 5 y los tests el paso 6; acá son los pasos 6, 7 y 8.

Estado al escribir esto: la app `accounts`, el modelo `User` propio, el registro en `/admin`, la cuenta técnica, el campo `role`, el mapa de permisos y los tests están implementados. Las asignaciones de usuarios a Zona, Edificio o Unidad quedan pendientes porque todavía no existe el modelo `Unit` (depende de los modelos de #11).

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

La alternativa es `AbstractBaseUser`, pero trae solo `id`, `password` y `last_login`: habría que definir username, permisos y manager a mano. Como el login va a ser por username, `AbstractUser` es la opción simple y la convención de Django.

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

`AbstractUser` no se hereda una vez por tipo de usuario. La herencia se usa una sola vez, para reusar la implementación de autenticación que Django ya trae:

```text
AbstractBaseUser   →  la base mínima de Django (id, password, last_login)
        ↓
AbstractUser       →  la versión completa (username, email, permisos, fechas, manager)
        ↓
accounts.User      →  el modelo propio, el concreto, el que tiene tabla
```

Por qué no crear `AdminUser(AbstractUser)`, `ResidentUser(AbstractUser)`, etc.:

- Cada subclase concreta de un modelo crea **su propia tabla** (herencia multi-tabla). Habría tres tablas de usuarios.
- Django asume **un único modelo de usuario por proyecto**: `AUTH_USER_MODEL` apunta a uno solo, y login, sesiones, permisos, grupos y cualquier `ForeignKey` hacia “el usuario” resuelven contra ese modelo. Con varias tablas, nada de eso funciona sin uniones manuales.
- Modelos de usuarios separados solo tienen sentido cuando hay **universos de autenticación totalmente separados** (por ejemplo, clientes de un portal público y empleados de un panel interno, con logins distintos). Acá hay una sola aplicación con roles.

Entonces, en los dos niveles hay **una sola entidad**:

- **En código:** una clase, `User`. Un administrador, un residente y un guardia son instancias de la misma clase, diferenciados por el valor de sus campos.
- **En la base:** una sola tabla, `accounts_user`, con las mismas columnas para todas las filas. Lo que cambia es el valor de cada fila:

| username | `role` | `is_staff` | `is_superuser` |
|----------|--------|-----------|----------------|
| cuenta técnica | `''` (vacío) | `true` | `true` |
| usuario administrador | `admin` | `false` | `false` |
| usuario de seguridad | `security` | `false` | `false` |
| usuario residente | `resident` | `false` | `false` |

El campo `role` llega en el paso 6; los grupos y permisos de Django viven en tablas relacionadas y también son datos (filas que se asignan), no clases.

**Dónde vive la lógica por rol, si no hay clases por rol:**

- El rol en sí: un campo con `TextChoices` del modelo (paso 6).
- Qué puede hacer cada rol: el mapa `ROLE_PERMISSIONS` y `has_app_permission` (paso 7), sin tocar la entidad.
- Filtros frecuentes: consultas como `User.objects.filter(role=User.Role.ADMIN)` devuelven el mismo `User`, no tipos distintos.
- Datos extra propios de un rol, cuando aparezcan: modelos aparte relacionados con `User` (por ejemplo, las asignaciones a edificio o unidad), nunca subclases del usuario.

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

Es una cuenta técnica, no un usuario de la aplicación: no tiene `role` asignado (queda vacío, ver paso 6) y no representa a un residente ni a un administrador de edificio.

## Paso 6: el campo `role`

El modelo deja de estar vacío. El `role` es el primer atributo de negocio: distingue Administrador, Residente y Seguridad/Recepción dentro de la aplicación.

```python
# accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        RESIDENT = "resident", "Resident"
        SECURITY = "security", "Security / Reception"

    # Blank for technical accounts created with createsuperuser.
    role = models.CharField(max_length=20, choices=Role.choices, blank=True)
```

**Para qué cada pieza:**

- **`TextChoices` adentro del modelo:** los valores que se guardan en la base son strings cortos (`"admin"`), las etiquetas son las legibles, y en el código se usa `User.Role.ADMIN` en vez de strings sueltos repartidos. Un typo en un string suelto es un bug silencioso; con el enum no compila.
- **`choices=Role.choices`:** Django ofrece esos valores en formularios y en el admin, y valida contra ellos en formularios.
- **`blank=True`:** permite el campo vacío. Es para las cuentas técnicas de `createsuperuser`, que no tienen rol de la aplicación. Ojo: `blank` es validación de formularios, no hace la columna nullable —en la base se guarda `''`, que es lo correcto para un `CharField`—.
- **`max_length=20`:** sobra para el valor más largo (`"security"`, 8), pero deja lugar a roles futuros sin otra migración.

Sumar el campo lleva su migración (`0002`), igual que en el paso 3. Como ya existía un usuario creado, `makemigrations` pide un valor por defecto para esa fila: se eligió `''`, porque esa cuenta es técnica. Es un default de una sola vez para la migración, por eso no va en el modelo.

Para que el campo se vea en el admin hay que crear una subclase de `UserAdmin`: el formulario de edición se arma desde `fieldsets` y el de alta desde `add_fieldsets`; un campo que no está en ninguno de los dos no aparece, aunque exista en el modelo.

```python
# accounts/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + ((None, {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + ((None, {"fields": ("role",)}),)


admin.site.register(User, CustomUserAdmin)
```

## Paso 7: permisos por rol en código

**Para qué:** según la decisión del diseño, las vistas preguntan por un **permiso**, nunca por el rol. Este paso crea el único lugar donde se define qué puede hacer cada rol: cuando cambie una regla o se sume un rol, se toca solo este archivo y ninguna vista.

```python
# accounts/permissions.py
from .models import User

# Single place that maps each role to what it can do.
ROLE_PERMISSIONS = {
    User.Role.ADMIN: frozenset({"manage_residents", "view_logbook", "edit_logbook"}),
    User.Role.SECURITY: frozenset({"view_logbook", "edit_logbook"}),
    User.Role.RESIDENT: frozenset({"view_own_unit"}),
}


def has_app_permission(user, permission):
    return permission in ROLE_PERMISSIONS.get(getattr(user, "role", None), frozenset())
```

**Decisiones de código:**

- Los valores son `frozenset`, no `set`: los permisos son constantes y así ningún código puede mutar el mapa global durante la vida del servidor.
- `getattr(user, "role", None)`: un `AnonymousUser` no tiene atributo `role`; con acceso directo explotaría con `AttributeError`. Acá devuelve `None`, que no está en el mapa, y el resultado es `False`. `frozenset` y `getattr` son funciones built-in de Python: no necesitan `import`.
- **Deny by default:** rol desconocido, vacío (cuentas técnicas) o ausente → conjunto vacío → sin permisos.

Las claves son miembros del enum, pero el lookup funciona con el string que viene de la base, porque los `TextChoices` de Django *son* strings.

Este paso no crea permisos en la base ni protege endpoints: son strings de negocio de la aplicación. Los permisos de Django (`Permission`) son otra cosa, atada a los modelos. Aplicar estos permisos en las vistas (`permission_classes`, filtrado por alcance) queda para el issue #13.

## Paso 8: tests

Los tests fijan las reglas de los pasos anteriores para que un cambio futuro no las rompa en silencio: la cuenta técnica no tiene rol, `createsuperuser` fuerza `is_staff`/`is_superuser`, cada rol tiene exactamente sus permisos, y un usuario sin rol o anónimo no tiene ninguno.

Se escribieron con la misma convención que el resto del proyecto:

- `TestCase` de Django: cada test corre en una transacción que se revierte, así la base de desarrollo queda intacta.
- `setUpTestData`: los objetos de prueba se crean una sola vez por clase.
- Se ejercita la interfaz pública: el manager (`objects.create_user`, `objects.create_superuser`) y la función `has_app_permission`.

```bash
uv run python manage.py test accounts
```

Son 9 tests: 3 del modelo (`UserModelTests`) y 6 de permisos (`HasAppPermissionTests`). El test del usuario anónimo es el que justifica el `getattr` del paso 7: sin él, ese caso explotaría.

## Qué sigue (todavía no implementado)

1. **Asignaciones de cada usuario a Zona, Edificio o Unidad** (paso 4 del issue #27): falta el modelo `Unit` en la app `structure`, que depende de #11. Recién ahí se define cómo se relaciona cada usuario con sus edificios o unidades.
2. **Aplicar los permisos en las vistas** (#13): proteger endpoints y filtrar las consultas por el alcance asignado a cada usuario.
3. **Login, JWT e invitaciones** (#12): quedan fuera de este PR a propósito.
