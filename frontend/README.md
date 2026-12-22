# Welcome to React Router!

A modern, production-ready template for building full-stack React applications using React Router.

[![Open in StackBlitz](https://developer.stackblitz.com/img/open_in_stackblitz.svg)](https://stackblitz.com/github/remix-run/react-router-templates/tree/main/default)

## Features

- 🚀 Server-side rendering
- ⚡️ Hot Module Replacement (HMR)
- 📦 Asset bundling and optimization
- 🔄 Data loading and mutations
- 🔒 TypeScript by default
- 🎉 TailwindCSS for styling
- 📖 [React Router docs](https://reactrouter.com/)

## Getting Started

### Installation

Install the dependencies:

```bash
npm install
```

### Development

Start the development server with HMR:

```bash
npm run dev
```

Your application will be available at `http://localhost:5173`.

### Linting

Check the code with ESLint. The rules live in `eslint.config.js`:

```bash
npm run lint
```

Add `-- --fix` to apply the automatic fixes.

## Estructura

El código de `app/` se organiza por dominio. Cada módulo del backend tiene su carpeta espejo en el frontend: `backend/structure/` se corresponde con `app/structure/`. Hoy existe solo `structure/` (zonas, edificios y unidades); los posibles futuros módulos (`users/`, `visits/`, `history/`) seguirán el mismo criterio.

```
app/
├── shared/            # Código general, usado por más de un feature
│   ├── api/           # Cliente de la API y tipos/zod generados desde openapi.yaml
│   └── components/, hooks/, utils/, types/   # solo cuando haya contenido
├── structure/         # Feature: espejo de backend/structure
│   ├── pages/         # Pantallas; cada una está asociada a una ruta
│   ├── components/    # Componentes usados solo por este feature
│   ├── hooks/         # Hooks usados solo por este feature
│   ├── utils/         # Funciones auxiliares de este feature
│   └── types/         # Tipos propios de este feature
├── lib/               # Configuración global de librerías (zod-config.ts)
├── routes.ts          # Tabla de rutas: apunta a los pages de cada feature
├── root.tsx
└── app.css
```

Reglas:

- **Dentro de cada feature**, las carpetas `pages/`, `components/`, `hooks/`, `utils/` y `types/` son opcionales. Se crean cuando hacen falta, no antes.
- **Lo compartido va a `shared/`.** Si algo se necesita en un segundo feature, se mueve a `shared/` en lugar de importarlo desde otro feature.
- **Los archivos de `shared/api/` se generan, no se editan a mano.** Para regenerarlos con los cambios del backend: `npm run gen:api` (requiere el backend en `../backend`).
- **Las rutas se declaran en `app/routes.ts`**, apuntando al archivo de `pages/` del feature correspondiente.

## Building for Production

Create a production build:

```bash
npm run build
```

## Deployment

### Docker Deployment

To build and run using Docker:

```bash
docker build -t my-app .

# Run the container
docker run -p 3000:3000 my-app
```

The containerized application can be deployed to any platform that supports Docker, including:

- AWS ECS
- Google Cloud Run
- Azure Container Apps
- Digital Ocean App Platform
- Fly.io
- Railway

### DIY Deployment

If you're familiar with deploying Node applications, the built-in app server is production-ready.

Make sure to deploy the output of `npm run build`

```
├── package.json
├── package-lock.json (or pnpm-lock.yaml, or bun.lockb)
├── build/
│   ├── client/    # Static assets
│   └── server/    # Server-side code
```

## Styling

This template comes with [Tailwind CSS](https://tailwindcss.com/) already configured for a simple default starting experience. You can use whatever CSS framework you prefer.

---

Built with ❤️ using React Router.
