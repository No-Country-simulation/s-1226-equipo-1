# 0006. Los esquemas de validación del frontend se generan desde el contrato

| | |
|---|---|
| **Estado** | Aceptada |
| **Fecha** | 2026-12-14 |
| **Afecta** | Frontend: validación de formularios. Flujo de regeneración del contrato |
| **Autor** | alelex10 |

## Contexto

El ADR 0005 hace que los tipos del frontend salgan del contrato OpenAPI. Los formularios, además, necesitan reglas de validación: qué campos son obligatorios, el largo máximo de un texto, el rango de un número. Esas reglas se escribían a mano en esquemas de `zod`.

El contrato ya trae esas reglas. Las genera `drf-spectacular` a partir del modelo de Django: `minLength: 1` en los textos que no pueden quedar vacíos, `maxLength` desde `max_length`, `minimum` y `maximum` en los números, y la lista de campos obligatorios.

Atar el esquema escrito a mano al tipo generado (`satisfies z.ZodType<...>`) detecta si cambia el nombre o el tipo de un campo, pero no si cambia una regla. Si `max_length` pasa de 120 a 150, el formulario sigue cortando en 120 y nada lo avisa.

## Opciones consideradas

| Opción | Qué implica |
|--------|-------------|
| Esquemas escritos a mano, atados al tipo con `satisfies` | No hay herramientas nuevas, y se pueden escribir mensajes por campo. Las reglas quedan duplicadas y pueden desactualizarse sin que nada avise |
| Generarlos con Orval (modo `zod`) | Versión estable. Genera un esquema por endpoint (`BuildingsCreateBody`) y constantes para cada límite: 268 líneas para el contrato actual. Los nombres no coinciden con los de los tipos generados |
| **Generarlos con Hey API (plugin `zod`)** | Genera un esquema por tipo del contrato (`zBuildingRequest` para `BuildingRequest`), con los mismos nombres que los tipos: 123 líneas. Todavía no llegó a la versión 1.0 |

## Decisión

Se decide generar los esquemas de `zod` desde el contrato con el plugin `zod` de `@hey-api/openapi-ts`, como tercer paso de la regeneración. Así el modelo de Django define los campos, los tipos y también las reglas de validación.

Los mensajes de error no vienen en el contrato. Se definen una sola vez, con una configuración global de `zod` que traduce cada tipo de error a un mensaje legible ("Required", "Max 200 characters"). Esa configuración sirve para todos los formularios.

## Consecuencias

**Positivas**

- Un cambio de `max_length`, de un rango o de un campo obligatorio en Django llega al formulario con solo regenerar.
- Los formularios nuevos no escriben esquemas: usan el generado.
- Los mensajes son iguales en toda la aplicación.

**Negativas**

- Hey API está antes de la versión 1.0 y puede cambiar sin aviso. Se fija la versión exacta (`0.99.0`) y se actualiza a mano.
- Hey API 0.99.0 trae versiones de `js-yaml` y `cross-spawn` con vulnerabilidades conocidas. Se fuerzan versiones corregidas de la misma versión mayor con `overrides` en `package.json`. Al actualizar Hey API, hay que revisar si esos `overrides` siguen haciendo falta.
- El contrato no indica que haya que recortar espacios. Django los recorta antes de validar, así que un texto con solo espacios pasa la validación del navegador y la API lo rechaza con un 400.
- Los mensajes son genéricos por tipo de error, no por campo. Un formulario que necesite un mensaje propio tiene que extender el esquema generado.

## Implementación

- Generación: script `gen:api:zod` en `frontend/package.json`, que corre `openapi-ts -i openapi.yaml -o app/api/zod -p zod`. `npm run gen:api` lo ejecuta después de los tipos.
- El resultado es `frontend/app/api/zod/zod.gen.ts`. Es un archivo generado: se versiona y nunca se edita a mano.
- La salida va a una carpeta propia porque Hey API vacía la carpeta de salida antes de generar.
- Mensajes: `frontend/app/lib/zod-config.ts`, importado una vez en `frontend/app/root.tsx`.
