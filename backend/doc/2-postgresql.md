# PostgreSQL en el backend

El backend usa PostgreSQL como base de datos. En desarrollo corre en un contenedor de Docker; en producción, la [especificación técnica](../../docs/Especificación%20técnica.md) define Neon.

| Pieza | Qué hace |
|-------|----------|
| ORM de Django | Viene con Django. Traduce los modelos a SQL |
| `psycopg` | Driver: la conexión entre Django y PostgreSQL |
| `python-dotenv` | Carga `backend/.env` en las variables de entorno |
| `compose.yaml` | Levanta PostgreSQL 17 en un contenedor |

## Variables de entorno

Django y Docker Compose leen el mismo archivo, `backend/.env`. Ese archivo no se versiona: se copia desde `backend/.env.example`.

| Variable | Obligatoria | Valor por defecto | Uso |
|----------|-------------|-------------------|-----|
| `DB_NAME` | Sí | — | Nombre de la base |
| `DB_USER` | Sí | — | Usuario |
| `DB_PASSWORD` | Sí | — | Contraseña |
| `DB_HOST` | No | `localhost` | Host del servidor |
| `DB_PORT` | No | `5432` | Puerto del servidor; Compose también lo usa para publicar el contenedor |
| `DB_SSLMODE` | No | `prefer` | `prefer` para el contenedor local, `require` para Neon |

Si falta una variable obligatoria, cualquier comando de `manage.py` falla con este error:

```text
django.core.exceptions.ImproperlyConfigured: Missing environment variable DB_NAME. Copy backend/.env.example to backend/.env and fill it in.
```

Las variables que ya existen en el entorno tienen prioridad sobre `.env`. Así, un servidor de producción puede configurarlas sin usar el archivo.

## Inicializar una base vacía

Requisitos: Docker con Compose, además de lo indicado en [Cómo levantarlo](1-implementacion-base.md#cómo-levantarlo).

```bash
cd backend
cp .env.example .env                  # solo la primera vez
docker compose up -d --wait           # espera a que PostgreSQL acepte conexiones
uv run python manage.py migrate       # crea las tablas
```

Para ver las tablas sin instalar `psql`, se puede usar el del contenedor:

```bash
docker compose exec db psql -U ediflow -d ediflow -c "\dt"
```

## Operaciones frecuentes

| Acción | Comando | Datos |
|--------|---------|-------|
| Detener la base | `docker compose stop` | Se conservan |
| Volver a levantarla | `docker compose up -d --wait` | Se conservan |
| Borrar la base y empezar de cero | `docker compose down -v` | Se pierden |

Los datos viven en el volumen `ediflow_pgdata`. Las variables `DB_NAME`, `DB_USER` y `DB_PASSWORD` solo se aplican cuando el volumen se crea. Si se cambian en `.env` después, hay que borrar la base con `docker compose down -v` para que se apliquen.

## Problemas comunes

- **`port is already allocated` al levantar el contenedor:** otro proceso usa el puerto 5432. Cambiar `DB_PORT` en `.env`, por ejemplo a `5433`. Django y Compose toman el mismo valor.
- **`password authentication failed`:** el volumen se creó con otras credenciales. Ver el párrafo anterior sobre `docker compose down -v`.
- **`Connection refused`:** el contenedor no está corriendo. Ejecutar `docker compose up -d --wait`.
