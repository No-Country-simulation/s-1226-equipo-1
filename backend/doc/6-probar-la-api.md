# Probar la API: Browsable API y Swagger

Hay dos interfaces web para probar los endpoints sin usar curl. Las dos funcionan con el servidor de desarrollo levantado y no requieren instalar nada en el navegador.

| Interfaz | URL | Quién la provee |
|----------|-----|-----------------|
| **Browsable API** | La misma URL del endpoint, por ejemplo `http://127.0.0.1:8000/api/zones/` | Django REST Framework, activada por defecto |
| **Swagger UI** | `http://127.0.0.1:8000/api/schema/swagger-ui/` | `drf-spectacular` |

## Camino rápido

1. Levantar PostgreSQL. El archivo `compose.yaml` está en `backend/`:

   ```bash
   cd backend
   docker compose up -d
   ```

2. Levantar el servidor de desarrollo, también desde `backend/`:

   ```bash
   uv run python manage.py runserver
   ```

3. Abrir una de las URLs de la tabla anterior en el navegador.

## Cuál usar

| Necesidad | Browsable API | Swagger UI |
|-----------|---------------|------------|
| Probar rápido un endpoint que ya conocés | ✅ Abrís la URL y listo | ✅ |
| Ver **todos** los endpoints en una sola página | ❌ Hay que saber cada URL | ✅ |
| Ver qué campos acepta cada endpoint y de qué tipo | ⚠️ Solo en el formulario | ✅ Sección *Schemas* |
| Ver todos los códigos de respuesta posibles | ❌ | ✅ |
| Compartir la documentación con el equipo de frontend | ❌ | ✅ |
| Funciona sin conexión a internet | ✅ | ❌ Carga sus archivos desde un CDN (`cdn.jsdelivr.net`) |

## Browsable API

Es la interfaz HTML de Django REST Framework. Aparece cuando se abre un endpoint desde el navegador. Un cliente como curl o el frontend recibe JSON, porque pide `application/json`.

### En una lista (`/api/zones/`)

| Parte de la página | Para qué sirve |
|--------------------|----------------|
| Bloque superior | La respuesta del `GET`: código de estado, encabezados y JSON |
| Formulario inferior | Crea un registro con `POST` |

### En un detalle (`/api/zones/1/`)

| Parte de la página | Para qué sirve |
|--------------------|----------------|
| Botón rojo **DELETE** | Borra el registro (pide confirmación) |
| Formulario inferior | Edita el registro con **PUT** (todos los campos) o **PATCH** (solo los que se envían) |

### Pestañas del formulario

| Pestaña | Cómo se completa |
|---------|------------------|
| **Raw data** | Se escribe el JSON a mano en *Content*, por ejemplo `{"name": "Zona Sur"}` |
| **HTML form** | Un campo por cada atributo, con listas desplegables para las claves foráneas |

En un detalle, el formulario aparece **precargado** con los datos actuales del registro. Esto solo pasa con vistas genéricas, porque declaran su `serializer_class` y la interfaz lo puede leer. Con `APIView`, el cuadro aparece vacío. Ver [De `APIView` a vistas genéricas](5-conceptos-de-django.md#de-apiview-a-vistas-genéricas).

## Swagger UI

Es una página que dibuja el contrato OpenAPI de la API. La configuración está en `config/settings.py` (`REST_FRAMEWORK` y `SPECTACULAR_SETTINGS`) y las rutas en `config/urls.py`.

### Probar un endpoint

1. Hacer clic en el endpoint para desplegarlo, por ejemplo `POST /api/zones/`.
2. Hacer clic en **Try it out**.
3. Completar los parámetros. Para un `POST`, `PUT` o `PATCH`, editar el JSON de ejemplo del *Request body*. Para un detalle, escribir el `id` en el campo del parámetro.
4. Hacer clic en **Execute**.

### Leer la respuesta

| Bloque | Qué muestra |
|--------|-------------|
| **Curl** | El comando curl equivalente, listo para copiar |
| **Request URL** | La URL a la que se envió la petición |
| **Server response** | El código de estado y el JSON que devolvió la API |
| **Responses** | Los códigos documentados para ese endpoint |

### Otras secciones

| Sección | Qué contiene |
|---------|--------------|
| Grupos (`buildings`, `zones`) | Los endpoints, agrupados por la primera parte de la URL |
| **Schemas**, al final | Cada serializer con sus campos, tipos y si son obligatorios o de solo lectura |
| Botón **Authorize** | Para enviar el token `access` que devuelve `POST /api/auth/login/`. Las rutas protegidas lo necesitan |

> **Limitación conocida:** Swagger muestra solo los códigos que `drf-spectacular` puede deducir. Para `DELETE /api/zones/{id}/` documenta únicamente el `204`. El `404` (zona inexistente) y el `409` (zona con edificios) no aparecen en *Responses*, aunque la API sí los devuelve. Se pueden documentar con `@extend_schema`.

## El contrato OpenAPI

Swagger UI no tiene la información de la API: la lee de un archivo, el **contrato OpenAPI**, que `drf-spectacular` genera a partir de las vistas y los serializers. Ese contrato se puede obtener de dos formas:

| Forma | Cómo | Cuándo se genera |
|-------|------|------------------|
| Endpoint | `GET /api/schema/` (es lo que lee Swagger) | En cada petición, con el servidor levantado |
| Comando | `uv run python manage.py spectacular --color --validate --file schema.yml` | Cuando se ejecuta el comando. No necesita el servidor |

### Para qué sirve el comando si Swagger ya funciona

Swagger alcanza para **mirar y probar**. El archivo que genera el comando sirve para lo que viene después:

| Uso | Por qué necesita el archivo |
|-----|-----------------------------|
| Generar los tipos de TypeScript del frontend | `openapi-typescript` necesita un contrato como entrada. Con un archivo no hace falta levantar el backend para generar los tipos |
| Revisar cambios del contrato en un PR | Si el archivo se versiona en git, el diff muestra qué endpoint o campo cambió. Un cambio que rompe el frontend se ve antes del merge |
| Validar el contrato | `--validate` comprueba que el archivo cumpla con el estándar OpenAPI y muestra los *warnings* en la terminal. Con Swagger, esos avisos quedan en la consola del servidor y es fácil no verlos |
| Automatizar en CI | Un pipeline puede generar el contrato y fallar si tiene errores, sin levantar un servidor |

| Opción del comando | Qué hace |
|--------------------|----------|
| `--file schema.yml` | Escribe el contrato en ese archivo. Sin esta opción, lo imprime en la terminal |
| `--validate` | Valida el contrato contra el estándar OpenAPI |
| `--color` | Colorea los *warnings* en la terminal |

## Problemas comunes

| Síntoma | Causa | Solución |
|---------|-------|----------|
| El navegador no carga la página | El servidor no está levantado | `uv run python manage.py runserver` desde `backend/` |
| `OperationalError: connection to server at "127.0.0.1", port 5432 failed` | PostgreSQL está caído, o el servidor arrancó antes que la base | `docker compose up -d` desde `backend/` y volver a levantar el servidor |
| `error: Failed to spawn: ruff` (o el comando que sea) | El comando se ejecutó desde la raíz del repo. `uv` solo encuentra el proyecto dentro de `backend/` | `cd backend` antes del comando, o `uv run --directory backend <comando>` |
| Swagger aparece en blanco | Sin conexión a internet: no puede descargar sus archivos del CDN | Usar la Browsable API |
| Un endpoint de Swagger no muestra el cuerpo del `POST` | La vista no declara `serializer_class` (por ejemplo, una `APIView`) | Pasarla a vista genérica, o documentarla con `@extend_schema` |
