# 0005. El contrato OpenAPI es la fuente única de los tipos del frontend

| | |
|---|---|
| **Estado** | Aceptada |
| **Fecha** | 2026-12-13 |
| **Afecta** | Backend: generación del contrato. Frontend: tipos y cliente HTTP. Flujo de trabajo de todo el equipo |
| **Autor** | alelex10 |

## Contexto

Sin un contrato compartido, los tipos de datos se escriben dos veces: en el backend (modelo y serializer) y en el frontend (TypeScript). Cuando uno cambia, el otro queda desactualizado y nada avisa: el error aparece recién en el navegador, como un `undefined` en pantalla o un formulario que falla.

El backend ya genera un contrato OpenAPI con `drf-spectacular` y lo sirve en `/api/schema/`. Falta decidir cómo llega ese contrato al frontend. La prueba de concepto del PR #5 y el issue #24 ya marcan un camino. Este ADR lo formaliza.

## Opciones consideradas

### De dónde lee el frontend el contrato

| Opción | A favor | En contra |
|--------|---------|-----------|
| En vivo, desde `/api/schema/` | Nunca queda desactualizado | Para generar los tipos hay que levantar el backend y la base. Los cambios del contrato no se ven en ningún diff |
| **Archivo versionado en git** | Los tipos se generan sin levantar nada. Cada PR muestra en el diff qué cambió del contrato | Hay que regenerarlo después de cada cambio de la API |

### Dónde vive el archivo

| Opción | A favor | En contra |
|--------|---------|-----------|
| `backend/openapi.yaml` | Queda junto al código que lo genera | El generador de tipos lo lee desde otra carpeta (`../backend/`) |
| **`frontend/openapi.yaml`** | Queda junto a lo único que lo usa: el generador de tipos. Es la carpeta que usó la prueba de concepto (PR #5) | Un cambio de backend también modifica un archivo de `frontend/` |

### Formato del archivo

`openapi-typescript` acepta los dos formatos, así que la elección no cambia los tipos generados. Lo que cambia es cuánto cuesta leer el archivo en el diff de un PR, que es donde una persona lo mira. Medido con los endpoints actuales:

| Opción | Tamaño | A favor | En contra |
|--------|--------|---------|-----------|
| JSON | 633 líneas, 20,6 KB | Lo lee cualquier herramienta sin un parser de YAML. Se puede importar desde JavaScript | Llaves, comillas y comas: el diff es más largo y cuesta más leerlo. `drf-spectacular` necesita `--format openapi-json`: sin esa opción escribe YAML aunque el archivo termine en `.json` |
| **YAML** | 377 líneas, 8,5 KB | Un 40 % menos de líneas y un diff más fácil de leer. Es el formato por defecto de `drf-spectacular`, así que el comando no lleva opciones de formato | Si algún día una herramienta solo acepta JSON, hay que convertirlo |

### Los tipos generados

| Opción | A favor | En contra |
|--------|---------|-----------|
| Generarlos al instalar o al compilar | No hay archivos generados en git | El build depende de un paso más, y el diff de un PR no muestra cómo cambiaron los tipos |
| **Versionarlos en git** | El frontend compila y pasa el typecheck con solo clonar. El diff muestra el impacto del cambio en TypeScript | Son archivos generados dentro del repo |

### El cliente HTTP

| Opción | A favor | En contra |
|--------|---------|-----------|
| `fetch` o `axios` con tipos escritos a mano | Nada nuevo que aprender | Vuelve a duplicar los tipos: es justo lo que se quiere evitar |
| Generador de código completo (por ejemplo, Orval) | Genera funciones o hooks por endpoint | Mucho código generado para revisar y otra herramienta que configurar |
| **`openapi-fetch`** | Un `fetch` liviano que usa los tipos de `openapi-typescript`: valida la URL, los parámetros, el cuerpo y la respuesta, sin generar código | Hay que escribir las llamadas a mano, aunque con autocompletado |

## Decisión

1. **El backend exporta el contrato a `frontend/openapi.yaml`**, en formato YAML, y el archivo se versiona en git. El issue #24 pedía JSON, pero no había un motivo detrás: YAML genera los mismos tipos con un diff más fácil de revisar.
2. **El frontend genera sus tipos en `frontend/app/api/schema.d.ts`** con `openapi-typescript`. El archivo se versiona y nunca se edita a mano.
3. **Las llamadas a la API usan `openapi-fetch`** con esos tipos, a través de un único cliente en `frontend/app/api/client.ts`.
4. **Un solo comando regenera el contrato y los tipos**. La exportación usa `--validate --fail-on-warn`, así un endpoint que `drf-spectacular` no puede describir frena el proceso en lugar de generar un contrato incompleto.
5. **El contrato separa los esquemas de entrada y de salida** (`COMPONENT_SPLIT_REQUEST: True` en `SPECTACULAR_SETTINGS`). Sin esa opción, `drf-spectacular` usa el mismo esquema para leer y para escribir: el tipo del cuerpo de un `POST` exige `id`, que es de solo lectura. Con la opción aparece `BuildingRequest`, sin `id`, para los `POST` y `PUT`, y `Building` queda para las respuestas. La alternativa era la opción `--read-write-markers` de `openapi-typescript`, pero envuelve los campos en tipos auxiliares (`$Read<number>`) que complican usar los tipos en el código propio, por ejemplo en un esquema de validación.

## Consecuencias

**Positivas**

- Los tipos de datos se definen una sola vez: en el modelo y el serializer de Django.
- Un cambio en un serializer rompe el typecheck del frontend hasta que se adapta el código. El error aparece al compilar, no en producción.
- Un reviewer ve en el mismo PR el cambio de Django, el cambio del contrato y su impacto en TypeScript.

**Negativas**

- Después de cada cambio de la API hay que correr el comando de regeneración y commitear los archivos generados junto con el cambio.
- Si alguien se olvida, el contrato queda desactualizado sin que nada avise. Se resuelve más adelante con un chequeo en CI que regenera el contrato y falla si hay diferencias.
- Con `--fail-on-warn`, toda vista nueva tiene que poder describirse: con vistas genéricas, o documentada con `@extend_schema`.

## Implementación

- Exportación del contrato: `uv run python manage.py spectacular --file ../frontend/openapi.yaml --validate --fail-on-warn`, desde `backend/`.
- Generación de tipos: `openapi-typescript openapi.yaml -o app/api/schema.d.ts`, desde `frontend/`.
- Los dos pasos se unen en `npm run gen:api`, desde `frontend/`. Es un script de npm y no un `Makefile` porque `make` no viene instalado en Windows.
