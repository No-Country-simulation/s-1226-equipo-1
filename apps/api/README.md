# Ediflow API

Backend REST con Django + Django REST Framework.

## Requisitos

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Docker (para PostgreSQL local)

## Cómo correr

Desde la raíz del repo:

```bash
docker compose up -d db
cp .env.example .env
```

Después, en `apps/api`:

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

- Health: http://localhost:8000/api/v1/health/
- OpenAPI: http://localhost:8000/api/schema/
- Swagger: http://localhost:8000/api/docs/

## Tests y lint

```bash
uv run pytest
uv run ruff check .
```

## Generar el contrato

Desde `apps/api`:

```bash
uv run python manage.py spectacular --file ../../packages/api-client/openapi.json --validate --fail-on-warn
```
