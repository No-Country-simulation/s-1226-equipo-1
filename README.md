# Ediflow

Monorepo del proyecto Ediflow: gestión operativa de edificios.

## Estructura

- `apps/api/` — API REST con Django + Django REST Framework.
- `apps/web/` — frontend con React + TypeScript + Vite.
- `packages/api-client/` — tipos y cliente HTTP generados desde el OpenAPI de Django.
- `docker-compose.yml` — PostgreSQL local para desarrollo.

La base se arma por capas. La guía completa de ejecución se agrega en el último commit del PR.
