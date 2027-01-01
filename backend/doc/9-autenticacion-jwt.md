# Autenticación JWT: login, refresh, verificación y logout

Este documento explica la conexión de `djangorestframework-simplejwt` (SimpleJWT) sobre la base de usuarios del PR #30. No inventa un mecanismo propio: usa tal cual los endpoints y settings que documenta SimpleJWT para Django REST Framework.

La dependencia ya estaba en `backend/pyproject.toml` (`djangorestframework-simplejwt>=5.5.1`); lo que faltaba era conectarla.

## Paso 1: registrar las apps

En `config/settings.py`, después de `rest_framework`:

```python
INSTALLED_APPS = [
    # ...
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    # ...
]
```

**Para qué:** `rest_framework_simplejwt` habilita la autenticación JWT. `token_blacklist` trae las tablas y migraciones para revocar tokens (logout): al hacer `migrate`, Django crea las tablas de la blacklist con las migraciones que ya trae el paquete.

## Paso 2: declarar la clase de autenticación

```python
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ),
}
```

**Para qué:** con esto, cualquier vista puede identificar al usuario desde el header `Authorization: Bearer <access>`. `SessionAuthentication` queda segunda para que el browsable API y el `/admin` sigan funcionando con sesión de Django.

Ojo: declarar la clase de autenticación **no** obliga a estar logueado en todas las rutas. Quién puede pasar sigue decidiéndolo cada vista con sus permisos (en edificios, `HasAppPermission` valida el rol del usuario que el token identificó). Aplicar el mismo patrón al resto de las vistas es trabajo de #13.

## Paso 3: exponer los endpoints de autenticación

En `config/urls.py`, las vistas estándar de SimpleJWT:

```python
from rest_framework_simplejwt.views import (
    TokenBlacklistView,
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

urlpatterns = [
    # ...
    path("api/auth/login/", TokenObtainPairView.as_view(), name="auth_login"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="auth_refresh"),
    path("api/auth/verify/", TokenVerifyView.as_view(), name="auth_verify"),
    path("api/auth/logout/", TokenBlacklistView.as_view(), name="auth_logout"),
    # ...
]
```

| Endpoint | Qué hace |
|----------|----------|
| `POST /api/auth/login/` | Login con `email` y `password`. Devuelve `{"access": ..., "refresh": ...}`. |
| `POST /api/auth/refresh/` | Canjea un refresh válido por un access nuevo (y un refresh nuevo, ver Paso 4). |
| `POST /api/auth/verify/` | Valida un token: 200 si es válido; si no, 401 (un refresh en blacklist responde 400, comportamiento de SimpleJWT). |
| `POST /api/auth/logout/` | Logout: mete el refresh en la blacklist (200). Ese refresh ya no sirve más. |

Cualquier usuario activo puede iniciar sesión, tenga el rol que tenga (`admin`, `resident`, `security`). Credenciales inválidas o cuenta inactiva responden 401, por la regla de autenticación por defecto de SimpleJWT. Los endpoints aparecen solos en el schema de OpenAPI (`/api/schema/`) vía drf-spectacular.

El login es **por email**: `SIMPLE_JWT["TOKEN_OBTAIN_SERIALIZER"]` apunta a `EmailTokenObtainPairSerializer` (`username_field = "email"`), y `AUTHENTICATION_BACKENDS` declara primero `accounts.backends.EmailBackend` (busca por `email__iexact`), con el `ModelBackend` de Django segundo para que el `/admin/` siga aceptando el `username` clásico. Ojo: el backend por email asume emails únicos — dos cuentas con el mismo email resuelven a la primera que devuelve la consulta.

## Paso 4: rotación de refresh tokens

```python
SIMPLE_JWT = {
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}
```

**Para qué:** cada llamada a `/api/auth/refresh/` devuelve también un `refresh` nuevo y mete el entregado en la blacklist. Así un refresh robado sirve una sola vez, y el logout del Paso 3 es efectivo de verdad. El resto de los `SIMPLE_JWT` queda con los defaults de la librería (access 5 minutos, refresh 1 día, firma con `SECRET_KEY`).

## El flujo completo de una petición protegida

1. El cliente hace login en `POST /api/auth/login/` y guarda `access` y `refresh`.
2. Llama a la API con `Authorization: Bearer <access>`.
3. `JWTAuthentication` valida la firma y la expiración, y deja al usuario en `request.user`.
4. El permiso de la vista (`HasAppPermission`) decide según el `role` de ese usuario: sin permiso → 403. Al crear un building (`POST`), el creador queda asignado al edificio (`perform_create` en `BuildingListView`), así le aparece en su lista filtrada por usuario.
5. Cuando el access vence, el cliente pide otro a `/api/auth/refresh/` con el refresh. Al cerrar sesión, lo manda a `/api/auth/logout/`; el access en curso sigue válido hasta que vence (5 minutos por defecto), porque el JWT es stateless — lo que se revoca al instante es el refresh.

Sin token, una ruta protegida responde **401** (no autenticado): como `JWTAuthentication` es la primera clase y anuncia `WWW-Authenticate: Bearer`, DRF distingue "no sé quién sos" (401) de "sé quién sos pero no tenés permiso" (403).

## Cómo probarlo

```bash
cd backend

# Login: devuelve {"access": "...", "refresh": "..."}
curl -s -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "..."}'

# Ruta protegida con el access
curl -s http://localhost:8000/api/buildings/ \
  -H "Authorization: Bearer <access>"

# Tests
uv run python manage.py test accounts.tests.JwtAuthenticationTests
```

## Recuperación de contraseña

- `POST /api/auth/password-reset/` recibe `{ "email": "..." }`. Cuando SMTP
  funciona, envía un enlace temporal a la cuenta activa si existe. La respuesta
  no revela si el correo está registrado.
- `POST /api/auth/password-reset/confirm/` recibe `uid`, `token` y
  `new_password`. El token lo genera Django, vence según
  `PASSWORD_RESET_TIMEOUT` y queda invalidado después del cambio.
- Si `EMAIL_BACKEND` sigue en consola o faltan host/remitente SMTP, el primer
  endpoint devuelve 503 con instrucciones para contactar al administrador. No
  registra una solicitud como enviada.
- La configuración usa `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`,
  `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_TIMEOUT`,
  `DEFAULT_FROM_EMAIL` y `FRONTEND_URL`; no requiere valores nuevos.

## Fuera de alcance

- Invitaciones y enlaces de activación: se implementaron después; ver [10-usuarios-e-invitaciones.md](./10-usuarios-e-invitaciones.md).
- Permisos en el resto de las vistas (`Zone*`, `Unit*`): #13.
