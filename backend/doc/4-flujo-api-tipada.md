# Flujo de una API tipada: de Django al frontend

Bitácora de la implementación de un flujo completo: modelo en Django → endpoint REST → contrato OpenAPI → tipos generados en el frontend. El objetivo es que los tipos de datos se definan **una sola vez** en el backend y el frontend los genere, sin duplicarlos a mano.

Cada paso indica los comandos ejecutados y qué hacen. Las decisiones de diseño se registran aparte, en [docs/decisiones-adr](../../docs/decisiones-adr/README.md).

## Resumen de pasos

| N.º | Paso | Estado |
|-----|------|--------|
| 1 | [Preparar la rama](#1-preparar-la-rama) | Hecho |
| 2 | [Levantar PostgreSQL](#2-levantar-postgresql) | Hecho |
| 3 | [Decidir el borrado de zonas](#3-decidir-el-borrado-de-zonas) | Hecho |
| 4 | [Crear la app y los modelos](#4-crear-la-app-y-los-modelos) | Hecho |
| 5 | [Crear las tablas con migraciones](#5-crear-las-tablas-con-migraciones) | Hecho |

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

Modelos definidos en `structure/models.py`:

| Modelo | Campo | Tipo de Django | Regla que aplica la base |
|--------|-------|----------------|--------------------------|
| `Zone` | `name` | `CharField(max_length=100)` | Máximo 100 caracteres |
| `Building` | `name` | `CharField(max_length=120)` | Máximo 120 caracteres |
| `Building` | `address` | `CharField(max_length=200)` | Máximo 200 caracteres |
| `Building` | `floors` | `PositiveSmallIntegerField()` | Entero de 0 a 32767 (`CHECK >= 0`) |
| `Building` | `zone` | `ForeignKey(Zone, on_delete=PROTECT, related_name="buildings")` | Debe apuntar a una zona existente. Una zona con edificios no se puede borrar |

`related_name="buildings"` permite recorrer la relación al revés: `zone.buildings.all()` devuelve los edificios de una zona.

> **Pendiente:** por ahora el nombre de una zona no es único, así que pueden existir dos zonas con el mismo nombre. Se revisa más adelante.

Después hay que registrar la app en `config/settings.py` para que Django la tenga en cuenta:

```python
INSTALLED_APPS = [
    # ... Django's own apps ...
    "structure",
]
```

## 5. Crear las tablas con migraciones

Una migración es un archivo de Python que describe un cambio en la estructura de la base. Django lo genera comparando los modelos con las migraciones que ya existen. Se versiona en git junto con el código.

```bash
cd backend
uv run python manage.py makemigrations structure
uv run python manage.py sqlmigrate structure 0001
uv run python manage.py migrate
```

| Comando | Qué hace |
|---------|----------|
| `makemigrations structure` | Compara los modelos con las migraciones existentes y genera `structure/migrations/0001_initial.py`. No toca la base |
| `sqlmigrate structure 0001` | Muestra el SQL que ejecutaría esa migración. No toca la base: sirve para revisar qué se va a crear |
| `migrate` | Ejecuta en la base todas las migraciones pendientes: las de Django (usuarios, sesiones, admin) y las de `structure` |

Resultado de `sqlmigrate`: crea `structure_zone` y `structure_building`, con la columna `zone_id`, su índice, la clave foránea y el `CHECK ("floors" >= 0)`. Qué significa cada parte: ver [Qué traduce Django al crear las tablas](5-conceptos-de-django.md#qué-traduce-django-al-crear-las-tablas).

`migrate` aplicó también las migraciones propias de Django (`admin`, `auth`, `contenttypes`, `sessions`).

