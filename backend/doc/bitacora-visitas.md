# Bitácora de visitas

La app Django `access` implementa autorizaciones de acceso, registro de entrada y salida e historial. Los visitantes son datos del registro; no se crean cuentas para proveedores ni visitantes.

## Modelos

- `AccessAuthorization`: visitante, documento y teléfono opcionales, motivo, edificio, unidad opcional, usuario que autorizó, periodo de validez y fecha de consumo. `used_at` se establece al registrar la entrada.
- `AccessRecord`: un solo registro por visita. Guarda visitante, edificio/unidad, entrada, responsable de entrada y salida/responsable de salida. La autorización es opcional para permitir registros manuales y tiene relación uno a uno con el registro.
- Edificio y unidad reutilizan `structure.Building` y `structure.Unit`; los responsables usan `accounts.User`.

La unidad, si se informa, debe pertenecer al edificio. El alcance actual se aplica con `User.buildings`. La consulta de alcance por unidad está aislada en `BuildingScopeMixin.accessible_units`; no se restringe a residentes mientras el modelo `UnitResident.relationship_type` no esté integrado.

## Reglas

- Solo usuarios autenticados con permiso `EDIT_LOGBOOK` pueden crear autorizaciones, registrar entradas o salidas. Los roles `admin` y `security` tienen ese permiso en la matriz vigente.
- `VIEW_LOGBOOK` habilita consultas de autorización e historial. Las respuestas solo incluyen edificios asignados al usuario. Un recurso fuera de alcance se presenta como 404.
- Una autorización debe estar dentro de su periodo de validez. Se consume dentro de una transacción con `select_for_update()` y se enlaza al registro mediante una relación uno a uno. PostgreSQL bloquea la fila durante el consumo; la restricción única de base de datos queda como defensa adicional.
- La segunda entrada con una autorización usada devuelve 409. Entradas manuales no requieren autorización previa.
- La salida actualiza el registro existente. Un segundo cierre devuelve 409. La base de datos impide una fecha de salida anterior a la entrada y exige responsable cuando existe salida.
- Las marcas de tiempo de entrada, salida y consumo las genera el servidor.

## API

Los endpoints usan JWT integrado en `main` (`Authorization: Bearer <access-token>`). El esquema se publica en `/api/schema/` y Swagger UI en `/api/schema/swagger-ui/`.

### Crear autorización

`POST /api/access/authorizations/`

```json
{
  "visitor_name": "Taylor Visitor",
  "visitor_document": "ID-123",
  "visitor_phone": "+591 70000000",
  "purpose": "Guest",
  "building": 1,
  "unit": 12,
  "valid_from": "2026-12-23T14:00:00Z",
  "valid_until": "2026-12-23T18:00:00Z"
}
```

`visitor_document`, `visitor_phone`, `purpose`, `unit` y `valid_from` son opcionales. La respuesta incluye `authorized_by`, `used`, `used_at` y `created_at`.

### Consultar autorizaciones

`GET /api/access/authorizations/`

Filtros opcionales: `building`, `unit`, `visitor` (nombre o documento), `date_from`, `date_to` (`YYYY-MM-DD`) y `status=available|used`. Respuesta paginada; `page_size` acepta hasta 100.

### Registrar entrada

`POST /api/access/records/check-in/`

Entrada autorizada:

```json
{ "authorization_id": 42 }
```

Entrada manual:

```json
{
  "visitor_name": "Morgan Manual",
  "visitor_document": "ID-456",
  "purpose": "Delivery",
  "building": 1,
  "unit": 12
}
```

La respuesta es `201 Created` con el registro y el responsable. Usar una autorización vencida o aún no válida da 400; volver a usarla da 409.

### Registrar salida

`POST /api/access/records/{id}/check-out/`

No necesita cuerpo. Devuelve el registro actualizado, ahora con `checked_out_at`, `checked_out_by` y `status=checked_out`. Un segundo cierre da 409.

### Historial y detalle

- `GET /api/access/records/`
- `GET /api/access/records/{id}/`

Filtros del listado: `building`, `unit`, `visitor`, `date_from`, `date_to` y `status=checked_in|checked_out`. El historial se pagina con `page` y `page_size`.

## Respuestas de acceso

- 401: falta un JWT válido.
- 403: usuario autenticado sin permiso de bitácora.
- 404: edificio/recurso fuera de las asignaciones o inexistente.
- 400: datos inválidos, unidad de otro edificio, fechas incorrectas o autorización fuera de vigencia.
- 409: autorización consumida, salida repetida o conflicto de unicidad.

## Dependencias pendientes

- `UnitResident.relationship_type` permitirá añadir alcance y validaciones específicas por vínculo residente/unidad. Los modelos de visitas guardan una unidad opcional sin simular esa relación.
- El backend expone los endpoints para el historial. La conexión de formularios y vistas frontend queda para la tarea coordinada de integración.
