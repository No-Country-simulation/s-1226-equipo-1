# Sesión y rutas protegidas

Este documento explica cómo el frontend guarda la sesión en una cookie `httpOnly`, cómo el middleware protege las pantallas privadas y cómo usar la sesión desde una pantalla nueva.

## Idea general

- El login devuelve un `access` y un `refresh`.
- El navegador nunca ve esos tokens desde JavaScript: el servidor de React Router los guarda en una cookie `__session` con `HttpOnly`.
- Las pantallas privadas cuelgan de un layout que tiene `authMiddleware`.
- Antes de cargar una pantalla privada, el middleware lee la cookie:
  - Si no hay sesión, redirige a `/login`.
  - Si el `access` venció, lo renueva contra `/api/auth/refresh/`.
  - Si el refresh no sirve, borra la cookie y redirige a `/login`.

## 1. Configurar la cookie (`app/sessions.server.ts`)

`createCookieSessionStorage` configura la cookie y devuelve tres funciones:

| Función          | Qué hace                                                                  |
| ---------------- | ------------------------------------------------------------------------- |
| `getSession`     | Lee la cookie de la request y devuelve un objeto con `.get()` y `.has()`. |
| `commitSession`  | Convierte la sesión en un header `Set-Cookie` para mandar al navegador.   |
| `destroySession` | Devuelve un `Set-Cookie` que borra la cookie.                             |

Importante: `getSession` solo lee. Lo que hagas con `session.set(...)` queda en memoria hasta que mandes `commitSession` en la respuesta.

La cookie queda configurada así:

- `name: "__session"`: nombre de la cookie.
- `httpOnly: true`: el JavaScript del navegador no puede leerla.
- `sameSite: "lax"`: se manda en navegaciones normales y no en requests cruzadas.
- `secure`: solo en producción, porque en desarrollo el frontend corre por `http`.
- `maxAge`: un día, igual que dura el refresh.
- `secrets: [SESSION_SECRET]`: firma la cookie para que no se pueda modificar sin que se note.

`SESSION_SECRET` se carga desde `frontend/.env`. Para desarrollo, copiar `.env.example` a `.env`. En producción hay que pasar la variable por entorno; si falta, el servidor no arranca.

## 2. El middleware (`authMiddleware`)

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

1. Lee la sesión con `getSession(request.headers.get("Cookie"))`.
2. Si no hay `refreshToken`, lanza `redirect("/login")`. Un `throw redirect(...)` corta todo: la pantalla no se ejecuta.
3. Si el `accessToken` venció (lo mira localmente leyendo el `exp` del JWT), llama a `refreshTokens`.
   - Si la API devuelve tokens nuevos, actualiza la sesión y marca que hubo refresh.
   - Si el refresh falla, borra la cookie y redirige a `/login`.
4. Guarda la sesión en `context` con `context.set(authContext, session)` para que la pantalla la pueda usar.
5. Ejecuta la pantalla con `await next()`.
6. Si hubo refresh, agrega el `Set-Cookie` nuevo a la respuesta para que el navegador guarde los tokens rotados.

Los helpers del archivo son:

- `isAccessTokenExpired`: decodifica el payload del JWT y compara `exp` con la hora actual. No llama a la API.
- `refreshTokens`: hace `POST /api/auth/refresh/` y, si sale bien, guarda `access` y `refresh` nuevos en la sesión.

## 3. Dónde se aplica (`app/routes.ts`)

Las rutas se declaran en `app/routes.ts`:

```ts
export default [
  route("login", "accounts/pages/login.tsx"),
  index("home/pages/home.tsx"),
  layout("accounts/pages/protected-layout.tsx", [
    route("residents/dashboard", "residents/pages/dashboard.tsx"),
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

React Router ejecuta el middleware del padre y después la ruta hija. Por eso:

- Todo lo que está dentro del array del `layout` queda protegido automáticamente. Hoy es `residents/dashboard`.
- `login` y `home` están afuera, así que son públicas y el middleware no corre.

Para agregar una pantalla privada nueva, alcanza con meterla en el array:

```ts
layout("accounts/pages/protected-layout.tsx", [
  route("residents/dashboard", "residents/pages/dashboard.tsx"),
  route("residents/visitors", "residents/pages/visitors.tsx"),
]),
```

Si se declara afuera del layout, queda pública. El layout también sirve para poner más adelante un encabezado o menú compartido de las pantallas privadas.

## 4. Usar la sesión en una pantalla privada

El middleware ya validó la sesión y, si hacía falta, renovó el access. La pantalla puede leerla desde `context`:

```ts
import { authContext } from "~/sessions.server";
import { apiClient } from "~/shared/api/client";
import type { Route } from "./+types/visitors";

export async function loader({ context }: Route.LoaderArgs) {
  const session = context.get(authContext);
  const accessToken = session?.get("accessToken");

  const result = await apiClient.GET("/api/buildings/", {
    headers: { Authorization: `Bearer ${accessToken}` },
  });

  return { buildings: result.data ?? [] };
}
```

También funciona en un `action`. Fuera del layout protegido, `context.get(authContext)` devuelve `undefined` porque el middleware no corrió.

## 5. El login (`app/accounts/pages/login.tsx`)

Es una ruta pública, sin layout. Maneja la sesión con su propio `loader` y `action`:

- `loader`: si la cookie ya tiene `refreshToken`, redirige al dashboard para no mostrar el formulario a alguien que ya inició sesión.
- `action`: valida email y contraseña, llama a `POST /api/auth/login/`, guarda `access` y `refresh` en la cookie con `commitSession` y redirige a `/residents/dashboard`.

## Recorrido de una request a `/residents/dashboard`

| Situación                         | Resultado                                                        |
| --------------------------------- | ---------------------------------------------------------------- |
| Sin cookie o sin `refreshToken`   | `302` a `/login`                                                 |
| Access vigente                    | `200` con la pantalla                                            |
| Access vencido y refresh válido   | Llama a `/api/auth/refresh/`, devuelve `200` con cookie renovada |
| Access vencido y refresh inválido | Borra la cookie y devuelve `302` a `/login`                      |

## Cómo probarlo

1. Tener `frontend/.env` con `SESSION_SECRET` (`cp .env.example .env`).
2. Levantar el backend (`uv run python manage.py runserver` desde `backend/`) y el frontend (`npm run dev` desde `frontend/`).
3. En una ventana de incógnito, abrir `/residents/dashboard`: redirige a `/login`.
4. Iniciar sesión con un usuario activo: vuelve al dashboard. En DevTools, la cookie `__session` aparece con `HttpOnly`.
5. Esperar a que venza el access (5 minutos) y recargar el dashboard: la pantalla sigue funcionando y la respuesta trae un `Set-Cookie` nuevo.
6. Si el refresh no es válido, la próxima visita redirige a `/login` y la cookie queda borrada.

Chequeos automáticos desde `frontend/`:

```bash
npm run typecheck
npm run lint
npm run build
```

## Pendientes y fuera de alcance

- Cerrar sesión: issue #90.
- Contenido de Home y botón según la sesión: issue #91.
- Redirigir según el rol: fuera de alcance por ahora.
