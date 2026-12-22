# 0008. Rol en el usuario y permisos por rol definidos en código

| | |
|---|---|
| **Estado** | Aceptada |
| **Fecha** | 2026-12-15 |
| **Afecta** | Backend: modelo `User`, mapa de permisos por rol, criterio con el que las vistas autorizan |
| **Autor** | alelex10 |

## Contexto

Cada usuario tiene exactamente un rol (administrador, residente o seguridad/recepción), y las vistas necesitan saber qué puede hacer quien pide. Hay dos lugares posibles para definir la relación entre rol y permisos: en el código, o en la base de datos editables desde la aplicación. Los permisos editables por un superadmin del negocio están en consulta con el cliente (ADR 0003, en propuesta) y no pueden frenar esta base.

Además, los permisos de Django son por tipo de modelo, no por registro: pueden decir "el administrador puede ver bitácoras", pero no "solo las de su edificio". El alcance por edificio o unidad siempre se resuelve filtrando consultas en código, sea cual sea la opción elegida.

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **Opción A: rol en el usuario + permisos por rol en código** | La relación rol → permisos vive en un solo lugar del código; las vistas preguntan por permiso y no por rol, así que agregar un rol no toca ninguna vista. No depende de ninguna decisión pendiente del cliente | Cambiar un permiso requiere un cambio de código y un deploy; nada se puede editar desde la aplicación |
| Opción B: permisos en la base, editables (grupos y permisos de Django) | Un perfil con permiso puede ajustar qué hace cada grupo sin tocar código | Depende de la consulta pendiente del ADR 0003; el mapa deja de estar en el diff y hay que administrar grupos y permisos como datos |

## Decisión

Se decide la opción A. Cada usuario guarda su rol en un campo propio con valores `admin`, `resident` y `security`. La relación entre roles y permisos se define en un único mapa en código, y las vistas consultan si el usuario tiene un permiso concreto, nunca si tiene un rol concreto. El rol es obligatorio para todas las cuentas, incluidas las técnicas, y la base rechaza cualquier valor fuera de esos tres. Un rol ausente o desconocido (por ejemplo, un usuario anónimo) no tiene ningún permiso de la aplicación: denegado por defecto.

Para una cuenta técnica, `is_superuser` y `role` no se mezclan: en el panel de administración ve todo sin importar su rol, y en la API tiene solo los permisos de su rol, limitados a su alcance.

El superadmin del negocio, cuando se implemente, va a ser un valor más del campo `role` con los permisos que se le asignen en el mapa, no un `is_superuser`: ese campo es un permiso técnico de desarrollo que saltea todos los controles y da acceso completo al panel de administración.

## Consecuencias

**Positivas**

- Hay una única fuente de verdad rol → permisos, revisable en cada PR como cualquier código, y testeable sin base de datos editable.
- Agregar un rol o cambiar qué puede hacer no obliga a buscar ni editar condiciones repetidas en las vistas.
- La base avanza sin esperar la consulta pendiente sobre permisos editables (ADR 0003).

**Negativas**

- Todo cambio en el mapa de permisos es un cambio de código: requiere commit, revisión y deploy; desde la aplicación no se puede ajustar nada.
- Los permisos son strings de negocio de la aplicación, no filas `Permission` de Django: conviven dos sistemas de permisos con nombres parecidos.
- Los permisos por sí solos no expresan el alcance (qué edificios o unidades puede ver cada usuario); ese filtrado es trabajo adicional en las vistas.

## Implementación

- Campo: `role` con `TextChoices` en el modelo `User` (`admin`, `resident`, `security`), obligatorio y con un `CheckConstraint` en la base. `createsuperuser` lo pide a través de `REQUIRED_FIELDS`.
- Mapa: `ROLE_PERMISSIONS` en `accounts/permissions.py`, con conjuntos inmutables de permisos por rol.
- Consulta: `has_app_permission(user, permission)` devuelve `False` ante rol ausente o desconocido.
- Aplicar estos permisos en las vistas y filtrar por alcance queda para el issue de protección de endpoints (#13).
