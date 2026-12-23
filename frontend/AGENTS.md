# Instrucciones para agentes: frontend

Ejecutar los comandos desde `frontend/`. La organización de carpetas está en el [README](README.md#estructura).

## Componentes

- Dar una sola responsabilidad a cada componente. Si una prop cambia qué elemento se dibuja, crear dos componentes: `Input` y `Textarea`, no `<Input multiline>`.
- Desestructurar las props en la firma y pasar el resto al elemento con `...rest`.
- Tipar las props nativas con `ComponentProps<"input">`, sin listarlas a mano.
- No usar `forwardRef` ni `React.FC`: en React 19, `ref` es una prop más.
- Usar `Field` para el label, la descripción y el error de los campos de formulario.
- Combinar clases con `buildClassName`.
- Extraer código compartido cuando la repetición ya existe, no antes.
- Nombrar los archivos nuevos en kebab-case: `password-input.tsx`.

Ejemplo de referencia: `app/shared/components/input.tsx`.

## Formularios

- Validar con `react-hook-form` y los esquemas de `app/shared/api/zod/`, sin reescribir las reglas a mano (ADR 0006).
- Los componentes de campo reciben `error` como texto. No validan por su cuenta.

## Código generado

- No editar a mano `openapi.yaml`, `app/shared/api/schema.d.ts` ni `app/shared/api/zod/`. Regenerarlos con `npm run gen:api`.

## Antes de terminar

```bash
npm run typecheck
npm run lint
npm run build
```
