# Cómo funcionan los tests en Django

Guía para quien empieza con Django: qué pasa por detrás cuando se corren los tests del backend. Los ejemplos salen de `structure/tests.py`, que prueba los endpoints de zonas y edificios.

## Camino rápido

Con PostgreSQL levantado (`docker compose up -d` desde `backend/`):

```bash
cd backend
uv run python manage.py test structure
```

Resultado esperado:

```text
Found 18 test(s).
..................
----------------------------------------------------------------------
Ran 18 tests in 0.051s

OK
```

Cada punto (`.`) es un test que pasó.

## Qué pasa cuando se corre el comando

```text
manage.py test structure
 │
 ├─ 1. Busca los tests de la app structure
 ├─ 2. Crea una base nueva, test_ediflow, y le aplica todas las migraciones
 ├─ 3. Por cada clase de tests:
 │     ├─ setUpTestData(): crea los datos comunes, una sola vez
 │     └─ Por cada método test_...:
 │          ├─ abre una transacción
 │          ├─ ejecuta el test
 │          └─ deshace la transacción (rollback): la base vuelve a como estaba
 ├─ 4. Borra la base test_ediflow
 └─ 5. Muestra el resultado: OK o la lista de fallas
```

### 1. Cómo encuentra los tests

Django no necesita una lista de tests: los descubre por convención de nombres.

| Qué busca | Ejemplo en este repo |
|-----------|----------------------|
| Archivos que empiezan con `test` | `structure/tests.py` |
| Clases que heredan de una clase de test | `class ZoneEndpointTests(APITestCase)` |
| Métodos que empiezan con `test_` | `def test_delete_returns_409_for_a_zone_with_buildings(self)` |

Un método que no empieza con `test_`, como `detail_url`, es un ayudante: no se ejecuta como test.

### 2. La base de datos de prueba

Los tests **nunca tocan la base de desarrollo**. Django crea una base aparte con el prefijo `test_`:

| Base | Nombre | Para qué |
|------|--------|----------|
| Desarrollo | `ediflow` | Los datos con los que probás a mano en la Browsable API o Swagger |
| Prueba | `test_ediflow` | Se crea vacía al empezar, recibe todas las migraciones y se borra al terminar |

Al aplicarle las migraciones, la base de prueba queda con las mismas tablas y las mismas reglas que la real: el `CHECK` de pisos no negativos y la clave foránea con `PROTECT`. Así, un test prueba el comportamiento verdadero, no una imitación.

### 3. Cada test empieza con la base limpia

Los tests heredan de `APITestCase`, que hereda de `TestCase` de Django. `TestCase` envuelve cada test en una **transacción** y la deshace al terminar.

Ejemplo: `test_delete_removes_a_zone_without_buildings` borra la zona `North`. Al terminar ese test, la transacción se deshace y `North` vuelve a existir para el test siguiente.

**Por eso los tests no dependen del orden.** Cada uno arranca desde el mismo estado. Django los ejecuta en orden alfabético (primero `BuildingEndpointTests`, después `ZoneEndpointTests`), pero el resultado sería el mismo en cualquier orden.

| Método | Cuándo corre | Para qué se usa |
|--------|--------------|-----------------|
| `setUpTestData()` | Una vez por clase | Crear los datos que comparten todos los tests de la clase. Es rápido porque escribe en la base una sola vez |
| `setUp()` | Antes de **cada** test | Preparar algo que cada test necesita nuevo. En este repo no hace falta |

> **Nota:** si un test modifica un objeto creado en `setUpTestData()`, como `self.zone`, la modificación no pasa al test siguiente. Django le da a cada test su propia copia.

## Anatomía de un test

Todos los tests siguen tres pasos: **preparar**, **actuar** y **verificar**. En inglés se conoce como *Arrange, Act, Assert*.

```python
def test_delete_returns_409_for_a_zone_with_buildings(self):
    # 1. Prepare: a zone with one building
    building = Building.objects.create(
        name="Tower", address="Main St 1", floors=5, zone=self.zone
    )

    # 2. Act: send the request, as the frontend would
    response = self.client.delete(self.detail_url(self.zone.pk))

    # 3. Check the response...
    self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
    self.assertEqual(
        response.json(), {"detail": "Cannot delete a zone that has buildings."}
    )
    # ...and the effect on the database
    self.assertTrue(Zone.objects.filter(pk=self.zone.pk).exists())
    self.assertTrue(Building.objects.filter(pk=building.pk).exists())
```

| Línea | Qué hace |
|-------|----------|
| `Building.objects.create(...)` | Guarda un edificio en la base de prueba. `self.zone` viene de `setUpTestData()` |
| `self.client.delete(...)` | Hace un `DELETE` a la API |
| `self.detail_url(self.zone.pk)` | Ayudante de la clase. Arma la URL `/api/zones/<id>/` con `reverse` |
| `response.json()` | Convierte el cuerpo de la respuesta en un diccionario de Python |
| Las dos últimas verificaciones | Comprueban que **no se borró nada**. Revisar solo el `409` no alcanza: la respuesta podría decir una cosa y la base, otra |

## El cliente de pruebas

`self.client` es un `APIClient` de DRF. Simula un navegador o el frontend, pero **sin red y sin servidor**: arma la petición en memoria y se la entrega directamente a Django.

```text
self.client.post(...)
 → urls.py → vista → serializer → modelo → base test_ediflow
 ← respuesta (código de estado + JSON)
```

La petición pasa por las mismas capas que una petición real. Por eso un test de este tipo prueba la ruta, la vista, el serializer y la base al mismo tiempo.

| Pieza | Qué hace |
|-------|----------|
| `self.client.get(url)` y `.post`, `.put`, `.patch`, `.delete` | Envían la petición con ese verbo |
| `format="json"` | Convierte el diccionario de Python en JSON y envía el encabezado `Content-Type: application/json`, igual que el frontend |
| `reverse("zone-list")` | Arma la URL a partir del `name` de la ruta en `urls.py`. Si la URL cambia, los tests siguen funcionando |

## Las verificaciones

Una verificación (*assertion*) compara lo que pasó con lo esperado. Si no coincide, el test falla en esa línea y muestra la diferencia.

| Método | Comprueba que… | Ejemplo |
|--------|----------------|---------|
| `assertEqual(a, b)` | `a` es igual a `b` | El código de estado es `201` |
| `assertTrue(x)` / `assertFalse(x)` | `x` es verdadero o falso | La zona existe, o ya no existe |
| `assertIn(a, b)` | `a` está dentro de `b` | El campo `name` aparece en los errores |

## Leer el resultado

| Símbolo | Con `-v 2` | Significa |
|---------|------------|-----------|
| `.` | `ok` | El test pasó |
| `F` | `FAIL` | Una verificación no se cumplió: el código respondió algo distinto de lo esperado |
| `E` | `ERROR` | El test no llegó a verificar: algo lanzó una excepción antes |

**Ejemplo real de `ERROR`:** si se quita el `destroy` reescrito de `ZoneDetailView`, borrar una zona con edificios lanza `ProtectedError`. En la API eso sería un `500`. En el test, el cliente vuelve a lanzar la excepción para que se vea dónde nació, y por eso el resultado es `ERROR` y no `FAIL`.

## Cómo saber si un test sirve

Un test que pasa no prueba nada si también pasaría con el código roto. Para comprobarlo:

1. Romper a propósito la regla que el test protege. Por ejemplo, quitar el `destroy` de `ZoneDetailView`.
2. Correr los tests: el test de esa regla **tiene que fallar**.
3. Restaurar el código y comprobar que todo vuelve a pasar.

Así se comprobó el test del `409` de este repo: ver el paso 11 de la [bitácora](4-flujo-api-tipada.md#11-tests-de-los-endpoints).

## Comandos útiles

Todos se corren desde `backend/`.

| Comando | Para qué |
|---------|----------|
| `uv run python manage.py test` | Corre los tests de todas las apps |
| `uv run python manage.py test structure` | Solo los de la app `structure` |
| `uv run python manage.py test structure.tests.ZoneEndpointTests` | Solo una clase |
| `uv run python manage.py test structure.tests.ZoneEndpointTests.test_put_replaces_the_zone` | Solo un test |
| `... -v 2` | Muestra el nombre y el resultado de cada test |
| `... --failfast` | Se detiene en la primera falla |
| `... --keepdb` | No borra `test_ediflow` al terminar. La próxima corrida arranca más rápido porque no vuelve a crear la base |

## Problemas comunes

| Síntoma | Causa | Solución |
|---------|-------|----------|
| `connection to server at "127.0.0.1", port 5432 failed` | PostgreSQL no está levantado | `docker compose up -d` desde `backend/` |
| `can't open file '.../manage.py'` | El comando se corrió desde la raíz del repo, y `manage.py` está en `backend/` | `cd backend` antes del comando |
| `database "test_ediflow" already exists` y pide confirmar | Una corrida anterior se cortó antes de borrar la base | Responder `yes`, o agregar `--noinput` para que la borre sin preguntar |
| `permission denied to create database` | El usuario de la base no puede crear bases nuevas. Pasa en algunos servicios en la nube | Correr los tests contra el PostgreSQL local de Docker |
| `Found 0 test(s)` | El archivo o los métodos no siguen la convención de nombres | Revisar que el archivo empiece con `test` y los métodos con `test_` |
