# Instrucciones para agentes: frontend

Ejecutar los comandos desde `frontend/`.

## Carpetas

- Agrupar el código por dominio: `app/<dominio>/`, con el mismo nombre que la app del backend.
- Dentro de cada dominio, separar en `pages/`, `components/`, `hooks/`, `utils/` y `types/`. Crear cada carpeta recién cuando haga falta.
- Mover a `app/shared/` lo que usa más de un dominio. No importar código de un dominio desde otro.
- Nombrar los archivos nuevos en kebab-case: `password-input.tsx`.

## Vistas y rutas

- Cada vista es un archivo en `app/<dominio>/pages/`, en kebab-case y con el nombre de la vista en singular: `dashboard.tsx`, `login.tsx`. Su componente por defecto va en PascalCase (`Dashboard`, `Login`).
- Los layouts van en `pages/` con el sufijo `-layout` (`protected-layout.tsx`) y envuelven `<Outlet />`.
- `protected-layout.tsx` es solo el middleware de autenticación: exporta `middleware`, `loader` y dibuja `<Outlet />`. No agrega estilos ni UI; el chrome de cada panel (header, menú lateral, SOS) va en un layout interno del dominio, como `resident/pages/resident-layout.tsx`.
- Declarar cada vista en `app/routes.ts` apuntando a su archivo de `pages/`. Importar los tipos generados de la ruta desde `./+types/<archivo>`.
- Cada vista exporta `meta` con su título y su descripción, en español: es lo que se ve en la pestaña del navegador y lo que leen los buscadores. El `meta` de la vista reemplaza (no se fusiona con) el de las rutas padre.

```tsx
export function meta(): Route.MetaDescriptors {
  return [
    { title: "Iniciar sesión | Ediflow" },
    {
      name: "description",
      content:
        "Ingresa a tu cuenta de Ediflow para acceder al portal del residente.",
    },
  ];
}
```

## Componentes

- Dar una sola responsabilidad a cada componente. Si una prop cambia qué elemento se dibuja, crear dos componentes: `Input` y `Textarea`, no `<Input multiline>`.
- Desestructurar las props en la firma y pasar el resto al elemento con `...rest`.
- Tipar las props nativas con `ComponentProps<"input">`, sin listarlas a mano.
- No usar `forwardRef` ni `React.FC`: en React 19, `ref` es una prop más.
- Combinar clases con `buildClassName`, que une las clases e ignora los valores vacíos. Ya existe en `app/shared/utils/`: no crear otra función igual.
- Extraer código compartido cuando la repetición ya existe, no antes.
- Los componentes compartidos se construyen con un diseño por defecto completo: identidad visual, estados (`hover`, foco, `disabled`) y comportamiento accesible viven adentro. Nunca entregar un cascarón sin estilo para que cada vista lo invente.
- La vista ajusta solo lo contextual vía `className` o slots: ancho, márgenes y posición en el layout. No redefine colores, estados ni estructura interna; eso se cambia en el componente.
- Un `variant` o `size` nuevo nace solo cuando el mismo significado visual ya se necesita en un segundo uso. Antes de eso es anticipación: la repetición manda, no la imaginación.
- `size` controla alto, padding y tipografía; nunca el ancho. El ancho lo decide el layout donde el componente se dibuja.
- Ojo: `className` concatena, no mergea. Para utilidades en conflicto (dos `w-*`), el CSS decide el ganador, no el orden del string: primero se corrige el default del componente.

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

## Colores y modo oscuro

- Usar solo los tokens de la paleta definidos en `app/app.css` con las utilidades de Tailwind: `bg-background`, `text-foreground`, `bg-primary`, `border-border`, `text-muted-foreground`, etc.
- No usar colores fijos de Tailwind (`bg-white`, `text-slate-900`, `bg-sky-50`) ni valores hex en estilos inline o CSS propio: no siguen la paleta y no cambian con el tema.
- El bloque `.dark` redefine los mismos tokens, así que esas utilidades ya cambian solas al activar la clase `dark`: no agregar `dark:` para un token. Reservar `dark:` solo para ajustes que no son un token de la paleta.
- Si falta un color, agregar el token en `@theme` de `app/app.css` y su valor oscuro en `.dark`; después usar la utilidad.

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
