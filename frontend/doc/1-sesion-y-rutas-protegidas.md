# Sesión y rutas protegidas

Este documento explica cómo el frontend guarda la sesión en una cookie `httpOnly`, cómo el middleware protege las pantallas privadas y cómo usar la sesión desde una pantalla nueva.

## Idea general

- El login devuelve un `access`, un `refresh` y el `role` del usuario.
- El navegador nunca ve esos tokens desde JavaScript: el servidor de React Router los guarda, junto con el rol, en una cookie `__session` con `HttpOnly`.
- Las pantallas privadas cuelgan de un layout que tiene `authMiddleware`.
- Antes de cargar una pantalla privada, el middleware lee la cookie:
  - Si no hay sesión, redirige a `/login`.
  - Si la sesión no tiene un rol válido (por ejemplo, una cookie anterior a esta versión), la borra y redirige a `/login`.
  - Si el `access` venció, lo renueva contra `/api/auth/refresh/`.
  - Si el refresh no sirve, borra la cookie y redirige a `/login`.
- Cada dashboard declara además su guard de rol con `requireRole`: si la sesión es de otro rol, redirige al dashboard que le corresponde. Es solo UX: la autorización real la sigue haciendo el backend.

## 1. Configurar la cookie (`app/sessions.server.ts`)

`createCookieSessionStorage` configura la cookie y devuelve tres funciones:

| Función          | Qué hace                                                                  |
| ---------------- | ------------------------------------------------------------------------- |
| `getSession`     | Lee la cookie de la request y devuelve un objeto con `.get()` y `.has()`. |
| `commitSession`  | Convierte la sesión en un header `Set-Cookie` para mandar al navegador.   |
| `destroySession` | Devuelve un `Set-Cookie` que borra la cookie.                             |

Importante: `getSession` solo lee. Lo que hagas con `session.set(...)` queda en memoria hasta que mandes `commitSession` en la respuesta.

`getSession` recibe el header `Cookie` crudo, así que el archivo también exporta dos helpers para no repetir ese detalle:

- `getSessionFromRequest(request)`: lee la sesión de la request.
- `redirectToLogin(session)`: destruye la cookie y devuelve el redirect a `/login`.

La cookie queda configurada así:

- `name: "__session"`: nombre de la cookie.
- `httpOnly: true`: el JavaScript del navegador no puede leerla.
- `sameSite: "lax"`: se manda en navegaciones normales y no en requests cruzadas.
- `secure`: solo en producción, porque en desarrollo el frontend corre por `http`.
- `maxAge`: un día, igual que dura el refresh.
- `secrets: [SESSION_SECRET]`: firma la cookie para que no se pueda modificar sin que se note.

`SESSION_SECRET` se carga desde `frontend/.env`. Para desarrollo, copiar `.env.example` a `.env`. En producción hay que pasar la variable por entorno; si falta, el servidor no arranca.

## 2. El middleware (`authMiddleware`)

Vive en `app/shared/auth/auth-middleware.server.ts`.

Un middleware envuelve a la ruta: corre antes y después de su loader, acción y renderizado.

```ts
export const authMiddleware: MiddlewareFunction<Response> = async (
  { request, context },
  next,
) => {
  // Corre antes de la pantalla.

  const response = await next(); // Ejecuta la pantalla.

  // Corre después, y puede modificar la respuesta.

  return response;
};
```

Lo que hace el nuestro:

1. Lee la sesión con `getSessionFromRequest(request)`.
2. Si no hay `refreshToken`, lanza `redirect("/login")`. Un `throw redirect(...)` corta todo: la pantalla no se ejecuta.
3. Si la sesión no tiene un `role` válido, la destruye y redirige a `/login`.
4. Si el `accessToken` venció (lo mira localmente leyendo el `exp` del JWT), llama a `refreshSessionTokens`.
   - Si la API devuelve tokens nuevos, actualiza la sesión y marca que hubo refresh.
   - Si el refresh falla, borra la cookie y redirige a `/login`.
5. Guarda en `context` la sesión y el rol ya validado con `context.set(authContext, { session, role })`. Así las pantallas hijas no vuelven a validar el rol.
6. Ejecuta la pantalla con `await next()`.
7. Si hubo refresh, agrega el `Set-Cookie` nuevo a la respuesta para que el navegador guarde los tokens rotados.

Los helpers de tokens viven en `app/shared/auth/session-tokens.server.ts`:

- `isAccessTokenExpired`: decodifica el payload del JWT y compara `exp` con la hora actual. No llama a la API.
- `refreshSessionTokens`: hace `POST /api/auth/refresh/` y, si sale bien, guarda `access` y `refresh` nuevos en la sesión.

## 3. Dónde se aplica (`app/routes.ts`)

Las rutas se declaran en `app/routes.ts`:

```ts
export default [
  route("login", "accounts/pages/login.tsx"),
  index("home/pages/home.tsx"),
  layout("accounts/pages/protected-layout.tsx", [
    route("dashboard", "accounts/pages/dashboard-redirect.tsx"),
    route("dashboard/admin", "admin/pages/dashboard.tsx"),
    route("dashboard/resident", "resident/pages/dashboard.tsx"),
    route("dashboard/security", "security/pages/dashboard.tsx"),
  ]),
] satisfies RouteConfig;
```

El `layout(...)` es una ruta padre sin URL propia: no agrega ningún segmento al path. Su archivo, `app/accounts/pages/protected-layout.tsx`, exporta el middleware y dibuja un `<Outlet />`:

```tsx
export const middleware: Route.MiddlewareFunction[] = [authMiddleware];

export default function ProtectedLayout() {
  return <Outlet />;
}
```

React Router ejecuta el middleware del padre y después el de la ruta hija. Por eso:

- Todo lo que está dentro del array del `layout` queda protegido automáticamente.
- `login` y `home` están afuera, así que son públicas y el middleware no corre.

`/dashboard` es una ruta sin pantalla: su `loader` redirige al dashboard del rol de la sesión y sirve como punto de entrada (por ejemplo, para el botón de la Home).

Cada dashboard declara su propio guard con `requireRole`, que corre después de `authMiddleware` y antes de su `loader`:

```ts
import { requireRole } from "~/shared/auth/require-role.server";

export const middleware: Route.MiddlewareFunction[] = [requireRole("admin")];
```

Si la sesión es de otro rol, `requireRole` redirige al dashboard que le corresponde. No hace falta que vuelva a validar el rol: `authMiddleware` ya lo validó y lo guardó en `authContext`. El mapa rol → ruta está en `app/shared/auth/dashboard-path.ts`.

Para agregar una pantalla privada nueva, alcanza con meterla en el array:

```ts
layout("accounts/pages/protected-layout.tsx", [
  route("dashboard/admin", "admin/pages/dashboard.tsx"),
  route("dashboard/building", "admin/pages/building.tsx"),
]),
```

Si la pantalla es solo para un rol, sumale su `middleware` con `requireRole`. Si se declara afuera del layout, queda pública. El layout también sirve para poner un encabezado o menú compartido de las pantallas privadas.

## 4. Usar la sesión en una pantalla privada

El middleware ya validó la sesión y, si hacía falta, renovó el access. La pantalla puede leerla desde `context`:

```ts
import { authContext } from "~/shared/auth/auth-middleware.server";
import { apiClient } from "~/shared/api/client";
import type { Route } from "./+types/visitors";

export async function loader({ context }: Route.LoaderArgs) {
  const { session } = context.get(authContext);
  const accessToken = session.get("accessToken");

  const result = await apiClient.GET("/api/buildings/", {
    headers: { Authorization: `Bearer ${accessToken}` },
  });

  return { buildings: result.data ?? [] };
}
```

También funciona en un `action`. `context.get(authContext)` solo tiene valor dentro del layout protegido; fuera de él, el middleware no corrió y leerlo lanza un error.

## 5. El login (`app/accounts/pages/login.tsx`)

Es una ruta pública, sin layout. Maneja la sesión con su propio `loader` y `action`:

- `loader`: si la cookie ya tiene `refreshToken` y un rol válido, redirige al dashboard de ese rol para no mostrar el formulario a alguien que ya inició sesión. Si la cookie no tiene rol, la destruye y sigue en `/login`.
- `action`: valida email y contraseña, llama a `POST /api/auth/login/`, guarda `access`, `refresh` y `role` en la cookie con `commitSession` y redirige al dashboard del rol. Si la API responde un error, muestra el mensaje que viene en el cuerpo tipado (`detail` o el primer error por campo); solo usa un texto genérico cuando no hay cuerpo que leer.

## Recorrido de una request a `/dashboard/resident`

| Situación                         | Resultado                                                        |
| --------------------------------- | ---------------------------------------------------------------- |
| Sin cookie o sin `refreshToken`   | `302` a `/login`                                                 |
| Cookie sin `role` válido          | Borra la cookie y devuelve `302` a `/login`                      |
| Access vigente y rol `resident`   | `200` con la pantalla                                            |
| Access vigente y otro rol         | `302` al dashboard de ese rol                                    |
| Access vencido y refresh válido   | Llama a `/api/auth/refresh/`, devuelve `200` con cookie renovada |
| Access vencido y refresh inválido | Borra la cookie y devuelve `302` a `/login`                      |

## Cómo probarlo

1. Tener `frontend/.env` con `SESSION_SECRET` (`cp .env.example .env`).
2. Levantar el backend (`uv run python manage.py runserver` desde `backend/`) y el frontend (`npm run dev` desde `frontend/`).
3. En una ventana de incógnito, abrir `/dashboard/resident`: redirige a `/login`.
4. Iniciar sesión con un usuario activo: vuelve al dashboard de su rol. En DevTools, la cookie `__session` aparece con `HttpOnly`.
5. Entrar a `/dashboard/admin` con un usuario `resident`: redirige a `/dashboard/resident`.
6. Esperar a que venza el access (5 minutos) y recargar el dashboard: la pantalla sigue funcionando y la respuesta trae un `Set-Cookie` nuevo.
7. Si el refresh no es válido, la próxima visita redirige a `/login` y la cookie queda borrada.

Chequeos automáticos desde `frontend/`:

```bash
npm run typecheck
npm run lint
npm run build
```

## Pendientes y fuera de alcance

- Cerrar sesión: issue #90.
- Contenido real de cada dashboard: fuera de alcance de este cambio; hoy son placeholders.
