# Bitácora de visitas

La app Django `access` implementa autorizaciones de acceso, registro de entrada y salida e historial. Los visitantes son datos del registro; no se crean cuentas para proveedores ni visitantes.

## Modelos

- `AccessAuthorization`: visitante, documento y teléfono opcionales, motivo, edificio, unidad opcional, usuario que autorizó, periodo de validez y fecha de consumo. `used_at` se establece al registrar la entrada.
- `AccessRecord`: un solo registro por visita. Guarda visitante, edificio/unidad, entrada, responsable de entrada y salida/responsable de salida. La autorización es opcional para permitir registros manuales y tiene relación uno a uno con el registro.
- Edificio y unidad reutilizan `structure.Building` y `structure.Unit`; los responsables usan `accounts.User`.

La unidad, si se informa, debe pertenecer al edificio. El alcance actual de la bitácora se aplica con `User.buildings`, porque solo administración y seguridad pueden usarla. La relación `UnitResident` ahora identifica vínculos activos `owner` o `resident`; cualquier futuro flujo de residente que consulte unidades debe filtrar `is_active=True` y no inferir el vínculo desde el rol global de la cuenta.

## Reglas

- Solo usuarios autenticados con permiso `EDIT_LOGBOOK` pueden crear autorizaciones, registrar entradas o salidas. Los roles `admin` y `security` tienen ese permiso en la matriz vigente.
- `VIEW_LOGBOOK` habilita consultas de autorización e historial. Las respuestas solo incluyen edificios asignados al usuario. Un recurso fuera de alcance se presenta como 404.
- Una autorización debe estar dentro de su periodo de validez. Se consume dentro de una transacción con `select_for_update()` y se enlaza al registro mediante una relación uno a uno. PostgreSQL bloquea la fila durante el consumo; la restricción única de base de datos queda como defensa adicional.
- La segunda entrada con una autorización usada devuelve 409. Entradas manuales no requieren autorización previa.
- La salida actualiza el registro existente. Un segundo cierre devuelve 409. La base de datos impide una fecha de salida anterior a la entrada y exige responsable cuando existe salida.
- Las marcas de tiempo de entrada, salida y consumo las genera el servidor.
- La base de datos exige `valid_until >= valid_from`; el intervalo admite inicio y fin iguales.

## Decisiones de diseño

- `AccessAuthorization` guarda los datos previstos del visitante. `AccessRecord` conserva una copia histórica de esos datos al momento del ingreso, por lo que cambios futuros en la autorización no deben reescribir lo que quedó asentado en la bitácora.
- Los registros manuales no tienen autorización asociada; por eso necesitan guardar sus propios datos del visitante. `AccessRecord.clean()` verifica que los datos copiados coincidan con la autorización cuando existe una relación, y no aplica esa comparación a registros manuales. El check-in autorizado centraliza la copia desde la autorización.
- La vigencia de la autorización se comprueba al ingresar. Una salida posterior a `valid_until` se permite porque la autorización controla el ingreso, no la salida.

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

- La relación `UnitResident.relationship_type` está implementada en esta rama. Los modelos de visitas guardan una unidad opcional y conservan el alcance de bitácora por edificio del personal; no crean cuentas separadas para propietarios o residentes.
- El backend expone los endpoints para el historial. La conexión de formularios y vistas frontend queda para la tarea coordinada de integración.
