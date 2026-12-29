# Instrucciones para agentes: backend

Ejecutar los comandos desde `backend/` y con `uv run`.

## API

- Nombrar las URLs por recurso y en plural, sin el nombre de la app: `api/buildings/`, no `api/structure/buildings/`. Así se pueden reorganizar las apps sin romper el frontend.
- Nombrar los esquemas del contrato con palabras simples del producto, no con nombres de clases o librerías: `LoginRequest` y `LoginResponse`, no `EmailTokenObtainPairRequest`. Si drf-spectacular deriva el nombre de una clase, fijarlo con `get_name` en la extensión de `schema.py`, así el contrato y los tipos generados se entienden sin conocer el backend.
- Crear una app nueva solo para un dominio con su propio ciclo de vida. Los modelos que cambian juntos van en la misma app: zonas, edificios y unidades están en `structure`.

## Permisos

- Definir los permisos y qué rol los tiene en `accounts/permissions.py`. Es el único lugar que relaciona roles con permisos.
- En las vistas, preguntar por un permiso, nunca por un rol. Así, agregar un rol no obliga a tocar las vistas.
- Declarar en cada vista un permiso para leer y otro para modificar, con `ViewManagePermissionMixin`. Una vista sin permisos queda abierta a cualquiera.
- Filtrar los datos en `get_queryset` según lo que el usuario tiene asignado. El permiso dice qué puede hacer, no sobre qué datos.

Ejemplo:

```python
class BuildingListView(ViewManagePermissionMixin, generics.ListCreateAPIView):
    view_permission = Permission.VIEW_BUILDINGS
    manage_permission = Permission.MANAGE_BUILDINGS
    serializer_class = BuildingSerializer

    def get_queryset(self):
        return Building.objects.filter(users=self.request.user)
```

## Tests

- Cubrir en cada endpoint protegido: sin sesión (401), sin permiso (403) y con permiso.
- Cubrir que el usuario no accede a datos fuera de su alcance.

## Antes de terminar

```bash
uv run ruff format --check .
uv run ruff check .
uv run python manage.py test
```
