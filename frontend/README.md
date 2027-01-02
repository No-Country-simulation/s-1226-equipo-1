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

El código de `app/` se organiza por dominio. Cada dominio se corresponde con el módulo del backend del mismo nombre cuando existe. Hoy están `accounts/` (login y layout de rutas protegidas), `home/` (página pública principal), `resident/` (dashboard del residente), `admin/` (dashboard de administración) y `security/` (dashboard de seguridad); los próximos módulos seguirán el mismo criterio.

```
frontend/
├── doc/                 # Documentación para el equipo
└── app/
    ├── accounts/        # Dominio de cuentas: login y layout de rutas protegidas
    │   └── pages/
    ├── home/            # Dominio de la página pública principal
    │   └── pages/
    ├── resident/        # Dominio del residente
    │   ├── components/
    │   └── pages/
    ├── admin/           # Dominio de administración
    │   └── pages/
    ├── security/        # Dominio de seguridad
    │   └── pages/
    ├── shared/          # Código general, usado por más de un dominio
    │   ├── api/         # Cliente de la API y tipos/zod generados desde openapi.yaml
    │   ├── components/  # Componentes reutilizables
    │   └── utils/       # Funciones auxiliares compartidas
    ├── lib/             # Configuración global de librerías (zod-config.ts)
    ├── sessions.server.ts # Sesión en cookie y middleware de rutas protegidas
    ├── routes.ts        # Tabla de rutas: apunta a los pages de cada dominio
    ├── root.tsx
    └── app.css
```

Reglas:

- **Dentro de cada dominio**, las carpetas `pages/`, `components/`, `hooks/`, `utils/` y `types/` son opcionales. Se crean cuando hacen falta, no antes.
- **Lo compartido va a `shared/`.** Si algo se necesita en un segundo dominio, se mueve a `shared/` en lugar de importarlo desde otro dominio.
- **Los archivos de `shared/api/` se generan, no se editan a mano.** Para regenerarlos con los cambios del backend: `npm run gen:api` (requiere el backend en `../backend`).
- **Las rutas se declaran en `app/routes.ts`**, apuntando al archivo de `pages/` del dominio correspondiente.
- **La documentación va en `doc/`.** Por ejemplo, [`doc/1-sesion-y-rutas-protegidas.md`](doc/1-sesion-y-rutas-protegidas.md) explica cómo funcionan la cookie de sesión y las rutas protegidas, y [`doc/2-paleta-y-modo-oscuro.md`](doc/2-paleta-y-modo-oscuro.md) explica los tokens de color y el modo oscuro.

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
