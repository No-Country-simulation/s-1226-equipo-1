# Integración frontend-backend de Ediflow

Este documento describe el estado comprobable de la rama `feat/backend-deliveries-integration`, sus contratos y las pantallas que el frontend puede conectar. Una pantalla está integrada solo cuando existe una ruta funcional que consume el endpoint y muestra o modifica datos persistidos; tener modelos o pruebas no alcanza.

## Diseños Stitch revisados

Se revisó `stitch_ediflow_design.zip` sin modificarlo ni agregarlo al repositorio. `ediflow_admin_0.1_inicio_panel_general_*` es el panel de administración con atención del día, accesos rápidos y resúmenes por módulo; incluye ejemplos de visitas, paquetes y solicitudes, además de finanzas que no están en estos contratos. `dashboard_definitivo_*` e `inicio_residente_*` muestran la vista de inicio del residente con pendientes de paquete, reporte y área común. `visitas_y_paquetes_dashboard_*` agrupa actividad de visitas y entregas para operación; muestra visitas con pase QR, que todavía no tienen API integrada. No encontré un dashboard independiente solo para recepción. También hay variantes claras/oscuras y tamaños móvil, tablet y escritorio. Los archivos `visitas_paquetería_claro` y `visitas_paquetería_oscuro` muestran el listado de paquetes del residente, búsqueda por guía o paquetería, paquetes pendientes y la acción de mostrar QR. `reas_comunes_dashboard_*` muestra espacios y opciones de reservación con datos de diseño; el backend no mantiene catálogo ni disponibilidad. `delivery_propuesta_c_visual*` es una variante de tarjeta de delivery.

El sistema de diseño `condoresidente_aero_lima_design_system.md` define superficies Aero/neutras, acento Lima para foco/selección, semáforo, familias cromáticas por módulo, tipografías Mulish/Instrument Sans/Source Code Pro, tarjetas con bordes finos y espaciado móvil de 16 px. Los HTML son referencias visuales; sus datos de ejemplo no se usan como datos de API.

## Matriz de integración

| Pantalla | Rol | Acción | Datos que necesita | Endpoint / método | Backend | Integración frontend | Pendiente |
|---|---|---|---|---|---|---|---|
| Login | Administrador, seguridad, residente | Iniciar/cerrar sesión | API: `email`, `password`; respuesta: tokens JWT | `/api/auth/login/` POST; `/api/auth/refresh/` POST; `/api/auth/logout/` POST | Implementado en `main` | Pendiente: no existe pantalla ni cliente autenticado | Stitch muestra edificio + contraseña y no email; resolver cómo se obtiene el email/identidad antes de conectar el formulario. Construir persistencia segura y ciclo refresh/logout |
| Activar cuenta | Administrador, residente, seguridad invitado | Validar invitación y crear cuenta | token, username, nombres, password | `/api/invitations/activate/` POST | Implementado en `main`; invitación por correo en `/api/invitations/` POST | Pendiente: faltan rutas `/activate` y formulario | Conectar token, errores, alta y navegación a login |
| Dashboard | Administrador, seguridad, residente, mantenimiento | Ver resumen, edificios visibles y actividad reciente | contadores permitidos por rol, eventos recientes | `/api/dashboard/` GET | Implementado; agregado solo desde paquetes, eventos y tickets existentes | Pendiente: no existe ruta dashboard en el frontend | Conectar tarjetas y actividad; visitas no aparecen en la respuesta porque el modelo/API aún no está integrado |
| Usuarios | Administrador | Listar, editar rol/asignaciones e invitar | usuario, rol, edificios, unidades, email | `/api/users/` GET; `/api/users/{id}/` GET/PATCH/PUT; `/api/invitations/` POST | Parcial: API existente; ahora admite también el rol `maintenance`; las asignaciones se validan con los edificios del administrador | Pendiente: sin pantallas de usuario/invitación | Crear rutas y formularios; coordinar con PR #80, que sigue abierto |
| Edificios | Administrador | Listar y crear | zona, nombre, dirección, pisos | `/api/buildings/` GET/POST; `/api/buildings/{id}/` GET/PUT/PATCH/DELETE | Implementado | Parcial: la ruta actual lista y crea edificios; no presenta actualización/eliminación | Completar acciones y autenticación |
| Unidades | Administrador, residente | Administrar y consultar unidades asignadas | edificio, nombre; asignación a residente | `/api/units/` GET/POST; `/api/units/{id}/` GET/PUT/PATCH/DELETE | Implementado en `main` | Pendiente | Crear pantallas y selector dependiente de edificio |
| Zonas | Administrador | Listar y administrar zonas | nombre y edificios asociados | `/api/zones/` GET/POST; `/api/zones/{id}/` GET/PUT/PATCH/DELETE | Implementado en `main` con permisos y alcance | Pendiente | Crear pantallas y resolver el flujo de zonas sin edificios |
| Visitantes y bitácora | Seguridad, administrador | Autorizar visita, registrar entrada/salida y consultar historial | visitante, edificio/unidad, actor, fechas, estado | Definido por PR #74 (todavía abierto; no está en esta rama basada en `origin/main`) | Pendiente en esta rama; implementación propuesta en PR abierto | Pendiente | Integrar solo después de acordar la base del PR #74 y generar sus tipos |
| Paquetería | Seguridad/administrador: recibir y entregar; residente: consultar sus paquetes | Registrar recepción, buscar, ver detalle, corregir datos y marcar entrega | carrier, guía, descripción, edificio, unidad, destinatario, actores y horas | `/api/packages/` GET/POST; `/api/packages/{id}/` GET/PATCH; `/api/packages/{id}/deliver/` POST | Implementado en esta rama | Pendiente: Stitch tiene lista de paquetes del residente, pero no hay página frontend | Conectar lista/pendientes/búsqueda; falta interfaz de caseta para recibir y confirmar entrega. Stitch también muestra QR/PIN y “Mostrar QR”; este contrato aún no emite ni verifica QR/PIN |
| Mudanzas | Administrador, seguridad/recepción | Registrar y actualizar evento de mudanza | edificio, unidad, fecha/hora inicial/final, estado, observaciones, actor | `/api/building-events/` GET/POST; `/api/building-events/{id}/` GET/PATCH | Implementado en esta rama; el personal registra `move` como `scheduled` o `completed` | Pendiente: sin pantalla de mudanzas en frontend | Conectar registro de bitácora y filtros; decidir si residentes podrán solicitar mudanzas en una fase posterior |
| Áreas comunes | Residente: solicitar; administrador/seguridad: aprobar, cerrar o registrar uso directo | Solicitar una reserva o registrar uso sin solicitud previa | nombre del área, edificio/unidad, rango de horas, estado, observaciones, actor | `/api/building-events/` GET/POST; `/api/building-events/{id}/` GET/PATCH | Implementado en esta rama; residentes crean `requested`; staff crea `scheduled`/`completed` y cambia solicitudes a `scheduled`, `completed` o `cancelled` | Pendiente; Stitch incluye dashboard, catálogo/reserva y mis reservaciones | Conectar pantallas; el nombre del área es texto libre en el MVP, no hay catálogo configurable ni control de solapamientos |
| Mantenimiento | Residente/seguridad: reportar; administrador: asignar/cerrar; mantenimiento: trabajar tickets asignados | Reportar, asignar, agregar actualizaciones y resolver incidencia | unidad o ubicación común, título, descripción, foto, responsable, estado, solución e historial | `/api/maintenance/tickets/` GET/POST; `/api/maintenance/tickets/{id}/` GET; `/api/maintenance/tickets/{id}/assign/` POST; `/api/maintenance/tickets/{id}/updates/` POST; `/api/maintenance/tickets/{id}/close/` POST | Implementado en esta rama; técnicos internos son usuarios con rol `maintenance`; proveedores externos se guardan por nombre sin cuenta | Pendiente: Stitch muestra reportes de arreglos/daños, pero no hay pantalla de mantenimiento en frontend | Conectar rutas/formularios; configurar almacenamiento de fotos en producción |

### Lectura de estados

- **Implementado:** la API expone el flujo necesario en esta rama/base indicada.
- **Parcial:** existe una parte del flujo, pero faltan operaciones o la pantalla.
- **Pendiente:** no hay una API/route funcional que permita completar la acción.

## Paquetería: contrato API

Todas las rutas requieren `Authorization: Bearer <access>`, excepto que la respuesta de login entrega el token. Seguridad y administración pueden operar paquetes de sus edificios asignados. Un residente solo puede consultar los paquetes asociados a su cuenta y no puede recibir ni marcar paquetes como entregados. La API filtra por alcance; ocultar controles en el frontend no reemplaza estas validaciones.

### `POST /api/packages/` — registrar recepción

Permiso: `manage_packages` (administrador y seguridad). `carrier`, `building`, `unit` y `recipient` son obligatorios; `tracking_reference` y `description` son opcionales. `received_by` y `received_at` los fija el backend.

```json
{
  "carrier": "DHL Express",
  "tracking_reference": "DHL-5501",
  "description": "Sobre",
  "building": 3,
  "unit": 21,
  "recipient": 48
}
```

Respuesta `201 Created`:

```json
{
  "id": 91,
  "carrier": "DHL Express",
  "tracking_reference": "DHL-5501",
  "description": "Sobre",
  "building": 3,
  "building_name": "Torre Norte",
  "unit": 21,
  "unit_name": "B-203",
  "recipient": 48,
  "recipient_name": "Riley Resident",
  "recipient_email": "riley@example.com",
  "received_by": 7,
  "received_by_name": "Sam Guard",
  "received_at": "2026-12-30T15:30:00Z",
  "delivered_by": null,
  "delivered_by_name": null,
  "delivered_at": null,
  "status": "pending"
}
```

Responde `400` si el edificio está fuera del alcance, la unidad no pertenece al edificio, el destinatario no es residente o no tiene un vínculo activo con la unidad, o los campos no son válidos; `401` sin JWT; `403` sin permiso.

### `GET /api/packages/` — lista, pendientes e historial

Permiso: `view_packages` (todos los roles). Paginación de 50 filas, `page_size` máximo 100. Filtros opcionales: `building=<id>`, `unit=<id>`, `recipient=<id>`, `status=pending|delivered`, y `search=<texto>`. `search` busca guía, paquetería, descripción, nombre/email del destinatario y nombre de unidad. La respuesta usa la forma paginada DRF `{ "count", "next", "previous", "results": [...] }`. Por ejemplo:

```http
GET /api/packages/?status=pending&building=3&search=DHL&page=1
Authorization: Bearer <access>
```

Un estado desconocido o un identificador de filtro no numérico responde `400`. El resultado nunca expone edificios fuera del alcance del usuario; para residentes queda limitado al destinatario autenticado.

### `GET /api/packages/{id}/` — detalle

Permiso: `view_packages`. Devuelve el objeto de respuesta anterior; devuelve `404` para identificadores inexistentes o fuera del alcance.

### `PATCH /api/packages/{id}/` — corregir recepción

Permiso: `manage_packages`. Solo admite `carrier`, `tracking_reference` y `description`, antes de entregar. Edificio, unidad, destinatario, actor y horas no se pueden cambiar. Ejemplo:

```json
{"tracking_reference": "DHL-5501-CORREGIDA"}
```

Responde `200` con el paquete actualizado, `400` si el campo no está permitido o el paquete ya fue entregado, `401` sin JWT, `403` sin permiso y `404` fuera de alcance.

### `POST /api/packages/{id}/deliver/` — entregar al residente

Permiso: `manage_packages`. No requiere cuerpo. El backend registra `delivered_by` como usuario autenticado y `delivered_at` como hora actual. Responde `200` con el paquete y estado `delivered`; una segunda entrega responde `409 Conflict` y no reemplaza la auditoría. Devuelve `404` si el paquete no existe o está fuera del alcance, `401` sin JWT y `403` sin permiso.

## Modelo y estados

`Package` referencia `Building`, `Unit` y `User` existentes; no duplica esas entidades. `received_by` y `received_at` se fijan al crear. `delivered_by`/`delivered_at` se fijan juntos en la operación de entrega, protegidos por bloqueo transaccional y una restricción de base de datos. El estado se deriva de esos campos: `pending` mientras no tenga entrega y `delivered` después. No se admite una transición inversa ni una segunda entrega. Los datos de ubicación y destinatario son inmutables después de registrar la recepción; solo se pueden corregir paquetería, guía y descripción antes de entregar.

## Estado de ramas y dependencias revisadas

- Rama de trabajo: `feat/backend-deliveries-integration`, basada en `origin/main`; no se hizo merge ni push.
- PR #62 (usuarios e invitaciones): cerrado y merged.
- PR #74 (bitácora de visitas): abierto al revisar GitHub; no se asumió integrado. El backend de visitas no se incorporó a esta rama.
- PR #80 (validación de alcance de asignaciones): abierto al revisar GitHub; depende del trabajo de usuarios y se mantiene fuera de esta rama.
- `fix/backend-invitation-email`: existe una rama remota/local, pero la búsqueda de PR por ese head no encontró un PR asociado.
- En esta rama de integración, `User.units` usa `structure.UnitResident` como tabla intermedia. `relationship_type` distingue `owner` y `resident`; `is_active` controla el acceso actual y los datos heredados se migran como `resident`. Esta modificación local todavía no significa que el contrato esté publicado en `main`.
- El frontend actualmente tiene la pantalla de edificios como única ruta de producto. No hay todavía un cliente autenticado ni pantallas de paquetes.
- Se agregó el rol de usuario `maintenance` para el personal interno. Conserva cuenta individual; no se agregó rol SuperAdmin. El nombre de proveedores externos es texto y no crea cuentas.
- El PRD local confirma que el MVP contempla bitácora de paquetes, uso de áreas comunes/mudanzas y tickets de mantenimiento. Finanzas, calendario autogestionado y QR dinámico se plantean como fase 2. La pantalla Stitch que muestra QR/PIN requiere una decisión de producto antes de convertirla en flujo obligatorio del MVP.

## Mudanzas y áreas comunes: contrato API

Las dos operaciones comparten un recurso de bitácora porque registran la unidad responsable, un rango de horas, observaciones y el estado de ocupación. No se crean solicitudes de mudanza por parte del residente en esta entrega.

### `POST /api/building-events/`

Autenticación Bearer JWT. Un residente solo puede crear una solicitud de área común (`event_type=common_area`) para una unidad propia; el backend fija `status=requested`. Seguridad y administración pueden registrar una mudanza (`move`) o uso de área común directamente para un edificio asignado; el estado inicial es `scheduled` o `completed`.

Solicitud de residente:

```json
{
  "event_type": "common_area",
  "common_area_name": "Salón de eventos",
  "building": 3,
  "unit": 21,
  "starts_at": "2027-01-10T14:00:00Z",
  "ends_at": "2027-01-10T17:00:00Z",
  "notes": "Reunión familiar"
}
```

Registro directo de mudanza por recepción:

```json
{
  "event_type": "move",
  "common_area_name": "",
  "building": 3,
  "unit": 21,
  "starts_at": "2027-01-10T09:00:00Z",
  "ends_at": "2027-01-10T12:00:00Z",
  "status": "scheduled",
  "notes": "Ascensor de servicio reservado"
}
```

Respuesta `201 Created` incluye `id`, datos del evento, `status`, `created_by`, `created_by_name`, `created_at`, `updated_by`, `updated_at` y `completed_at`. El rango debe ser válido y la unidad debe pertenecer al edificio; un usuario de staff solo opera en sus edificios asignados.

### `GET /api/building-events/`

Permiso `view_building_events`. Filtros opcionales `building`, `unit`, `event_type=move|common_area` y `status=requested|scheduled|completed|cancelled`. La respuesta es paginada con 50 elementos por página y máximo de 100. Residentes solo ven sus solicitudes; staff ve eventos de edificios asignados.

### `PATCH /api/building-events/{id}/`

Permiso `manage_building_events`, solo administración y seguridad. El cuerpo requiere un estado nuevo y puede incluir `notes`. Transiciones permitidas: `requested → scheduled|cancelled` y `scheduled → completed|cancelled`. Las transiciones inválidas responden `400`; eventos fuera de alcance responden `404`; falta de permiso `403`; falta de JWT `401`.

## Verificación de paquetes

Registrar, filtrar/buscar, consultar detalle, actualizar campos permitidos, entregar una vez, consultar historial, validar roles, asignaciones y alcance están cubiertos por `packages/tests.py`. El contrato se genera desde Django en `frontend/openapi.yaml`; los tipos TypeScript/Zod están generados y `npm run typecheck` pasa.

## Validación PostgreSQL

Se ejecutaron 84 pruebas de `packages`, `operations`, `maintenance` y áreas relacionadas de `accounts`/`structure` en la base aislada `test_ediflow_backend_validation_20261230`, conservada con `--keepdb`. Las 84 pasaron. PostgreSQL expuso y permitió corregir el bloqueo de tickets: las actualizaciones usan `select_for_update(of=("self",))` para bloquear la fila del ticket sin intentar bloquear el lado nullable de las relaciones opcionales. La base de desarrollo existente no se migró ni se modificó. `makemigrations --check --dry-run`, validación OpenAPI con `--fail-on-warn`, Ruff y el typecheck frontend pasan.

## Dashboard: contrato API

### `GET /api/dashboard/`

Requiere JWT y permiso `view_dashboard` (administración, seguridad, residente y mantenimiento). No acepta parámetros. Responde `200` con contadores, edificios visibles y hasta 10 elementos de actividad reciente. Los contadores de una categoría no disponible para el rol son `null`; cero significa que la categoría es consultable y no tiene registros.

```json
{
  "role": "admin",
  "buildings": [{"id": 3, "name": "Torre Norte"}],
  "summary": {
    "pending_packages": 2,
    "pending_common_area_requests": 1,
    "upcoming_moves": 1,
    "open_maintenance_tickets": 3
  },
  "recent_activity": [
    {
      "type": "package",
      "id": 91,
      "title": "Paquete DHL Express",
      "status": "pending",
      "occurred_at": "2026-12-30T15:30:00Z",
      "building": {"id": 3, "name": "Torre Norte"},
      "unit": {"id": 21, "name": "B-203"}
    }
  ]
}
```

Administración y seguridad reciben contadores de paquetes pendientes, solicitudes de áreas comunes en `requested`, mudanzas futuras en `scheduled` e incidencias `open`/`in_progress`, filtrados por sus edificios asignados. Residentes reciben paquetes dirigidos a su cuenta, solicitudes creadas por ellos e incidencias que reportaron; `upcoming_moves` es `null`. Mantenimiento recibe incidencias abiertas/en progreso asignadas a su cuenta y edificios que aparecen en esas asignaciones; las otras tres categorías son `null`. `recent_activity` solo incluye registros dentro del mismo alcance. Sin datos, las listas están vacías y los contadores consultables valen cero.

Responde `401` sin autenticación y `403` si la cuenta autenticada no tiene el permiso. El diseño Stitch también muestra visitas y accesos, pero no existe aún un modelo de visitas integrado en esta rama; el resumen no inventa ese dato.

La ruta dashboard del frontend todavía no existe. El cliente tipado compartido está en `frontend/app/shared/api/client.ts`; el loader puede solicitar `apiClient.GET("/api/dashboard/")` y mapear `summary`/`recent_activity` a las tarjetas. Ese cliente actualmente no agrega JWT, así que antes de mostrar datos reales debe usarse la estrategia de autenticación que implemente el frontend y manejar `401`/`403`. No se modificó la ruta de edificios ni componentes de otros integrantes.

## Mantenimiento: contrato API

### `POST /api/maintenance/tickets/` — crear incidencia

Permiso `create_tickets`; disponible para residentes, seguridad y administración. Requiere `title`, `description` y `building`; también requiere exactamente una ubicación: `unit` **o** `location`. `photo` es opcional y se envía como archivo multipart de imagen. El estado inicial siempre es `open` y el actor se toma del JWT.

```json
{
  "title": "Fuga en pasillo",
  "description": "Hay agua saliendo debajo de la tubería.",
  "building": 3,
  "unit": 21
}
```

Un residente solo puede reportar para su unidad/edificio asignados. Seguridad y administración solo pueden reportar en edificios asignados. La respuesta `201` incluye el ticket y el historial inicial.

### `GET /api/maintenance/tickets/` y `GET /api/maintenance/tickets/{id}/`

Permiso `view_tickets`. Filtros: `building`, `unit`, `status=open|in_progress|closed` y `search` (título o ubicación). Residentes ven los tickets creados por ellos; personal de mantenimiento, solo los tickets asignados a su cuenta; administración y seguridad, los tickets de sus edificios. Las notas internas del historial no se incluyen para residentes ni seguridad.

### `POST /api/maintenance/tickets/{id}/assign/` — asignar responsable

Permiso `assign_tickets` (administración). Envía exactamente una opción:

```json
{"assigned_to": 52}
```

para una cuenta interna con rol `maintenance` asignada al edificio, o:

```json
{"assignee_name": "Servicios Norte S.A."}
```

para un proveedor externo sin cuenta. La asignación cambia el estado a `in_progress` y crea un evento en el historial. Una cuenta de otro edificio responde `400`; un ticket fuera del alcance responde `404`.

### `POST /api/maintenance/tickets/{id}/updates/` — agregar nota al historial

Permiso `manage_tickets`. Administración puede elegir `visibility=public|internal`; mantenimiento solo agrega notas internas aunque envíe `public`. Residentes consultan las notas públicas, no las internas. Ejemplo:

```json
{"comment": "Se aisló la zona para trabajar.", "visibility": "internal"}
```

### `POST /api/maintenance/tickets/{id}/close/` — cerrar incidencia

Permiso `close_tickets` (administración). Solo cierra un ticket `in_progress` y requiere una solución no vacía:

```json
{"solution": "Se cambió el sello de la tubería y se verificó que no haya filtraciones."}
```

Se guardan `closed_by`, `closed_at`, la solución visible para quien reportó y un cambio público en el historial. Un segundo cierre responde `400`.

El campo es `ImageField`; Django/Pillow verifica que el archivo sea una imagen decodificable. Las cargas aceptan JPEG, PNG y WebP y tienen límite predeterminado de 5 MiB, configurable con `MAINTENANCE_PHOTO_MAX_SIZE_BYTES` y `MAINTENANCE_PHOTO_ALLOWED_FORMATS`. En desarrollo se guarda bajo `MEDIA_ROOT` y se sirve solo con `DEBUG`; producción aún requiere almacenamiento persistente, acceso autorizado, límite equivalente en proxy/servidor y credenciales del proveedor en el entorno de despliegue. No se añadieron credenciales ni se tocó `.env`.
