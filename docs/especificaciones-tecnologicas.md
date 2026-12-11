# Ediflow — especificaciones tecnológicas

> Documento de referencia del stack técnico del proyecto. Las versiones indicadas corresponden a las instaladas actualmente en el repositorio. Los puntos marcados como pendientes aún no han sido definidos o implementados.

## 1. Frontend

Tecnologías instaladas:

- **Vite 8.4.2:** bundler y entorno de desarrollo.
- **React 19.3.1:** biblioteca de UI.
- **React DOM 19.3.1:** renderizado en el navegador.
- **TypeScript 5.9.3:** tipado estático.
- **React Router 8.5.4:** enrutamiento y framework de la app.
- **Tailwind CSS 4.3.5:** estilos utilitarios.
- **`@tailwindcss/vite` 4.3.5:** integración de Tailwind con Vite.

Tipos y utilidades instalados:

- **`@types/react`: 19.3.3.**
- **`@types/react-dom`: 19.3.0.**
- **`@types/node`: 22.**
- **`isbot`: 5.2.5.**

Otros datos:

- **Despliegue:** pendiente de acordar.

### Pendiente de instalar

- **Zod:** pendiente de instalar (validación de esquemas).
- **React Hook Form:** pendiente de instalar (manejo de formularios).

## 2. Backend

Tecnologías instaladas:

- **Python 3.12.4:** lenguaje y runtime.
- **Django 6.1.4:** framework web.
- **Django REST Framework 3.18.3:** API REST.
- **`django-cors-headers` 4.9.0:** configuración de CORS.
- **`django-filter` 26.2:** filtrado de consultas.
- **`djangorestframework-simplejwt` 5.5.1:** autenticación mediante JWT.
- **`drf-spectacular` 0.30.0:** documentación de la API (OpenAPI).
- **Pillow 13.0.0:** procesamiento de imágenes.
- **`psycopg` 3.3.10:** driver de PostgreSQL.
- **`python-dotenv` 1.2.4:** carga de variables de entorno.

Otros datos:

- **Gestor de dependencias:** `uv` (`pyproject.toml` + `uv.lock`).
- **Requisito de Python:** `>=3.12`.
- **Despliegue:** pendiente de acordar.

## 3. Base de datos

- **Desarrollo actual:** SQLite (`backend/db.sqlite3`).
- **Producción / definitivo:** PostgreSQL, pendiente de migrar.
- **Hosting de PostgreSQL:** Neon, previsto.

La migración a PostgreSQL alojado en Neon está prevista, pero aún no se ha realizado.

## 4. Gestión de tickets y flujo de trabajo

- **Herramienta:** GitHub Projects.
- **Equivalencia:** un issue equivale a un ticket.
- **Pull requests:** un PR corresponde a una tarea.
- **Ramas:** una rama por tarea.
- **Revisión:** otra persona revisa la rama/PR.
- **Integración:** si la revisión se aprueba, se mergea.

Flujo resumido:

1. Crear el issue (ticket) en GitHub Projects.
2. Crear una rama dedicada para la tarea.
3. Implementar la tarea y abrir un PR.
4. Solicitar revisión de otra persona del equipo.
5. Si se aprueba, mergear el PR.

## 5. Resumen de pendientes

- Acordar el despliegue del frontend.
- Acordar el despliegue del backend.
- Instalar Zod en el frontend.
- Instalar React Hook Form en el frontend.
- Migrar la base de datos de SQLite a PostgreSQL localmente como en Neon.
