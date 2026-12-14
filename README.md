# Ediflow

Ediflow centraliza la gestión operativa de edificios en una sola fuente de información: edificios, unidades, residentes, accesos, deliveries, reservas e incidencias. Hoy esa información está repartida entre chats, planillas y herramientas sueltas.

El repositorio tiene dos aplicaciones independientes: una API REST en Django (`backend/`) y una aplicación web en React Router (`frontend/`).

## Tecnologías

| Parte | Tecnologías |
|-------|-------------|
| Backend | Python 3.12, Django 6.1, Django REST Framework, Simple JWT, drf-spectacular (OpenAPI) |
| Frontend | React 19, React Router 8 (modo framework), TypeScript, Vite, Tailwind CSS 4 |
| Base de datos | PostgreSQL 17: en un contenedor de Docker en desarrollo, y en Neon en producción |
| Herramientas | uv (dependencias de Python), npm, Docker Compose, Ruff (lint y formato de Python), ESLint |

El detalle de versiones está en [especificaciones tecnológicas](docs/especificaciones-tecnologicas.md).

## Requisitos

- Python 3.12 o superior
- [uv](https://docs.astral.sh/uv/)
- Docker con Compose
- Node.js 24 (la versión de la imagen de Docker del frontend) y npm

## Levantar el proyecto

Cada parte corre en su propia terminal.

### Backend

```bash
cd backend
uv sync                            # crea .venv e instala las dependencias de uv.lock
cp .env.example .env               # solo la primera vez: credenciales de la base local
docker compose up -d --wait        # levanta PostgreSQL y espera a que acepte conexiones
uv run python manage.py migrate    # crea o actualiza las tablas
uv run python manage.py runserver  # http://127.0.0.1:8000
```

Para detener la base sin perder los datos: `docker compose stop`. Las variables de entorno y el resto de los comandos de Docker están en [PostgreSQL en el backend](backend/doc/2-postgresql.md).

### Frontend

```bash
cd frontend
npm install   # instala las dependencias
npm run dev   # http://localhost:5173
```

## Endpoints disponibles

Con el backend levantado, cada URL se puede abrir en el navegador. Django REST Framework muestra la respuesta y formularios para probar `POST`, `PUT` y `DELETE`.

| URL | Métodos | Qué hace |
|-----|---------|----------|
| `/api/zones/` | `GET`, `POST` | Lista las zonas y crea una |
| `/api/zones/<id>/` | `GET`, `PUT`, `DELETE` | Ve, edita o borra una zona. No se puede borrar si tiene edificios: responde `409` |
| `/api/buildings/` | `GET`, `POST` | Lista los edificios y crea uno |
| `/admin/` | — | Panel de administración de Django |

## Comandos útiles

Los comandos de `uv` y de Docker se ejecutan desde `backend/`, donde están `pyproject.toml` y `compose.yaml`. Desde la raíz del repositorio fallan, por ejemplo con `Failed to spawn: ruff`.

| Parte | Comando | Qué hace |
|-------|---------|----------|
| Backend | `uv run ruff check .` | Revisa errores y estilo |
| Backend | `uv run ruff format .` | Aplica el formato estándar |
| Backend | `uv run python manage.py makemigrations` | Genera migraciones a partir de los modelos |
| Backend | `docker compose down -v` | Borra la base local con todos sus datos, para empezar de cero |
| Frontend | `npm run lint` | Revisa el código con ESLint |
| Frontend | `npm run typecheck` | Genera los tipos de rutas y valida TypeScript |
| Frontend | `npm run build` | Compila la versión de producción |

## Estructura

| Carpeta | Contenido |
|---------|-----------|
| `backend/` | API en Django. Guías de implementación en [`backend/doc/`](backend/doc/) |
| `frontend/` | Aplicación web en React Router |
| `docs/` | Requerimientos, alcance del MVP, backlog y especificaciones |
| `docs/decisiones-adr/` | [Decisiones de arquitectura](docs/decisiones-adr/README.md) en formato ADR |
