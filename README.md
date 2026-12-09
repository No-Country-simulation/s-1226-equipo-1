# Ediflow

Monorepo del proyecto Ediflow: gestión operativa de edificios.

La arquitectura sigue una idea simple: **Django es el dueño de todo lo que pasa en el servidor** —datos, reglas y contrato de la API— y el frontend consume ese contrato con tipos generados automáticamente. PostgreSQL es la base, gestionada desde Supabase Cloud en la nube o con Docker en local.

## Estructura

```
apps/
  api/                 API REST con Django + Django REST Framework
  web/                 Frontend con React + TypeScript + Vite
packages/
  api-client/          Tipos y cliente HTTP generados desde el OpenAPI de Django
docker-compose.yml     PostgreSQL local para desarrollo
```

Por qué existe cada carpeta:

- **`apps/api`** — acá viven los modelos, migraciones, permisos y endpoints. Es la única pieza que habla con la base de datos. Django maneja el esquema con migraciones: nadie cambia tablas desde el dashboard de Supabase.
- **`packages/api-client`** — un paquete que se **genera**, no se escribe a mano. Cuando la API cambia, se regenera y el frontend deja de compilar si algo se rompió. Ese es el contrato.
- **`apps/web`** — React consume el cliente tipado. No conoce URLs sueltas ni tipos inventados: todo sale de `@ediflow/api-client`.

## Requisitos

- Python 3.12+ y [uv](https://docs.astral.sh/uv/)
- Node 24+ (incluye `corepack` para usar pnpm)
- Docker (para PostgreSQL local)

## Cómo correr todo

Desde la raíz del repo:

```bash
cp .env.example .env
docker compose up -d db
```

Backend (en una terminal):

```bash
cd apps/api
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

Frontend (en otra terminal):

```bash
corepack pnpm install
corepack pnpm --filter @ediflow/web dev
```

- Frontend: http://localhost:5173
- Health: http://localhost:8000/api/v1/health/
- Swagger: http://localhost:8000/api/docs/
- OpenAPI: http://localhost:8000/api/schema/

## El flujo del contrato

Cada vez que cambia la API:

```bash
# 1. Regenerar el OpenAPI desde Django
cd apps/api
uv run python manage.py spectacular --file ../../packages/api-client/openapi.json --validate --fail-on-warn

# 2. Regenerar los tipos TypeScript
cd ../../packages/api-client
corepack pnpm generate
```

Si el cambio rompe el frontend, `tsc` lo marca antes de llegar a `main`.

## Tests y lint

```bash
cd apps/api
uv run pytest
uv run ruff check .
```

```bash
corepack pnpm --filter @ediflow/web build
```

El build del frontend corre `tsc` primero: typecheck y build en un solo paso.

## Variables de entorno

Todas se configuran en el `.env` de la raíz (ver `.env.example`):

| Variable | Para qué |
| --- | --- |
| `DATABASE_URL` | Conexión a PostgreSQL. En local apunta al Docker; en la nube, al pooler de Supabase con `?sslmode=require`. |
| `DJANGO_SECRET_KEY` | Clave de Django. En producción va como secreto del hosting. |
| `DJANGO_DEBUG` | `1` en local, `0` en producción. |
| `DJANGO_ALLOWED_HOSTS` | Hosts permitidos por Django. |
| `CORS_ALLOWED_ORIGINS` | Origen del frontend autorizado a llamar la API. |
| `VITE_API_BASE_URL` | URL de la API que usa el frontend. **Queda grabada en el build**: si cambia, hay que reconstruir el frontend. |

## Qué sigue

- Login con Google (Django + `django-allauth`), con los grupos `administrador` y `residente`.
- Modelos del dominio: edificios, unidades, residentes, reclamos.
- Deploy: Django como Web Service y el frontend como Static Site (Render es una opción verificada para la demo).
