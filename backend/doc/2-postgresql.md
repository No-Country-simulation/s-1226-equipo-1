# PostgreSQL en el backend

El backend usa PostgreSQL como base de datos. En desarrollo corre en un contenedor de Docker; en producción, la [especificación técnica](../../docs/Especificación%20técnica.md) define Neon.

| Pieza | Qué hace |
|-------|----------|
| ORM de Django | Viene con Django. Traduce los modelos a SQL |
| `psycopg` | Driver: la conexión entre Django y PostgreSQL |
| `dj-database-url` | Convierte `DATABASE_URL` en la configuración `DATABASES` de Django |
| `python-dotenv` | Carga `backend/.env` en las variables de entorno |
| `compose.yaml` | Levanta PostgreSQL 17 en un contenedor |

## Variables de entorno

Django y Docker Compose leen `backend/.env`. Ese archivo no se versiona: se copia desde `backend/.env.example`.

La conexión se configura con una sola variable, `DATABASE_URL`. Es obligatoria y no tiene valor por defecto: si falta, la aplicación no arranca. Es preferible a que en producción arranque conectada a la base equivocada.

| Variable | Obligatoria | Uso |
|----------|-------------|-----|
| `DATABASE_URL` | Sí | URL de conexión a PostgreSQL |
| `DB_PORT` | No | Puerto donde Compose publica el contenedor local. Por defecto, `5432` |

Formato de la URL:

```text
postgresql://USUARIO:CONTRASEÑA@HOST:PUERTO/BASE?opciones
```

| Entorno | Valor |
|---------|-------|
| Contenedor local | `postgresql://ediflow:ediflow@localhost:5432/ediflow` |
| Neon | La URL que muestra el botón **Connect** del panel de Neon, tal cual. Ya incluye `?sslmode=require` |

Los parámetros de la URL (`?sslmode=require&channel_binding=require`) pasan a `OPTIONS` de la conexión. Por eso la URL local no lleva `sslmode`: PostgreSQL usa `prefer` por defecto, y con eso alcanza para el contenedor.

Si la contraseña tiene caracteres especiales (`@`, `:`, `/`, `#`), hay que escribirlos codificados en la URL: por ejemplo, `@` se escribe `%40`. Las URL que da Neon ya vienen codificadas.

Si falta la variable, cualquier comando de `manage.py` falla con este error:

```text
django.core.exceptions.ImproperlyConfigured: Missing environment variable DATABASE_URL. Copy backend/.env.example to backend/.env and fill it in.
```

### Neon: conexión directa o con pooler

Neon da dos URL por base:

- **Con pooler:** el host termina en `-pooler` (por ejemplo, `ep-xxx-pooler.us-east-2.aws.neon.tech`). Pasa por PgBouncer y soporta muchas conexiones. Es la recomendada para la aplicación.
- **Directa:** el host no tiene `-pooler`. Conviene para `migrate`.

PgBouncer trabaja en modo transacción y no soporta cursores del lado del servidor. Antes de usar la URL con pooler en producción, hay que agregar `"DISABLE_SERVER_SIDE_CURSORS": True` a la base en `DATABASES`. Si no, `QuerySet.iterator()` puede fallar.

Las variables que ya existen en el entorno tienen prioridad sobre `.env`. Así, un servidor de producción puede configurarlas sin usar el archivo.

### Leer variables desde la configuración

`settings.py` lee las variables con `get_env_var`, de `config/env.py`. Vive fuera de `settings.py` para que otros archivos de configuración (desarrollo, testing, producción) la reutilicen.

```python
from config.env import get_env_var

get_env_var("DATABASE_URL", required=True)  # falla si no está definida
get_env_var("LOG_LEVEL", default="INFO")  # devuelve "INFO" si no está definida
```

Una variable definida pero vacía (`DATABASE_URL=`) cuenta como no definida.

Sus tests están en `config/test_env.py` y no necesitan la base:

```bash
uv run python manage.py test config
```

## Inicializar una base vacía

Requisitos: Docker con Compose, además de lo indicado en [Cómo levantarlo](1-implementacion-base.md#cómo-levantarlo).

```bash
cd backend
cp .env.example .env                  # solo la primera vez
docker compose up -d --wait           # espera a que PostgreSQL acepte conexiones
uv run python manage.py migrate       # crea las tablas
```

Qué es una migración y qué hace cada comando: ver [Migraciones](5-conceptos-de-django.md#migraciones).

Para ver las tablas sin instalar `psql`, se puede usar el del contenedor:

```bash
docker compose exec db psql -U ediflow -d ediflow -c "\dt"
```

## Comandos de Docker

Todos se ejecutan desde `backend/`, donde está `compose.yaml`.

**Uso diario:** `docker compose up -d --wait` para levantar la base y `docker compose stop` para detenerla. Con esos dos comandos los datos nunca se pierden.

### Dónde viven los datos

| Pieza | Nombre | Qué es |
|-------|--------|--------|
| Contenedor | `ediflow-db-1` | El proceso de PostgreSQL. Es descartable: se puede borrar y volver a crear |
| Volumen | `ediflow_pgdata` | La carpeta donde PostgreSQL guarda los datos. Existe aparte del contenedor |

Los datos **solo se pierden cuando se borra el volumen**. Borrar el contenedor no los afecta.

### Levantar y bajar

| Acción | Comando | Contenedor | Datos |
|--------|---------|------------|-------|
| Levantar la base | `docker compose up -d --wait` | Se crea si no existe; si está detenido, se inicia | Se conservan |
| Detenerla | `docker compose stop` | Queda detenido, no se borra | Se conservan |
| Volver a iniciarla después de `stop` | `docker compose start` | Se inicia | Se conservan |
| Bajarla y borrar el contenedor | `docker compose down` | Se borra, junto con su red | Se conservan: el volumen no se toca |
| Borrar todo y empezar de cero | `docker compose down -v` | Se borra | **Se pierden**: se borra el volumen |

En `docker compose up -d --wait`:

- `-d` corre el contenedor en segundo plano y libera la terminal.
- `--wait` espera a que el `healthcheck` de `compose.yaml` confirme que PostgreSQL acepta conexiones. Así, el `migrate` o el `runserver` que se ejecuten después no fallan por llegar antes que la base.

`docker compose up -d --wait` sirve en todos los casos, incluso después de `stop`, así que `start` no es necesario.

### Ver el estado

| Qué ver | Comando |
|---------|---------|
| Si el contenedor está corriendo | `docker compose ps` (con `-a` también muestra los detenidos) |
| Los logs de PostgreSQL | `docker compose logs db` (con `-f` los sigue en vivo) |
| Si el volumen con los datos existe | `docker volume ls --filter name=ediflow_pgdata` |

### Después de reiniciar la computadora

`compose.yaml` no define una política `restart`. Por eso el contenedor no arranca solo cuando se reinicia la computadora o Docker, y Django responde con `Connection refused`. Alcanza con volver a ejecutar `docker compose up -d --wait`. Los datos siguen en el volumen.

### Cuándo conviene borrar la base

Con `docker compose down -v` se borran todos los datos, incluidos los usuarios. Conviene hacerlo en estos casos:

- **Se cambiaron las credenciales del contenedor en `compose.yaml`.** PostgreSQL solo aplica `POSTGRES_DB`, `POSTGRES_USER` y `POSTGRES_PASSWORD` cuando el volumen se crea. Si el volumen ya existe, las ignora.
- **Se cambió el modelo de usuario** (`AUTH_USER_MODEL`). Ver [Usuarios y roles](3-usuarios-y-roles.md#1-una-sola-tabla-de-usuarios).

Después de borrarla, hay que recrear las tablas y la cuenta de desarrollo:

```bash
docker compose down -v
docker compose up -d --wait
uv run python manage.py migrate
uv run python manage.py createsuperuser   # cuenta para entrar a /admin
```

## Problemas comunes

- **`port is already allocated` al levantar el contenedor:** otro proceso usa el puerto 5432. Agregar `DB_PORT=5433` en `.env` y usar el mismo puerto en `DATABASE_URL`.
- **`password authentication failed`:** el volumen se creó con otras credenciales. Ver [Cuándo conviene borrar la base](#cuándo-conviene-borrar-la-base).
- **`Connection refused`:** el contenedor no está corriendo. Ejecutar `docker compose up -d --wait`. Ver [Después de reiniciar la computadora](#después-de-reiniciar-la-computadora).
