# Flujo de una API tipada: de Django al frontend

Bitácora de la implementación de un flujo completo: modelo en Django → endpoint REST → contrato OpenAPI → tipos generados en el frontend. El objetivo es que los tipos de datos se definan **una sola vez** en el backend y el frontend los genere, sin duplicarlos a mano.

Cada paso indica los comandos ejecutados y qué hacen. Las decisiones de diseño se registran aparte, en [docs/decisiones-adr](../../docs/decisiones-adr/README.md).

## Resumen de pasos

| N.º | Paso | Estado |
|-----|------|--------|
| 1 | [Preparar la rama](#1-preparar-la-rama) | Hecho |
| 2 | [Levantar PostgreSQL](#2-levantar-postgresql) | Hecho |
| 3 | [Decidir el borrado de zonas](#3-decidir-el-borrado-de-zonas) | Hecho |
| 4 | [Crear la app y los modelos](#4-crear-la-app-y-los-modelos) | Hecho |
| 5 | [Crear las tablas con migraciones](#5-crear-las-tablas-con-migraciones) | Hecho |
| 6 | [Probar los modelos en la consola](#6-probar-los-modelos-en-la-consola) | Hecho |
| 7 | [Serializers: el contrato de la API](#7-serializers-el-contrato-de-la-api) | Hecho |
| 8 | [Endpoints de edificios y zonas escritos a mano](#8-endpoints-de-edificios-y-zonas-escritos-a-mano) | Hecho |
| 9 | [Vistas genéricas](#9-vistas-genéricas) | Hecho |
| 10 | [Contrato OpenAPI y Swagger](#10-contrato-openapi-y-swagger) | Hecho |
| 11 | [Tests de los endpoints](#11-tests-de-los-endpoints) | Hecho |
| 12 | [Decidir cómo llegan los tipos al frontend](#12-decidir-cómo-llegan-los-tipos-al-frontend) | Hecho |
| 13 | [Exportar el contrato y generar los tipos](#13-exportar-el-contrato-y-generar-los-tipos) | Hecho |
| 14 | [Cliente HTTP tipado](#14-cliente-http-tipado) | Hecho |
| 15 | [Un solo comando para regenerar](#15-un-solo-comando-para-regenerar) | Hecho |
| 16 | [Librerías de formularios en main](#16-librerías-de-formularios-en-main) | Hecho |
| 17 | [Pantalla de edificios](#17-pantalla-de-edificios) | Hecho |
| 18 | [Esquemas de zod generados desde el contrato](#18-esquemas-de-zod-generados-desde-el-contrato) | Hecho |

## 1. Preparar la rama

La rama parte de `feat/backend-postgresql`, que ya tiene Django conectado a PostgreSQL.

```bash
git switch -c learn/openapi-types feat/backend-postgresql
```

| Comando | Qué hace |
|---------|----------|
| `git switch -c <rama> <base>` | Crea la rama nueva a partir de `<base>` y se cambia a ella |

## 2. Levantar PostgreSQL

Requiere `backend/.env` (ver [PostgreSQL en el backend](2-postgresql.md)).

```bash
cd backend
docker compose up -d
uv run python manage.py check --database default
```

| Comando | Qué hace |
|---------|----------|
| `docker compose up -d` | Levanta el contenedor de PostgreSQL en segundo plano |
| `manage.py check --database default` | Revisa la configuración de Django y prueba la conexión con la base. Si todo está bien, responde `System check identified no issues` |

## 3. Decidir el borrado de zonas

Antes de escribir el modelo hay que decidir qué pasa con los edificios cuando se borra su zona, porque Django obliga a elegirlo en la clave foránea (`on_delete`).

| Opción de Django | Qué pasa con los edificios al borrar la zona |
|------------------|----------------------------------------------|
| `CASCADE` | Se borran junto con la zona |
| `SET_NULL` | Siguen existiendo, sin zona (la columna queda en `NULL`) |
| `PROTECT` | Nada: Django impide borrar la zona y lanza `ProtectedError` |

**Decisión:** `PROTECT`. Una zona con edificios no se puede borrar. Ver [ADR 0001](../../docs/decisiones-adr/0001-zona-con-edificios-no-se-borra.md).

## 4. Crear la app y los modelos

```bash
cd backend
uv run python manage.py startapp structure
```

| Comando | Qué hace |
|---------|----------|
| `manage.py startapp structure` | Crea la carpeta `structure/` con la estructura de una app de Django: `models.py`, `views.py`, `admin.py`, `apps.py`, `tests.py` y `migrations/` |

La app se llama `structure` porque agrupa toda la jerarquía Zona → Edificio → Unidad en un solo módulo. Ver [ADR 0002](../../docs/decisiones-adr/0002-una-app-structure-para-la-jerarquia.md) y [Apps y cohesión](5-conceptos-de-django.md#apps-y-cohesión).

Modelos definidos en `structure/models.py`:

| Modelo | Campo | Tipo de Django | Regla que aplica la base |
|--------|-------|----------------|--------------------------|
| `Zone` | `name` | `CharField(max_length=100)` | Máximo 100 caracteres |
| `Building` | `name` | `CharField(max_length=120)` | Máximo 120 caracteres |
| `Building` | `address` | `CharField(max_length=200)` | Máximo 200 caracteres |
| `Building` | `floors` | `PositiveSmallIntegerField()` | Entero de 0 a 32767 (`CHECK >= 0`) |
| `Building` | `zone` | `ForeignKey(Zone, on_delete=PROTECT, related_name="buildings")` | Debe apuntar a una zona existente. Una zona con edificios no se puede borrar |

`related_name="buildings"` permite recorrer la relación al revés: `zone.buildings.all()` devuelve los edificios de una zona.

> **Pendiente:** por ahora el nombre de una zona no es único, así que pueden existir dos zonas con el mismo nombre. Se revisa más adelante.

Después hay que registrar la app en `config/settings.py` para que Django la tenga en cuenta:

```python
INSTALLED_APPS = [
    # ... Django's own apps ...
    "structure",
]
```

## 5. Crear las tablas con migraciones

Una migración es un archivo de Python que describe un cambio en la estructura de la base. Django lo genera comparando los modelos con las migraciones que ya existen. Se versiona en git junto con el código.

```bash
cd backend
uv run python manage.py makemigrations structure
uv run python manage.py sqlmigrate structure 0001
uv run python manage.py migrate
```

| Comando | Qué hace |
|---------|----------|
| `makemigrations structure` | Compara los modelos con las migraciones existentes y genera `structure/migrations/0001_initial.py`. No toca la base |
| `sqlmigrate structure 0001` | Muestra el SQL que ejecutaría esa migración. No toca la base: sirve para revisar qué se va a crear |
| `migrate` | Ejecuta en la base todas las migraciones pendientes: las de Django (usuarios, sesiones, admin) y las de `structure` |

Resultado de `sqlmigrate`: crea `structure_zone` y `structure_building`, con la columna `zone_id`, su índice, la clave foránea y el `CHECK ("floors" >= 0)`. Qué significa cada parte: ver [Qué traduce Django al crear las tablas](5-conceptos-de-django.md#qué-traduce-django-al-crear-las-tablas).

`migrate` aplicó también las migraciones propias de Django (`admin`, `auth`, `contenttypes`, `sessions`).

## 6. Probar los modelos en la consola

La consola de Django es un intérprete de Python con el proyecto cargado. Desde Django 5.2 importa los modelos automáticamente.

```bash
cd backend
uv run python manage.py shell
```

```python
zone = Zone.objects.create(name="Zone 1")
Building.objects.create(name="Building 1", address="Address 1", floors=10, zone=zone)
zone.buildings.all()
zone.delete()
```

| Código | Qué hace |
|--------|----------|
| `Model.objects.create(...)` | Crea el objeto y lo guarda en la base en un solo paso |
| `zone.buildings.all()` | Devuelve los edificios de la zona. El nombre `buildings` sale de `related_name` |
| `zone.delete()` | Con edificios asociados, lanza `ProtectedError` y no borra nada. Confirma el [ADR 0001](../../docs/decisiones-adr/0001-zona-con-edificios-no-se-borra.md) |

> El código de prueba se escribe en la consola, no en `manage.py`: ese archivo se ejecuta en cada comando de Django.

## 7. Serializers: el contrato de la API

Un serializer traduce entre objetos de Python y JSON, en las dos direcciones, y valida los datos que llegan. Un `ModelSerializer` toma los campos y las reglas del modelo, así que no hace falta repetirlos.

Requiere registrar Django REST Framework en `config/settings.py`:

```python
INSTALLED_APPS = [
    # ...
    "rest_framework",
    "structure",
]
```

Serializers definidos en `structure/serializers.py`:

| Serializer | Modelo | Campos expuestos |
|------------|--------|------------------|
| `ZoneSerializer` | `Zone` | `id`, `name` |
| `BuildingSerializer` | `Building` | `id`, `name`, `address`, `floors`, `zone` |

`id` es de solo lectura: sale en las respuestas y no se acepta al crear. `zone` viaja como el `id` de la zona.

Prueba en la consola:

```python
from structure.serializers import BuildingSerializer

BuildingSerializer()   # shows the fields and validators derived from the model
s = BuildingSerializer(data={"name": "Torre", "address": "Calle 1", "floors": -3, "zone": 999})
s.is_valid()           # False
s.errors               # floors below 0 and nonexistent zone
```

Las reglas de validación (`max_length`, `min_value=0`, que la zona exista) no se escribieron en el serializer: las toma del modelo. **La fuente de verdad de los tipos es el modelo.**

## 8. Endpoints de edificios y zonas escritos a mano

Primero se escribe con `APIView`, la vista más básica de Django REST Framework, para ver cada paso: consultar, serializar, validar, guardar y elegir el código de estado. Después se reemplaza por las vistas genéricas.

| Archivo | Qué contiene |
|---------|--------------|
| `structure/views.py` | `BuildingListView` y `ZoneListView`: `GET` lista, `POST` crea. `ZoneDetailView`: `GET`, `PUT` y `DELETE` de una zona |
| `structure/urls.py` | Las rutas `buildings/`, `zones/` y `zones/<int:pk>/` |
| `config/urls.py` | Monta las rutas de la app bajo `api/` ([ADR 0004](../../docs/decisiones-adr/0004-urls-por-recurso-no-por-app.md)) |

```bash
uv run python manage.py runserver
```

Levanta el servidor de desarrollo en `http://127.0.0.1:8000`. Se reinicia solo cuando cambia un archivo `.py`.

| Prueba | Resultado |
|--------|-----------|
| `GET /api/buildings/` | `200` con la lista en JSON |
| `POST` con `floors: -1` y `zone: 999` | `400` con un error por campo: las validaciones salen del modelo |
| `PUT /api/buildings/` | `405`: el método no está definido en la vista |
| `POST /api/zones/` con `name` vacío o de más de 100 caracteres | `400`: el serializer aplica `blank` y `max_length` del modelo |
| `GET /api/zones/999/` | `404`: lo resuelve `get_object_or_404` |
| `DELETE` de una zona con edificios | `409` con `{"detail": ...}`: la vista atrapa `ProtectedError` ([ADR 0001](../../docs/decisiones-adr/0001-zona-con-edificios-no-se-borra.md)) |
| `DELETE` de una zona vacía | `404`: hoy una zona sin edificios no entra en el alcance por usuario (ver [Usuarios paso a paso](8-usuarios-paso-a-paso.md)), así que la vista ni la encuentra y la zona queda en la base. Antes de ese alcance respondía `204` sin cuerpo |

Abrir la misma URL en el navegador muestra la *Browsable API* de DRF: una página HTML con la respuesta y un formulario para hacer `POST`. Viene activada por defecto.

```bash
uv run ruff format structure/views.py structure/urls.py
```

Aplica el formato estándar de Python (PEP 8): dos líneas en blanco entre clases, comillas dobles y salto de línea al final del archivo. `ruff format --check` muestra qué cambiaría sin tocar nada.

## 9. Vistas genéricas

Las vistas genéricas de DRF ya implementan los métodos de un CRUD. Solo hay que declarar `queryset` (qué datos) y `serializer_class` (con qué contrato).

| Clase | Reemplaza | Verbos |
|-------|-----------|--------|
| `generics.ListCreateAPIView` | La vista de lista escrita a mano | `GET` lista, `POST` crea |
| `generics.RetrieveUpdateDestroyAPIView` | La vista de detalle escrita a mano | `GET`, `PUT`, `PATCH`, `DELETE` |

Edificios ya usa vistas genéricas (`BuildingListView` y `BuildingDetailView`, ruta `buildings/<int:pk>/`). Como la vista declara su serializer, la *Browsable API* precarga el formulario con los datos actuales y ofrece la pestaña *HTML form*.

Zonas también usa vistas genéricas. `ZoneDetailView` reescribe `destroy`: llama a `super().destroy()` y convierte `ProtectedError` en `409`. Las pruebas dan los mismos resultados que con `APIView` (`409`, `404`, `400`), más `PATCH`, que viene incluido. El `404` incluye el borrado de una zona vacía: desde el alcance por usuario, esa zona queda fuera del queryset y nunca llega al `204` de `destroy()` (antes de ese alcance, borrarla respondía `204`).

La comparativa completa entre los dos niveles está en [Conceptos de Django](5-conceptos-de-django.md#de-apiview-a-vistas-genéricas).

## 10. Contrato OpenAPI y Swagger

`drf-spectacular`, que ya estaba en las dependencias, genera el contrato OpenAPI leyendo las vistas y los serializers. Swagger UI lo muestra como una página para probar los endpoints.

| Archivo | Cambio |
|---------|--------|
| `config/settings.py` | `"drf_spectacular"` en `INSTALLED_APPS`, `REST_FRAMEWORK` con `DEFAULT_SCHEMA_CLASS` y `SPECTACULAR_SETTINGS` con título, descripción y versión |
| `config/urls.py` | `api/schema/` devuelve el contrato y `api/schema/swagger-ui/` muestra Swagger |

```bash
uv run python manage.py spectacular --color --validate --file schema.yml
```

Genera el contrato como archivo y lo valida contra el estándar OpenAPI. Resultado: sin *warnings*, porque todas las vistas son genéricas y declaran `serializer_class`.

Cómo usar Swagger y la Browsable API: [Probar la API](6-probar-la-api.md).

Dónde se guarda `schema.yml` y si se versiona en git se decide en el PR siguiente, el del flujo tipado hacia el frontend.

## 11. Tests de los endpoints

Los tests usan `APITestCase` de DRF, que hace peticiones HTTP reales a las vistas sin levantar el servidor. Están en `structure/tests.py`.

```bash
uv run python manage.py test structure
```

Crea una base de prueba aparte (`test_<nombre de la base>`), corre los tests y la borra al terminar. Los datos de desarrollo no se tocan. Cómo funciona todo esto por detrás, para quien empieza con Django: [Cómo funcionan los tests](7-como-funcionan-los-tests.md).

| Grupo | Qué comprueban |
|-------|----------------|
| Zonas | Listar, crear, `400` por nombre vacío o de más de 100 caracteres, ver, `404`, `PUT`, `PATCH`, `404` al borrar una zona vacía (queda fuera del alcance y no se borra), `409` al borrar una zona con edificios y `404` al borrar una zona inexistente |
| Edificios | Listar, crear, `400` por pisos negativos o zona inexistente, `404`, `PATCH` y `204` al borrar |

Cada test verifica el código de estado y también el efecto en la base: que el registro exista, haya cambiado o ya no esté.

**Comprobación de los tests:** se quitó a propósito el `destroy` reescrito de `ZoneDetailView` y se volvieron a correr. El test del `409` falló, así que una regresión de la regla del [ADR 0001](../../docs/decisiones-adr/0001-zona-con-edificios-no-se-borra.md) no pasaría desapercibida.

## 12. Decidir cómo llegan los tipos al frontend

Antes de escribir código del flujo tipado se fijaron sus reglas en el [ADR 0005](../../docs/decisiones-adr/0005-contrato-openapi-fuente-unica-de-tipos.md). Sigue la prueba de concepto del PR #5 y el issue #24.

| Decisión | Elegido |
|----------|---------|
| De dónde lee el frontend el contrato | De un archivo versionado en git, no del servidor en vivo |
| Dónde vive el contrato | `frontend/openapi.yaml` |
| Formato | YAML: genera los mismos tipos que JSON, con un 40 % menos de líneas en el diff |
| Tipos generados | `frontend/app/api/schema.d.ts`, versionado y nunca editado a mano |
| Cliente HTTP | `openapi-fetch`, con un único cliente en `frontend/app/api/client.ts` |
| Regeneración | Un solo comando para el contrato y los tipos. La exportación falla si hay *warnings* |

```bash
uv run python manage.py spectacular --file ../frontend/openapi.yaml --validate --fail-on-warn
```

Exporta el contrato en YAML, el formato por defecto de `drf-spectacular`. `--fail-on-warn` corta con error si alguna vista no se puede describir. Probado sobre los endpoints actuales: pasa sin *warnings*.

**Por qué YAML y no JSON:** se exportó el mismo contrato en los dos formatos. JSON ocupa 633 líneas y YAML 377. `openapi-typescript` lee los dos, así que los tipos salen iguales. El archivo solo lo lee una persona al revisar un PR, y ahí YAML es más corto y más claro.

## 13. Exportar el contrato y generar los tipos

Primero se exporta el contrato desde `backend/`:

```bash
uv run python manage.py spectacular --file ../frontend/openapi.yaml --validate --fail-on-warn
```

Después se instalan las dos librerías desde `frontend/`:

```bash
npm install openapi-fetch
npm install -D openapi-typescript
```

| Paquete | Tipo de dependencia | Para qué |
|---------|---------------------|----------|
| `openapi-fetch` 0.17 | De producción (`dependencies`) | Hace las llamadas HTTP desde la app, así que viaja en el bundle |
| `openapi-typescript` 7.13 | De desarrollo (`devDependencies`) | Genera los tipos una vez, en la máquina del desarrollador. No llega al navegador |

Por último se generan los tipos, también desde `frontend/`:

```bash
npx openapi-typescript openapi.yaml -o app/api/schema.d.ts
```

`schema.d.ts` es un archivo de solo tipos: no tiene código que se ejecute. Exporta tres interfaces:

| Interfaz | Contenido |
|----------|-----------|
| `paths` | Cada URL con sus métodos, por ejemplo `"/api/buildings/"` con `get` y `post` |
| `components` | Los esquemas de datos, `components["schemas"]["Building"]`, que salen del serializer |
| `operations` | El detalle de cada operación: parámetros, cuerpo y respuestas por código de estado |

Así quedó `Building`, generado a partir de `BuildingSerializer`:

```ts
Building: {
    readonly id: number;   // read-only: Django lo asigna, el frontend no lo envía
    name: string;
    address: string;
    floors: number;
    zone: number;          // el id de la zona (PrimaryKeyRelatedField)
};
```

`PatchedBuilding` es la misma forma con todos los campos opcionales: es el cuerpo de un `PATCH`, que manda solo lo que cambia.

**Verificación:** `npm run typecheck` y `npm run lint` pasan sin errores.

### Tipos de entrada y de salida separados

Con la configuración por defecto, `drf-spectacular` usa `Building` para todo. El cuerpo de un `POST /api/buildings/` quedaba tipado con `readonly id: number` **obligatorio**: para crear un edificio había que inventarle un `id`.

Se agregó una opción en `backend/config/settings.py`:

```python
SPECTACULAR_SETTINGS = {
    # ...
    "COMPONENT_SPLIT_REQUEST": True,
}
```

Después de correr `npm run gen:api` aparecen esquemas separados:

| Esquema | Se usa en | `id` |
|---------|-----------|------|
| `Building` | Respuestas (`GET`, y lo que devuelve un `POST`) | Sí, de solo lectura |
| `BuildingRequest` | Cuerpo de `POST` y `PUT` | No |
| `PatchedBuildingRequest` | Cuerpo de `PATCH`, con todo opcional | No |

Zona tiene los mismos tres. La decisión quedó como punto 5 del [ADR 0005](../../docs/decisiones-adr/0005-contrato-openapi-fuente-unica-de-tipos.md).


## 14. Cliente HTTP tipado

Un único cliente para toda la app, en `frontend/app/api/client.ts`:

```ts
import createClient from "openapi-fetch";
import type { paths } from "./schema";

export const apiClient = createClient<paths>({
  baseUrl: "http://localhost:8000",
});
```

- **Uno solo, no uno por app de Django:** un cliente representa un servidor. Todas las apps se sirven desde el mismo Django y `drf-spectacular` genera un único contrato para todo el proyecto. Las funciones por recurso, si hacen falta, van una capa más arriba y usan este cliente.
- **`import type`:** `schema.d.ts` solo tiene tipos. Con `verbatimModuleSyntax` activo, importarlo sin `type` es un error.
- **`<paths>`:** conecta el cliente con los tipos generados. Una URL que no está en el contrato no compila.
- **`baseUrl` sin `/api`:** las rutas del contrato ya lo incluyen, por ejemplo `"/api/buildings/"`.

**Verificación:** `npm run typecheck` y `npm run lint` pasan.

## 15. Un solo comando para regenerar

Exportar el contrato y generar los tipos eran dos comandos en dos carpetas distintas, fáciles de olvidar. Ahora son uno, desde `frontend/`:

```bash
npm run gen:api
```

Se definió en `frontend/package.json` como tres scripts:

```json
"gen:api": "npm run gen:api:schema && npm run gen:api:types",
"gen:api:schema": "uv run --directory ../backend python manage.py spectacular --file ../frontend/openapi.yaml --validate --fail-on-warn",
"gen:api:types": "openapi-typescript openapi.yaml -o app/api/schema.d.ts"
```

| Script | Qué hace |
|--------|----------|
| `gen:api:schema` | `uv run --directory ../backend` entra a `backend/` antes de correr Django. Por eso la ruta del archivo es `../frontend/openapi.yaml`: es relativa a `backend/` |
| `gen:api:types` | Lee el YAML y escribe los tipos. Corre en `frontend/` |
| `gen:api` | Corre los dos en orden. `&&` frena el segundo si el primero falla, así nunca se generan tipos de un contrato inválido |

**Cuándo correrlo:** después de cambiar un serializer, una URL o una validación, es decir, todo lo que la API muestra hacia afuera. Después hay que commitear `openapi.yaml` y `schema.d.ts` junto con el cambio de Django.

**Por qué un script de npm y no un `Makefile`:** `make` no viene instalado en Windows. npm sí está en la máquina de cualquiera que trabaje en el frontend, y `&&` funciona igual en bash y en la terminal de Windows.

**Requisito:** se necesita `uv` instalado, porque el primer paso corre Django.

**Verificación:** con el contrato sin cambios, `npm run gen:api` termina sin errores y `git status` no muestra diferencias en los archivos generados.

## 16. Librerías de formularios en main

El frontend no tenía librerías para formularios. Se instalaron directamente en `main`, no en esta rama, porque las va a usar todo el equipo y no solo este flujo:

```bash
npm install zod react-hook-form @hookform/resolvers
```

| Paquete | Para qué |
|---------|----------|
| `react-hook-form` 7.93 | Maneja el estado del formulario: valores, errores y envío, sin un `useState` por campo |
| `zod` 4.6 | Describe las reglas de validación como un esquema |
| `@hookform/resolvers` 7.0 | Conecta los dos: `react-hook-form` valida usando el esquema de `zod`. Acepta `zod` 3 y 4 |

Después se trajo `main` a esta rama con un merge. `package-lock.json` tuvo conflicto porque las dos ramas agregaron dependencias. Se resolvió tomando el de esta rama y corriendo `npm install`, que lo regenera con las dependencias de las dos.

**Verificación:** `npm run typecheck`, `npm run lint` y `npm run build` pasan.

## 17. Pantalla de edificios

### 17.1 Listar edificios

Se registró la ruta en `frontend/app/routes.ts`:

```ts
route("buildings", "routes/buildings.tsx"),
```

Y se creó `frontend/app/routes/buildings.tsx`. El `loader` trae los datos y el componente los muestra:

```tsx
export async function loader() {
  const { data: buildings } = await apiClient.GET("/api/buildings/");
  if (!buildings) {
    throw data("Could not load buildings", { status: 502 });
  }
  return { buildings };
}
```

| Pieza | Por qué |
|-------|---------|
| `loader` | Corre en el servidor antes de renderizar, porque `react-router.config.ts` tiene `ssr: true`. Quien llama a Django es Node, no el navegador, así que no hace falta configurar CORS |
| `if (!buildings)` | `openapi-fetch` solo llena `data` con respuestas 2xx. El chequeo corta con un `502` si Django falla, y le confirma a TypeScript que de ahí en adelante `buildings` es `Building[]` y no `undefined` |
| `throw data(...)` | Lanza una respuesta de error que atrapa el `ErrorBoundary` de `root.tsx` |
| `Route.ComponentProps` | Tipo que React Router genera para esta ruta. `loaderData` queda tipado con lo que devuelve el `loader` |

Ningún tipo de la pantalla está escrito a mano. `building.name` o `building.floors` salen del serializer de Django, y un campo que no existe, como `building.nombre`, no compila.

**Verificación:** `http://localhost:5173/buildings` muestra los edificios de la base. `npm run typecheck` y `npm run lint` pasan.

### 17.2 Formulario de alta

Se sumó a `frontend/app/routes/buildings.tsx` un formulario para crear edificios con `react-hook-form` y `zod`.

**El esquema de validación, atado al contrato:**

```tsx
type BuildingRequest = components["schemas"]["BuildingRequest"];

const buildingSchema = z.object({
  name: z.string().trim().min(1, "Name is required").max(120, "Max 120 characters"),
  address: z.string().trim().min(1, "Address is required").max(200, "Max 200 characters"),
  floors: z.number({ error: "Enter the number of floors" }).int("Whole numbers only").min(0, "Cannot be negative"),
  zone: z.number({ error: "Pick a zone" }).int().positive("Pick a zone"),
}) satisfies z.ZodType<BuildingRequest>;
```

El esquema de `zod` se escribe a mano, pero `satisfies z.ZodType<BuildingRequest>` lo ata al tipo generado. Si en Django se renombra o se agrega un campo obligatorio, el esquema deja de compilar. Los tipos siguen definidos una sola vez: `zod` solo suma las reglas de la interfaz, como los mensajes de error. Los límites (`120`, `200`) copian los `max_length` del modelo.

**El recorrido de un alta:**

1. `react-hook-form` valida en el navegador con el esquema, a través de `zodResolver`. Si falla, muestra el mensaje debajo de cada campo y no envía nada.
2. `useSubmit` manda los valores como JSON (`encType: "application/json"`) a la `action` de la ruta.
3. La `action` corre en el servidor. Vuelve a validar con el mismo esquema (`safeParse`) y llama a `apiClient.POST("/api/buildings/", { body })`.
4. Después de la `action`, React Router vuelve a correr el `loader`, así que la lista se actualiza sola.
5. Un `useEffect` vacía el formulario solo si el alta salió bien. Si falla, se conserva lo escrito.

| Pieza | Por qué |
|-------|---------|
| Validar dos veces | La validación del navegador es para la experiencia de uso. La del servidor es la que protege, porque un request puede llegar sin pasar por el formulario |
| `valueAsNumber: true` | Un `<input>` siempre devuelve texto. Esta opción lo convierte a número antes de validar. Un `<select>` sin elegir queda en `NaN` y muestra "Pick a zone" |
| `loader` con `Promise.all` | Trae edificios y zonas en paralelo. Las zonas llenan el `<select>` |
| `noValidate` | Apaga la validación nativa del navegador, para que los mensajes salgan solo de `zod` |

**Verificación:** enviado vacío, el formulario muestra los cuatro errores. Un alta real aparece en la lista y el formulario se vacía. `npm run typecheck`, `npm run lint` y `npm run build` pasan.

## 18. Esquemas de zod generados desde el contrato

El esquema de `zod` del formulario repetía a mano reglas que el contrato ya trae. Este es `BuildingRequest` en `openapi.yaml`:

```yaml
name:    { type: string, minLength: 1, maxLength: 120 }
address: { type: string, minLength: 1, maxLength: 200 }
floors:  { type: integer, minimum: 0, maximum: 32767 }
zone:    { type: integer }
```

`satisfies z.ZodType<BuildingRequest>` avisaba si cambiaba el nombre o el tipo de un campo, pero no una regla. Si `max_length` pasa de 120 a 150, el formulario seguía cortando en 120. La decisión de generarlos quedó en el [ADR 0006](../../docs/decisiones-adr/0006-esquemas-zod-generados-desde-el-contrato.md).

### 18.1 Generar los esquemas

Se instaló el generador con la versión exacta, porque todavía no llegó a la 1.0:

```bash
npm install -D --save-exact @hey-api/openapi-ts@0.99.0
```

Se agregó un tercer paso a `npm run gen:api`:

```json
"gen:api": "npm run gen:api:schema && npm run gen:api:types && npm run gen:api:zod",
"gen:api:zod": "openapi-ts -i openapi.yaml -o app/api/zod -p zod"
```

| Opción | Qué hace |
|--------|----------|
| `-i openapi.yaml` | Lee el mismo contrato que usa `openapi-typescript` |
| `-o app/api/zod` | Escribe en una carpeta propia. Hey API **vacía la carpeta de salida** antes de generar: apuntado a `app/api/` borraría `client.ts` y `schema.d.ts` |
| `-p zod` | Usa solo el plugin `zod`. No genera cliente ni tipos, porque eso ya lo cubren `openapi-fetch` y `openapi-typescript` |

Resultado, en `app/api/zod/zod.gen.ts`:

```ts
export const zBuildingRequest = z.object({
    name: z.string().min(1).max(120),
    address: z.string().min(1).max(200),
    floors: z.int().gte(0).lte(32767),
    zone: z.int()
});
```

Los nombres siguen a los tipos: `BuildingRequest` en `schema.d.ts` es `zBuildingRequest` acá.

**Vulnerabilidades.** Después de instalar, `npm audit` reportó 5 (2 altas y 3 críticas). Venían de dos dependencias que Hey API fija en versiones viejas: `js-yaml` 4.2.0 y `cross-spawn` 7.0.6. Las versiones corregidas (4.3.3 y 7.1.2) son de la misma versión mayor, así que no rompen nada. Se forzaron solo para Hey API con `overrides` en `package.json`:

```json
"overrides": {
  "@hey-api/json-schema-ref-parser": { "js-yaml": "^4.3.3" },
  "@hey-api/shared": { "cross-spawn": "^7.1.2" }
}
```

Para que npm aplique un `overrides` nuevo hubo que desinstalar y volver a instalar Hey API: con el lockfile ya escrito, `npm install` no cambia versiones que ya están instaladas. Después de eso, `npm audit` reporta 0 vulnerabilidades.

**Verificación:** `npm run gen:api` genera `zod.gen.ts`. `npm run typecheck` y `npm run lint` pasan.

### 18.2 Usar el esquema generado en el formulario

**Mensajes de error para toda la app.** Los esquemas generados no traen mensajes propios, así que zod muestra los suyos en inglés técnico (`Invalid input: expected number, received NaN`). En vez de editar `zod.gen.ts`, que se pisa al regenerar, se configuran los mensajes una sola vez con `z.config` en `app/lib/zod-config.ts`:

```ts
z.config({
  customError: (issue) => {
    if (issue.code === "invalid_type") {
      return issue.expected === "int" ? "Whole numbers only" : "Required";
    }
    // too_small and too_big build the message from issue.minimum / issue.maximum
  },
});
```

zod llama a `customError` con cada error. El `code` dice qué regla falló y el resto de los datos permite armar el texto:

| Caso | `code` | Mensaje |
|------|--------|---------|
| Campo vacío o select sin elegir (llega `NaN` o `undefined`) | `invalid_type` | `Required` |
| Número con decimales | `invalid_type` con `expected: "int"` | `Whole numbers only` |
| Texto vacío (`minLength: 1`) | `too_small`, `origin: "string"` | `Required` |
| Número menor al mínimo | `too_small`, `origin: "number"` | `Must be at least 0` |
| Texto más largo que `maxLength` | `too_big`, `origin: "string"` | `Max 200 characters` |
| Número mayor al máximo | `too_big`, `origin: "number"` | `Must be at most 32767` |

Si la función no devuelve nada, zod usa su mensaje por defecto.

**Dónde se carga.** `z.config` cambia una configuración global, así que tiene que ejecutarse antes de que se valide cualquier esquema. Se importa en `app/root.tsx`, que es el primer módulo de la app tanto en el servidor como en el navegador:

```ts
import "./lib/zod-config";
```

Es un import sin nombres: no trae nada, solo ejecuta el archivo. Así la `action` (servidor) y `zodResolver` (navegador) muestran los mismos mensajes.

**El formulario.** En `app/routes/buildings.tsx` se borró el esquema escrito a mano, con su `satisfies`, y se usa el generado:

```ts
import { zBuildingRequest } from "~/api/zod/zod.gen";

const parsed = zBuildingRequest.safeParse(await request.json()); // action
resolver: zodResolver(zBuildingRequest),                          // useForm
```

Ya no hace falta `satisfies`: el esquema sale del mismo contrato que los tipos, así que no se pueden desincronizar.

**Lo que se pierde:**

- La zona muestra `Required` en vez de un mensaje propio como `Pick a zone`.
- El contrato no pide recortar espacios. Un nombre con solo espacios pasa la validación del navegador y Django lo rechaza con un 400.

**Verificación:** `npm run typecheck`, `npm run lint` y `npm run build` pasan. En el navegador se vieron `Required`, `Max 200 characters` y `Whole numbers only`, y un alta real se guardó.
