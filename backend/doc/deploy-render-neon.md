# Despliegue del backend en Render con Neon

Esta guía configura el servicio desde el dashboard de Render. No incluye un
`render.yaml`, para que el repositorio no cree recursos al importar un Blueprint.
La aplicación está en `backend/` y usa el runtime Python nativo de Render; no hace
falta un Dockerfile.

## Servicio web

Crear un Web Service desde la rama de integración cuando se autorice su publicación
y usar estos valores:

| Campo | Valor |
| --- | --- |
| Runtime | Python 3 |
| Root Directory | `backend` |
| Python | `3.12.11` (`PYTHON_VERSION`) |
| Build Command | `uv sync --locked --no-install-project --no-dev && uv run --no-sync python manage.py collectstatic --noinput` |
| Start Command | `DATABASE_URL="$MIGRATION_DATABASE_URL" uv run --no-sync python manage.py migrate --noinput && uv run --no-sync python manage.py bootstrap_admin && uv run --no-sync gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --access-logfile - --error-logfile -` |
| Pre-Deploy Command | Dejar vacío; las migraciones se ejecutan al iniciar el servicio, antes del bootstrap y Gunicorn. |
| Health Check Path | `/api/health/` |

El Start Command asigna `MIGRATION_DATABASE_URL` a `DATABASE_URL` solo para el
proceso de migraciones, de modo que Django use la conexión directa de Neon.
Bootstrap y Gunicorn conservan la `DATABASE_URL` pooled configurada para el
tráfico normal. Al ejecutar el comando en cada inicio, `migrate --noinput` debe
terminar antes de crear el primer administrador. `bootstrap_admin` no crea nada
si faltan todas sus variables o si ya existe cualquier usuario.

Configurar `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_USERNAME` y
`BOOTSTRAP_ADMIN_PASSWORD` como variables de entorno en Render antes del primer
inicio. Retirar `BOOTSTRAP_ADMIN_PASSWORD` después de verificar el acceso inicial;
los siguientes inicios omiten la creación porque ya existe un usuario.

El comando de build instala las dependencias fijadas en `uv.lock` y recoge los
estáticos del admin. WhiteNoise los sirve desde el artefacto del despliegue.

## Variables de entorno

Definirlas desde Environment en Render. No copiar valores de desarrollo ni
guardar URLs con contraseña en Git.

| Variable | Requerida | Valor/uso |
| --- | --- | --- |
| `DEBUG` | Sí | `false` |
| `SECRET_KEY` | Sí, secreta | Generar desde Render; no reutilizar una clave local |
| `DATABASE_URL` | Sí, secreta | URL pooled de Neon para el tráfico de Django, con `sslmode=require` |
| `MIGRATION_DATABASE_URL` | Requerida, secreta | URL directa de Neon a la misma rama/base, con `sslmode=require`; usada solo durante `migrate` en Start Command |
| `ALLOWED_HOSTS` | Sí | Host de API, por ejemplo `ediflow-api.onrender.com`; sin esquema ni ruta |
| `CORS_ALLOWED_ORIGINS` | Sí | Origen(es) público(s) exactos del frontend, separados por comas, con esquema y sin ruta |
| `FRONTEND_URL` | Sí | URL pública del frontend; se usa en enlaces de invitación |
| `BOOTSTRAP_ADMIN_EMAIL` | Sí para el primer inicio | Email del administrador inicial |
| `BOOTSTRAP_ADMIN_USERNAME` | Sí para el primer inicio | Username del administrador inicial |
| `BOOTSTRAP_ADMIN_PASSWORD` | Sí para el primer inicio, secreta | Contraseña inicial; no guardar en Git y retirar tras verificar el login |
| `CSRF_TRUSTED_ORIGINS` | Recomendada si se usa sesión | Origen(es) de frontend confiables, incluyendo `https://` |
| `SECURE_SSL_REDIRECT` | Recomendada | `true`; ya es el valor por defecto con `DEBUG=false` |
| `SECURE_HSTS_SECONDS` | Opcional | Por defecto `31536000` en producción |

No establecer `CORS_ALLOW_ALL_ORIGINS`. CORS se limita a `/api/` y a los orígenes
de `CORS_ALLOWED_ORIGINS`. El backend usa JWT (`Authorization: Bearer …`); CORS no
habilita credenciales de cookies.

### Neon y TLS

Copiar las URLs desde **Connect** en Neon; conservar `sslmode=require` (y
`channel_binding=require` si Neon lo incluye). Usar la variante pooled para
`DATABASE_URL` y la directa para `MIGRATION_DATABASE_URL`. Las dos deben apuntar
al mismo proyecto, branch y base. Confirmar el branch antes de guardar variables.
La aplicación nunca imprime estas variables.

### Correo

En desarrollo se conserva el backend de consola. En Render, para enviar
invitaciones, configurar:

```text
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=<host SMTP del proveedor elegido>
EMAIL_PORT=587
EMAIL_HOST_USER=<usuario SMTP>
EMAIL_HOST_PASSWORD=<secreto SMTP>
EMAIL_USE_TLS=true
EMAIL_TIMEOUT=10
DEFAULT_FROM_EMAIL=<remitente autorizado>
FRONTEND_URL=<origen público del frontend>
```

El host, puerto, remitente y TLS dependen del proveedor real. Sin configuración
SMTP, el backend usa consola y los correos no llegan al usuario.

Resend puede conectarse por su interfaz SMTP con el backend existente de Django.
En Render, guarda en el Environment del servicio los valores que el proveedor
proporciona para `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER` y
`EMAIL_HOST_PASSWORD`, junto con `EMAIL_USE_TLS` y un `DEFAULT_FROM_EMAIL`
autorizado por el dominio. No copies credenciales al repositorio ni a archivos
`.env`. El despliegue debe hacerse manualmente cuando se decida activar el envío;
mientras tanto, administración puede compartir los enlaces privados de activación.

## Fotos de mantenimiento

`MaintenanceTicket.photo` se guarda actualmente en `backend/media/tickets/` mediante
almacenamiento local de Django. Ese disco no se considera persistente entre
despliegues ni instancias de Render. WhiteNoise cubre solo archivos estáticos; no
resuelve fotos de usuarios.

Antes de depender de fotos en producción, integrar un backend de almacenamiento
persistente externo y configurar credenciales reales en Render. No hay proveedor,
bucket ni credenciales definidos en este repositorio. Hasta entonces, desplegar
sin depender de que las fotos sobrevivan un reinicio o un nuevo despliegue.

## API y conexión posterior del frontend

Al desplegar, Render asigna un origen HTTPS público a la API. Configurar ese origen
en la configuración existente del cliente frontend y permitir el origen publicado
del frontend en `CORS_ALLOWED_ORIGINS`. Las peticiones protegidas envían el JWT en
`Authorization: Bearer <access>`.

Rutas principales:

- `POST /api/auth/login/`, `POST /api/auth/refresh/`, `POST /api/auth/logout/`.
- Password recovery: `POST /api/auth/password-reset/` and
  `POST /api/auth/password-reset/confirm/`. Recovery returns a clear 503 while
  SMTP is not configured; it does not report that an email was sent.
- `GET /api/dashboard/`.
- Edificios y unidades: `/api/buildings/`, `/api/units/`.
- Paquetes: `/api/packages/`; entrega: `/api/packages/{id}/deliver/`.
- Eventos: `/api/building-events/`.
- Incidencias: `/api/maintenance/tickets/` y sus acciones `assign/`, `updates/`,
  `close/`.
- Contrato OpenAPI: `/api/schema/`; Swagger UI: `/api/schema/swagger-ui/`.
- Salud/readiness: `GET /api/health/`, devuelve 200 si PostgreSQL responde y 503
  con un cuerpo genérico si no está disponible.

La primera conexión frontend recomendada es login/refresh y luego dashboard. No
publicar Swagger ni el admin sin revisar el acceso y la política de despliegue.

## Referencias de plataforma

- [Render: desplegar Django](https://render.com/docs/deploy-django)
- [Render: pre-deploy commands](https://render.com/docs/deploys#pre-deploy-command)
- [Render: health checks](https://render.com/docs/health-checks)
- [Render: versión de Python](https://render.com/docs/python-version)
- [Neon: conexiones seguras](https://neon.com/docs/connect/connect-securely)
- [Neon: cadena de conexión y pooler](https://neon.com/docs/cli/connection-string)
