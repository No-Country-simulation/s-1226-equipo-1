### Resumen

Las vistas de zonas (`ZoneListView` y `ZoneDetailView`) no tenían permisos: `REST_FRAMEWORK` no define `DEFAULT_PERMISSION_CLASSES`, así que DRF usaba `AllowAny` y un usuario anónimo podía crear, editar y borrar zonas.

Este PR aplica a las zonas el mismo control que ya tienen los edificios: lectura con `VIEW_ZONES`, escritura con `MANAGE_ZONES` y alcance de datos por asignaciones. Se agregó `ViewManagePermissionMixin` en `accounts/permissions.py`, que reemplaza el `get_permissions()` duplicado de las vistas de edificios.

Es sub-issue de #13.

**Base:** esta rama parte de `feat/backend-jwt-auth` (#54), que incluye `feat/backend-users-roles` (#30). Ninguna de las dos está mergeada en `main` todavía. Por eso, este PR queda en estado `DRAFT`.

### Criterios de aceptación

- [x] Un usuario anónimo recibe 403 en cualquier método sobre zonas.
- [x] Un usuario autenticado sin `view_zones` recibe 403 al listar o ver el detalle.
- [x] Un usuario sin `manage_zones` recibe 403 al crear, editar o borrar.
- [x] Un admin ve y gestiona solo las zonas de su alcance (zonas con al menos un edificio asignado).
- [x] Se mantiene la respuesta 409 al borrar una zona que tiene edificios.
- [x] Tests de zonas actualizados para autenticación y permisos.
- [x] `python manage.py test` en verde (88 tests).

### Commits

1. `feat(backend): add ViewManagePermissionMixin for view and manage permissions`
2. `feat(backend): add view and manage permissions to zone views`
3. `refactor(backend): use ViewManagePermissionMixin in building views`

### Archivos relacionados

- `backend/accounts/permissions.py` (modificado): nuevos permisos `VIEW_ZONES`/`MANAGE_ZONES` asignados al rol `ADMIN` y nueva clase `ViewManagePermissionMixin` (métodos seguros → `view_permission`, resto → `manage_permission`).
- `backend/accounts/tests.py` (modificado): `ViewManagePermissionMixinTests` — verifica que los métodos seguros piden el permiso de lectura y el resto el de escritura.
- `backend/structure/views.py` (modificado): `ZoneListView`/`ZoneDetailView` con `ViewManagePermissionMixin`, `VIEW_ZONES`/`MANAGE_ZONES` y `get_queryset` acotado a las zonas del usuario; `BuildingListView`/`BuildingDetailView` refactorizadas para usar el mismo mixin (se elimina su `get_permissions()` duplicado).
- `backend/structure/tests.py` (modificado): `ZoneEndpointTests` adaptado a usuario autenticado con alcance + `ZonePermissionTests` (anónimo 403, sin permiso de lectura/escritura 403, alcance con 404 fuera de él, 409 al borrar con edificios, y qué permiso pide cada vista).

### Consideraciones

- **Regla de alcance de zonas:** el alcance es "zonas con al menos un edificio asignado al usuario". Una zona sin edificios queda fuera de alcance: `GET`, `PATCH` y `DELETE` sobre ella responden 404 para el admin.

- **Por qué una zona sin edificios queda fuera:** la asignación de usuarios existe solo para edificios (`User.buildings`). `Zone` no tiene relación con `User`, así que al crear una zona no hay forma de asociarla al usuario que la creó. Esto es una limitación del modelo actual, no una regla de negocio decidida.

- **Regla de negocio: no se puede borrar una zona con edificios** (ADR 0001). El `DELETE` responde 409 con `Cannot delete a zone that has buildings.`. Como toda zona dentro del alcance tiene al menos un edificio, un admin no puede borrar zonas por la API con el alcance actual.

- **Posible cambio de modelo:** agregar una relación entre `Zone` y `User` (por ejemplo, `User.zones` como ManyToMany, igual que `User.buildings`) permitiría asociar la zona al usuario que la creó y habilitaría el borrado por parte del admin. Implica migración en `accounts` y un ADR nuevo. Pendiente de decisión.

- **Los permisos de edificios no cambian de comportamiento:** solo se extrajo su lógica al mixin `ViewManagePermissionMixin`.

- **Formato de código pendiente:** al ejecutar `uv run ruff format .`, Ruff detecta archivos que requieren formateo. El alcance del formateo también incluye archivos Markdown (`.md`), por lo que pueden aparecer cambios en documentación. Se decide dejar la normalización del formato de los archivos existentes para un PR separado, evitando mezclar cambios de formato ajenos a la funcionalidad de este PR.

- **Fuera de alcance:** rol Superadmin (todavía no existe como valor de `role`), `DEFAULT_PERMISSION_CLASSES` global y vistas de unidades (tienen su propia issue).

### [FOLLOW-UP]

- Hicimos el refactor del mixin en `structure`: `ViewManagePermissionMixin` ya se usa en las vistas de zonas (`ZoneListView`, `ZoneDetailView`) y de edificios (`BuildingListView`, `BuildingDetailView`).
- Queda hacer lo mismo en **Unit** (`UnitListView`, `UnitDetailView`): hoy no usan el mixin y no tienen permisos definidos (no existen `VIEW_UNITS`/`MANAGE_UNITS`). Se sale fuera del scope de este PR; va en su propia issue/PR.
- En `accounts` el mixin quedó definido en `permissions.py`, pero todavía no hay vistas CRUD de usuarios donde aplicarlo (`accounts/views.py` es un stub). Cuando existan, se aplican ahí siguiendo el mismo patrón (`view_permission`/`manage_permission` + alcance por asignaciones).
- En la app `accounts` ya existe el mixin —el mismo que usa `structure` (`ViewManagePermissionMixin` en `accounts/permissions.py`, importado desde `structure/views.py`)—: a futuro, eliminar duplicaciones reutilizando esa única definición en vez de copiar la lógica de permisos en cada app/vista nueva.
- Queda fuera de este PR el formateo (`ruff format`) de los demás archivos: solo se incluye el formateo de los archivos que toca este PR (`backend/accounts/tests.py`, `backend/structure/tests.py`). El resto de los archivos que Ruff reformatea queda para un PR separado de normalización de formato:
  - `backend/accounts/apps.py`
  - `backend/accounts/migrations/0001_initial.py`
  - `backend/accounts/migrations/0002_user_role.py`
  - `backend/accounts/migrations/0003_user_buildings.py`
  - `backend/accounts/migrations/0004_user_email_ci_unique.py`
  - `backend/doc/4-flujo-api-tipada.md`
  - `backend/structure/admin.py`
  - `backend/structure/migrations/0001_initial.py`
  - `backend/structure/migrations/0002_unit.py`
  - `backend/structure/models.py`
