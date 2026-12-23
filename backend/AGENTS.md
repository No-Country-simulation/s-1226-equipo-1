# Instrucciones para agentes: backend

Ejecutar los comandos desde `backend/` y con `uv run`. Las guías de implementación están en [`doc/`](doc/).

## API

- Nombrar las URLs por recurso y en plural, sin el nombre de la app: `api/buildings/` (ADR 0004).
- Crear una app nueva solo para un dominio con su propio ciclo de vida (ADR 0002).

## Permisos

- Definir los permisos y qué rol los tiene en `accounts/permissions.py` (ADR 0008).
- En las vistas, preguntar por un permiso con `HasAppPermission`, nunca por un rol.
- Filtrar los datos según lo que el usuario tiene asignado, además de validar el permiso.

## Tests

- Cubrir en cada endpoint protegido: sin sesión (401), sin permiso (403) y con permiso.
- Cubrir que el usuario no accede a datos fuera de su alcance.

## Antes de terminar

```bash
uv run ruff format --check .
uv run ruff check .
uv run python manage.py test
```
