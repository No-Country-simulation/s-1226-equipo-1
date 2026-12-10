# Prueba: tipos generados desde la API

Prueba de concepto sobre `main` (estructura `backend/` + `frontend/`, sin workspace). El objetivo es mostrar que el frontend puede usar tipos generados automáticamente a partir de la API de Django, y que el compilador avisa cuando la API cambia.

## Qué se agregó

| Dónde | Qué |
| --- | --- |
| `backend/buildings/` | App de ejemplo: modelo `Building` con `name`, `address` y `floors`, más su serializer y un `ModelViewSet` en `/api/buildings/` |
| `backend/config/settings.py` | `rest_framework`, `drf_spectacular` y la app `buildings` en `INSTALLED_APPS`, más la configuración del esquema |
| `backend/config/urls.py` | `/api/`, `/api/schema/` (OpenAPI) y `/api/docs/` (Swagger) |
| `frontend/openapi.json` | El contrato, exportado por Django. Se commitea |
| `frontend/app/api/schema.d.ts` | Tipos TypeScript generados desde `openapi.json`. No se edita a mano |
| `frontend/app/api/client.ts` | Cliente tipado con `openapi-fetch`. Se escribe una sola vez |
| `frontend/app/routes/buildings.tsx` | Pantalla que lista y crea edificios usando el cliente |
| `Makefile` | `make api-types` regenera el contrato y los tipos en un paso |

## Cómo se usa en el día a día

1. Cambiás algo de la API en Django (un modelo, un serializer o una vista).
2. Corrés, desde la raíz:

   ```bash
   make api-types
   ```

3. Corrés el chequeo de tipos del front:

   ```bash
   cd frontend && npm run typecheck
   ```

4. Si algo del front dejó de coincidir con la API, `tsc` marca el archivo y la línea. Lo arreglás y commiteás todo junto: el cambio de Django, `openapi.json`, `schema.d.ts` y el arreglo del front.

En el código del front, las rutas, los parámetros y las respuestas se completan solos:

```ts
const { data, error } = await api.GET("/api/buildings/");
// data: { readonly id: number; name: string; address: string; floors: number }[]
```

## La prueba de que funciona

Se renombró en el serializer el campo `floors` a `floor_count`, sin tocar el front. Después de `make api-types`, `npm run typecheck` falló con:

```
app/routes/buildings.tsx(24,7): error TS2353: Object literal may only specify known properties, and 'floors' does not exist in type '{ name: string; address: string; floor_count: number; } & {}'.
app/routes/buildings.tsx(39,23): error TS2339: Property 'floors' does not exist on type '{ readonly id: number; name: string; address: string; floor_count: number; }'.
```

Encontró los dos lugares rotos: donde se envía el formulario (POST) y donde se muestra la lista (GET). Sin los tipos, la pantalla hubiera mostrado `undefined floors` y el formulario hubiera fallado recién al usarlo.

## Cómo correrlo

Backend:

```bash
cd backend
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

Frontend, en otra terminal:

```bash
cd frontend
npm install
npm run dev
```

Abrir http://localhost:5173/buildings. Swagger queda en http://localhost:8000/api/docs/.

## Cosas encontradas en main

- **La pantalla de inicio no levanta en un clon nuevo.** `app/welcome/welcome.tsx` importa `logo-light.svg` y `logo-dark.svg`, que nunca se subieron al repo, y `npm run dev` responde 500 en todas las rutas. En esta prueba, `home.tsx` dejó de usar `Welcome`.
- **El `.venv` está commiteado y es de macOS.** Trae binarios `.dylib` que no funcionan en Linux ni en Windows, y son unos 4.700 archivos en git. Para esta prueba, el entorno se instaló fuera del repo (`UV_PROJECT_ENVIRONMENT`) para no tocarlo. Conviene sacarlo del repo y agregarlo a `.gitignore`.
- **`db.sqlite3` y los `__pycache__` están commiteados.** Cada `migrate` o cada vez que corre el servidor, aparecen modificados en `git status` y generan conflictos entre compañeros.
- **`spectacular --file x.json` escribe YAML.** Hay que pasar `--format openapi-json`, como en el `Makefile`.

## Qué falta para usarlo en serio

- **CI:** un job que corra `make api-types` y después `git diff --exit-code`, para que falle el PR si alguien cambió la API sin regenerar los tipos.
- **Errores tipados:** documentar en Django un formato de error común, para que `error` también quede tipado en el front.
- **Si el front pasa a SPA** (`ssr: false`): las llamadas salen desde el navegador, así que hay que usar `clientLoader`/`clientAction` y habilitar CORS en Django con `django-cors-headers`. Esta prueba usa `loader`/`action`, que corren en el servidor de React Router.
