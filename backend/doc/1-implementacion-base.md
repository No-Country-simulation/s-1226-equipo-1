# Implementación del backend base

El backend es un proyecto **Django 6.1.4** que todavía no tiene código propio. Se armó en tres pasos, que este documento recorre en orden:

1. [Instalación base de Django](#1-instalación-base-de-django): el framework y el esqueleto del proyecto.
2. [Dependencias extra](#2-dependencias-extra): paquetes del ecosistema que se agregaron aparte.
3. [Cambios manuales](#3-cambios-manuales): lo que se modificó a mano después de generar el proyecto.

## 1. Instalación base de Django

```bash
uv init --bare                             # crea un pyproject.toml mínimo
uv add django                              # instala Django
uv run django-admin startproject config .  # genera el esqueleto del proyecto
```

> Django pudo haberse instalado en el mismo `uv add` que las dependencias extra. El resultado es igual: `uv.lock` no registra si fueron uno o varios comandos.

### Qué trae Django

Django trae dos tipos de cosas:

**Dependencias que instala `uv add django`.** Son solo tres:

| Paquete | Para qué lo usa Django |
|---------|------------------------|
| `asgiref` | Soporte asíncrono y ASGI |
| `sqlparse` | Análisis y formato de SQL |
| `tzdata` | Base de zonas horarias (solo se instala en Windows) |

**Apps incluidas dentro del propio paquete** (`django.contrib`). No son dependencias aparte: vienen adentro de Django, y `startproject` ya las deja activadas en `INSTALLED_APPS`:

| App | Para qué sirve |
|-----|----------------|
| `admin` | Panel de administración en `/admin/` |
| `auth` | Usuarios, grupos, permisos y contraseñas |
| `contenttypes` | Registro de modelos (lo usan `admin` y `auth`) |
| `sessions` | Sesiones en el servidor |
| `messages` | Mensajes temporales entre pedidos |
| `staticfiles` | Archivos estáticos (CSS, JS, imágenes) |

> **Django no trae** Django REST Framework, JWT, CORS ni el driver de PostgreSQL. Esos paquetes se instalan aparte (ver [sección 2](#2-dependencias-extra)).

### Qué genera `startproject`

```text
backend/
├── config/             # Proyecto Django: configuración global
│   ├── settings.py     # Configuración
│   ├── urls.py         # Rutas: solo /admin/
│   ├── wsgi.py         # Punto de entrada para servidores WSGI (producción)
│   └── asgi.py         # Punto de entrada para servidores ASGI
└── manage.py           # CLI de Django (runserver, migrate, makemigrations...)
```

`settings.py` queda con valores pensados para desarrollo local:

| Setting | Valor por defecto | Observación |
|---------|-------------------|-------------|
| `SECRET_KEY` | Escrita en el archivo (`django-insecure-...`) | Quedó en el historial de git: no usarla en producción |
| `DEBUG` | `True` | Debería leerse de una variable de entorno |
| `ALLOWED_HOSTS` | `[]` | Solo funciona en localhost |
| `DATABASES` | SQLite | La [especificación técnica](../../docs/Especificación%20técnica.md) define PostgreSQL (Neon) |
| `LANGUAGE_CODE` / `TIME_ZONE` | `en-us` / `UTC` | Opcional: `es-ar` / `America/Argentina/Buenos_Aires` |

## 2. Dependencias extra

```bash
uv add djangorestframework djangorestframework-simplejwt drf-spectacular \
       django-filter django-cors-headers "psycopg[binary]" pillow python-dotenv
```

| Paquete | Para qué sirve | Instala además |
|---------|----------------|----------------|
| `djangorestframework` | Construcción de la API REST | — |
| `djangorestframework-simplejwt` | Autenticación con JWT | `pyjwt` |
| `drf-spectacular` | Esquema OpenAPI y documentación de la API | `inflection`, `jsonschema`, `pyyaml`, `uritemplate` |
| `django-filter` | Filtros en los endpoints | — |
| `django-cors-headers` | Permitir pedidos del frontend desde otro origen | — |
| `psycopg[binary]` | Driver de PostgreSQL | `psycopg-binary`, `typing-extensions` |
| `pillow` | Manejo de imágenes (`ImageField`) | — |
| `python-dotenv` | Lectura de variables desde `.env` | — |

El árbol completo se ve con `uv tree`, y las versiones exactas están en `uv.lock`.

> **Estado:** `psycopg` y `python-dotenv` ya se usan para conectarse a PostgreSQL (ver [PostgreSQL en el backend](2-postgresql.md)). El resto está instalado, pero **todavía no está configurado**: no figura en `INSTALLED_APPS` ni en `MIDDLEWARE`.

## 3. Cambios manuales

Salvo la conexión a PostgreSQL, el código es el que genera `startproject`. Los únicos cambios hechos a mano son estos:

| Cambio | Dónde | Efecto |
|--------|-------|--------|
| Formateo con Black o Ruff (comillas dobles, líneas en blanco) | `config/*.py`, `manage.py` | Solo estilo |
| `.gitignore`; `.venv/`, `db.sqlite3` y `__pycache__/` dejan de versionarse (PR #17) | `backend/` | Cada persona genera esos archivos en su máquina |
| Esta documentación | `backend/doc/` | — |
| `DATABASES` apunta a PostgreSQL y lee la conexión de `.env` | `config/settings.py`, `compose.yaml`, `.env.example` | Ver [PostgreSQL en el backend](2-postgresql.md) |

### Historial en git

| Commit | Fecha | Cambio |
|--------|-------|--------|
| `4e36a37` | 2026-12-09 | Esqueleto del backend. Incluyó por error la `.venv` (4678 archivos, creada en macOS) y un `db.sqlite3` |
| `2641964` (PR #17) | 2026-12-11 | Dejó de versionar `.venv`, `db.sqlite3` y `__pycache__`, y agregó `backend/.gitignore` |

El `db.sqlite3` de aquel commit tenía aplicadas las 18 migraciones de las apps de `django.contrib` y ningún usuario. Es decir: se ejecutó `migrate` una vez, pero sin datos.

La `.venv` no debe versionarse porque contiene binarios propios del sistema operativo. La de aquel commit traía librerías `.dylib` de macOS, que no funcionan en Linux ni en Windows.

### Cómo se verificó

El 2026-12-11 se generó un proyecto limpio con la misma versión de Django y se comparó con este directorio:

```bash
uv venv /tmp/fresh-venv
uv pip install --python /tmp/fresh-venv/bin/python "django==6.1.4" ruff
mkdir /tmp/fresh
/tmp/fresh-venv/bin/django-admin startproject config /tmp/fresh
/tmp/fresh-venv/bin/ruff format /tmp/fresh
diff -r /tmp/fresh backend -x .venv -x __pycache__ -x pyproject.toml -x uv.lock -x .gitignore -x doc
```

Resultado: solo hay dos diferencias.

- `SECRET_KEY`: `startproject` genera una distinta en cada ejecución.
- Una línea en blanco en `manage.py`, por una diferencia entre formateadores.

Además, `uv init --bare` genera un `pyproject.toml` con la misma estructura que el del repositorio.

## Cómo levantarlo

Requisitos: Python 3.12 o superior, [uv](https://docs.astral.sh/uv/) y Docker con Compose.

```bash
cd backend
uv sync                            # crea .venv e instala las versiones exactas de uv.lock
cp .env.example .env               # solo la primera vez
docker compose up -d --wait        # levanta PostgreSQL
uv run python manage.py check      # resultado esperado: "System check identified no issues"
uv run python manage.py runserver  # http://127.0.0.1:8000/admin/
```

Detalle de la configuración y de cómo inicializar la base: [PostgreSQL en el backend](2-postgresql.md).

> **Recomendación:** antes de cargar datos que importen, definir el modelo de usuario propio (ver [Pendientes](#pendientes)). Mientras tanto, la base local se puede borrar sin problema con `docker compose down -v`. Si quedó un `db.sqlite3` de antes, también se puede borrar: el backend ya no lo usa.

## Pendientes

Orden recomendado. Son recomendaciones técnicas, no decisiones aprobadas por el equipo.

- [ ] **Modelo de usuario propio** (`AUTH_USER_MODEL`) con el campo de rol que define la especificación. Conviene hacerlo antes del primer `migrate` de cada entorno: la documentación de Django recomienda definirlo al iniciar el proyecto, porque cambiarlo cuando ya hay migraciones y datos es costoso. La app `structure` ya tiene migraciones, pero no apuntan al usuario: el cambio sigue siendo limpio en una base nueva. En una base local ya migrada hay que recrearla (`docker compose down -v`). Diseño en definición: [Usuarios y roles](3-usuarios-y-roles.md).
- [ ] **Configuración por variables de entorno**: los datos de la base ya se leen de `.env`; faltan `SECRET_KEY`, `DEBUG` y `ALLOWED_HOSTS`.
- [x] **PostgreSQL** como base de datos (ver [PostgreSQL en el backend](2-postgresql.md)).
- [ ] **API**: registrar DRF, SimpleJWT, drf-spectacular, django-filter y corsheaders; agregar `CorsMiddleware`; definir `REST_FRAMEWORK`; exponer `/api/` y `/api/schema/`.
- [ ] **Apps por dominio** según la especificación técnica, por ejemplo `accounts` (usuarios, roles, invitaciones), `structure` (zona, edificio, unidad) y `logbook` (bitácora).
- [ ] **Tests** con `pytest-django`.
