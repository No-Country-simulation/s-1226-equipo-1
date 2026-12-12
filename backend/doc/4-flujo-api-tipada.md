# Flujo de una API tipada: de Django al frontend

Bitácora de la implementación de un flujo completo: modelo en Django → endpoint REST → contrato OpenAPI → tipos generados en el frontend. El objetivo es que los tipos de datos se definan **una sola vez** en el backend y el frontend los genere, sin duplicarlos a mano.

Cada paso indica los comandos ejecutados y qué hacen. Las decisiones de diseño se registran aparte, en [docs/decisiones-adr](../../docs/decisiones-adr/README.md).

## Resumen de pasos

| N.º | Paso | Estado |
|-----|------|--------|
| 1 | [Preparar la rama](#1-preparar-la-rama) | Hecho |
| 2 | [Levantar PostgreSQL](#2-levantar-postgresql) | Hecho |
| 3 | [Decidir el borrado de zonas](#3-decidir-el-borrado-de-zonas) | Hecho |
| 4 | [Crear la app y los modelos](#4-crear-la-app-y-los-modelos) | En curso |

## 1. Preparar la rama

La rama parte de `feat/backend-postgresql`, que ya tiene Django conectado a PostgreSQL.

```bash
git switch -c learn/openapi-types feat/backend-postgresql
```

| Comando | Qué hace |
|---------|----------|
| `git switch -c <rama> <base>` | Crea la rama nueva a partir de `<base>` y se cambia a ella |

## 2. Levantar PostgreSQL

Requiere `backend/.env` (ver [PostgreSQL en el backend](2-postgresql.md)).

```bash
cd backend
docker compose up -d
uv run python manage.py check --database default
```

| Comando | Qué hace |
|---------|----------|
| `docker compose up -d` | Levanta el contenedor de PostgreSQL en segundo plano |
| `manage.py check --database default` | Revisa la configuración de Django y prueba la conexión con la base. Si todo está bien, responde `System check identified no issues` |

## 3. Decidir el borrado de zonas

Antes de escribir el modelo hay que decidir qué pasa con los edificios cuando se borra su zona, porque Django obliga a elegirlo en la clave foránea (`on_delete`).

| Opción de Django | Qué pasa con los edificios al borrar la zona |
|------------------|----------------------------------------------|
| `CASCADE` | Se borran junto con la zona |
| `SET_NULL` | Siguen existiendo, sin zona (la columna queda en `NULL`) |
| `PROTECT` | Nada: Django impide borrar la zona y lanza `ProtectedError` |

**Decisión:** `PROTECT`. Una zona con edificios no se puede borrar. Ver [ADR 0001](../../docs/decisiones-adr/0001-zona-con-edificios-no-se-borra.md).

## 4. Crear la app y los modelos

```bash
cd backend
uv run python manage.py startapp structure
```

| Comando | Qué hace |
|---------|----------|
| `manage.py startapp structure` | Crea la carpeta `structure/` con la estructura de una app de Django: `models.py`, `views.py`, `admin.py`, `apps.py`, `tests.py` y `migrations/` |

La app se llama `structure` porque agrupa toda la jerarquía Zona → Edificio → Unidad en un solo módulo. Ver [ADR 0002](../../docs/decisiones-adr/0002-una-app-structure-para-la-jerarquia.md) y [Apps y cohesión](5-conceptos-de-django.md#apps-y-cohesión).

Modelos a definir en `structure/models.py`:

| Modelo | Campos |
|--------|--------|
| `Zone` | `name`: texto, único |
| `Building` | `name`: texto (120) · `address`: texto (200) · `floors`: entero no negativo · `zone`: clave foránea a `Zone` con `PROTECT` |
