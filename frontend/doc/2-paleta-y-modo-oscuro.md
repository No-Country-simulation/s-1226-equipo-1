# Paleta de colores y modo oscuro

Este documento explica cómo están definidos los colores del frontend en `app/app.css` y por qué el modo oscuro cambia todos los componentes que usan los tokens sin tocar cada componente.

## Idea general

- La paleta se declara una vez en `app/app.css` con el bloque `@theme` de Tailwind CSS v4.
- Cada token es una variable CSS con prefijo `--color-*`.
- Los componentes no escriben colores fijos: usan utilidades como `bg-primary`, `text-foreground` o `border-border`.
- El bloque `.dark` redefine las mismas variables con los valores oscuros.
- Si `dark` está en `<html>`, cualquier elemento que use esas utilidades toma automáticamente los valores oscuros.

La respuesta corta a “¿si cambio `html` a `dark` todo pasa a la variante oscura?” es **sí, siempre que el elemento use tokens**. Los colores fijos como `bg-white` o `text-slate-900` no cambian solos, porque no apuntan a ninguna variable de la paleta.

## 1. Declarar los tokens con `@theme`

En `app/app.css`:

```css
@import "tailwindcss";

@custom-variant dark (&:where(.dark, .dark *));

@theme {
  --color-background: #eef2f6;
  --color-foreground: #1a1d21;
  --color-primary: #86c742;
  --color-cielo-soft: #e4f5fc;
  --color-semaforo-green-bg: #d8f8e2;
  /* ... resto de los tokens ... */
}
```

En Tailwind v4, todo lo que se declara dentro de `@theme` con el prefijo `--color-*` pasa a ser parte del tema:

| Token declarado            | Utilidades que genera Tailwind                                             |
| -------------------------- | -------------------------------------------------------------------------- |
| `--color-background`       | `bg-background`, `text-background`, `border-background`, `ring-background` |
| `--color-primary`          | `bg-primary`, `text-primary`, `border-primary`, `ring-primary`             |
| `--color-muted-foreground` | `text-muted-foreground`, `bg-muted-foreground`, etc.                       |

Además, Tailwind genera la variable CSS real (`--color-primary`) y las utilidades la referencian. Dicho de forma simple:

```css
.bg-primary {
  background-color: var(--color-primary);
}
```

El componente escribe `className="bg-primary"` y nunca escribe `#86c742`. Por eso cambiar `--color-primary` alcanza para cambiar todos los elementos que la usan.

Los modificadores de opacidad también funcionan sobre esos tokens:

```tsx
<div className="bg-background/85" />
```

Genera el color del token mezclado con transparencia.

## 2. El bloque `.dark` redefine las variables

Después de `@theme`, `app.css` tiene:

```css
.dark {
  --color-background: #0f1216;
  --color-foreground: #eceef1;
  --color-card: #1d222b;
  /* ... resto de los tokens oscuros ... */
}
```

Esto no es una segunda paleta que Tailwind tenga que conocer: es CSS común. Las variables CSS se heredan como cualquier propiedad. Si el `<html>` tiene la clase `dark`, el navegador usa el valor oscuro de las variables para todos los descendientes.

Por eso un componente como este:

```tsx
<Card className="bg-card text-card-foreground border-border">
```

se ve claro u oscuro sin saber que existe un tema oscuro. En modo claro `--color-card` vale `#ffffff`; en modo oscuro vale `#1d222b`.

## 3. Cómo se activa `dark`

Por defecto, Tailwind usa `prefers-color-scheme` para la variante `dark:`. En este proyecto lo reemplazamos con una clase:

```css
@custom-variant dark (&:where(.dark, .dark *));
```

Con esta regla:

- `dark` solo se activa si existe la clase `.dark` en un ancestro (normalmente `<html>`).
- El selector `.dark *` cubre a los descendientes.
- `:where(...)` no suma especificidad, para no pelear con otras clases.

Esto permite que la variante `dark:` de Tailwind funcione con la clase `.dark`:

```tsx
<span className="bg-sky-50 text-sky-500 dark:border-sky-900 dark:bg-sky-950 dark:text-sky-400">
```

Pero ojo: las utilidades comunes (`bg-primary`, `text-foreground`) no necesitan `dark:`. Ya cambian solas porque usan variables que `.dark` redefine. `dark:` se reserva para casos donde el valor no es un token (por ejemplo, ajustar un color de la escala de Tailwind que no está en la paleta).

También `color-scheme` acompaña al tema para que los controles nativos del navegador (scrollbars, inputs, selects) se vean coherentes:

```css
html {
  color-scheme: light;
}

html.dark {
  color-scheme: dark;
}
```

## 4. Cómo funciona el botón provisional

El componente `app/shared/components/theme-toggle.tsx`:

1. Lee si `<html>` tiene la clase `dark` con `useSyncExternalStore`.
2. Al hacer clic, alterna `document.documentElement.classList.toggle("dark", ...)`.
3. Guarda la elección en `localStorage` bajo la clave `theme`.
4. Dispara un evento `themechange` para que el propio botón y cualquier suscriptor se enteren.

En `root.tsx` hay un script inline en `<head>` que lee `localStorage` antes de que React hidrate y agrega `dark` si corresponde. Eso evita el parpadeo blanco al recargar en modo oscuro.

Para probar sin usar el botón, desde DevTools:

```js
document.documentElement.classList.toggle("dark");
```

Como la clase está en el elemento raíz, todo el árbol de la aplicación se actualiza a la vez.

Este botón es provisional: vive en un PR aparte con base en el PR del diseño para poder simplificar su lógica. Cuando exista el manejo definitivo de tema, se pueden borrar `theme-toggle.tsx`, el script inline de `root.tsx` y la mención del botón en este documento. Los tokens y el bloque `.dark` quedan igual.

## 5. Qué no cambia automáticamente

Esto es la parte que hay que tener presente al crear componentes nuevos:

- **Colores fijos de Tailwind** como `bg-white`, `text-slate-900`, `bg-sky-50`, `text-red-600` no usan la paleta. Si el diseño oscuro cambia ese color, hay que usar un token o agregar la variante `dark:`.
- **Colores hex en estilos inline o CSS propio** tampoco cambian solos.
- **Tokens que no estén definidos en `.dark`** mantienen el valor claro. Al agregar un token nuevo, definir su versión oscura en `.dark` si corresponde.
- **Utilidades de opacidad** como `bg-primary/90` siguen al token porque se calculan sobre la variable.

Las dos estrategias se usan según el caso:

- `bg-card`, `text-card-foreground`, `border-border`: cambian solos con el tema.
- Un badge sobre una imagen puede usar `bg-white/90 text-foreground` en claro y `dark:bg-slate-900/70 dark:text-white` en oscuro, porque ahí el diseño pide un color distinto que no es un token de la paleta.

## 6. Cómo agregar un token nuevo

1. Agregar la variable en `@theme` dentro de `app/app.css`:

   ```css
   --color-warning: #f59e0b;
   ```

2. Agregar su valor oscuro en `.dark` si cambia:

   ```css
   .dark {
     --color-warning: #fbbf24;
   }
   ```

3. Usar la utilidad en el componente: `text-warning`, `bg-warning`, `border-warning`.

4. Probar ambos temas con el botón provisional o agregando la clase `dark` en `<html>` antes de dar la tarea por terminada.

## 7. Regla práctica para componentes nuevos

- Usar tokens (`bg-background`, `text-foreground`, `bg-primary`, `border-border`, etc.) antes que colores fijos.
- Si un color del diseño no está en la paleta, agregar el token en `app.css` en vez de escribirlo en el componente.
- Si un caso puntual necesita otro valor solo en oscuro, usar `dark:` con moderación y dejar el claro basado en tokens.
- No definir `@theme` dentro de componentes ni duplicar hex en archivos `.tsx`.
