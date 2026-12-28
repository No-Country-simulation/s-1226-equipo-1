# Instrucciones para agentes: frontend

Ejecutar los comandos desde `frontend/`.

## Carpetas

- Agrupar el código por dominio: `app/<dominio>/`, con el mismo nombre que la app del backend.
- Dentro de cada dominio, separar en `pages/`, `components/`, `hooks/`, `utils/` y `types/`. Crear cada carpeta recién cuando haga falta.
- Mover a `app/shared/` lo que usa más de un dominio. No importar código de un dominio desde otro.
- Nombrar los archivos nuevos en kebab-case: `password-input.tsx`.

## Componentes

- Dar una sola responsabilidad a cada componente. Si una prop cambia qué elemento se dibuja, crear dos componentes: `Input` y `Textarea`, no `<Input multiline>`.
- Desestructurar las props en la firma y pasar el resto al elemento con `...rest`.
- Tipar las props nativas con `ComponentProps<"input">`, sin listarlas a mano.
- No usar `forwardRef` ni `React.FC`: en React 19, `ref` es una prop más.
- Combinar clases con `buildClassName`, que une las clases e ignora los valores vacíos. Ya existe en `app/shared/utils/`: no crear otra función igual.
- Extraer código compartido cuando la repetición ya existe, no antes.

Ejemplo:

```tsx
type CardProps = ComponentProps<"section"> & {
  heading: string;
};

export function Card({ heading, className, children, ...rest }: CardProps) {
  return (
    <section
      {...rest}
      className={buildClassName("rounded-md border p-4", className)}
    >
      <h2>{heading}</h2>
      {children}
    </section>
  );
}
```

## Formularios

- Validar con `react-hook-form` y el esquema de `zod` generado para ese dato. No reescribir las reglas a mano: salen del modelo del backend y quedarían duplicadas.
- Los campos de formulario ya dibujan su label, su descripción y su error. Pasarlos como props, sin agregarlos alrededor.
- Los campos reciben `error` como texto. No validan por su cuenta.

Ejemplo:

```tsx
const { register, handleSubmit, formState } = useForm({
  resolver: zodResolver(zBuildingRequest),
});

<Input
  label="Nombre"
  error={formState.errors.name?.message}
  {...register("name")}
/>;
```

## Código generado

- No editar a mano `openapi.yaml`, `app/shared/api/schema.d.ts` ni `app/shared/api/zod/`. Regenerarlos con `npm run gen:api`.

## Antes de terminar

```bash
npm run typecheck
npm run lint
npm run build
```
