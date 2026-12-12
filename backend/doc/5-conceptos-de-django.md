# Conceptos de Django

Conceptos de Django que aparecen al implementar el backend, explicados con su equivalente en otros frameworks cuando ayuda. Cada sección responde una pregunta concreta.

## Índice

| Pregunta | Sección |
|----------|---------|
| ¿Qué es un proyecto y qué es una app? | [Proyecto y apps](#proyecto-y-apps) |
| ¿Cuándo conviene crear otra app? | [Apps y cohesión](#apps-y-cohesión) |

## Proyecto y apps

Django organiza el código en dos niveles:

| Nivel | Qué es | En este repo |
|-------|--------|--------------|
| **Proyecto** | La configuración general: base de datos, URLs raíz y la lista de apps activas | `backend/config/` (`settings.py`, `urls.py`) |
| **App** | Un módulo que agrupa todo lo de un tema del negocio: modelos, vistas, migraciones y tests | `backend/structure/` |

En Spring Boot, el proyecto equivale a la clase `@SpringBootApplication` junto con `application.properties`, y cada app equivale a un paquete por funcionalidad.

### Crear una app

```bash
cd backend
uv run python manage.py startapp <nombre>
```

| Archivo generado | Para qué sirve | Equivalente en Spring |
|------------------|----------------|-----------------------|
| `models.py` | Entidades, que se traducen en tablas | `@Entity` |
| `views.py` | Lo que responde a cada petición HTTP | `@RestController` |
| `migrations/` | Historial de cambios del esquema de la base | Flyway o Liquibase |
| `admin.py` | Registro de modelos en el panel de admin de Django | — |
| `apps.py` | Configuración de la app, incluido su nombre | — |
| `tests.py` | Tests de la app | `src/test/...` |

> **Crear la carpeta no alcanza.** Django ignora la app hasta que se agrega su nombre a `INSTALLED_APPS` en `config/settings.py`. Sin ese paso, `makemigrations` no detecta sus modelos.

## Apps y cohesión

**Cohesión** es el grado en que las piezas de un módulo pertenecen juntas. Un módulo es cohesivo cuando sus piezas cambian por los mismos motivos y dependen entre sí.

La pregunta para decidir si algo va en la misma app no es "¿son entidades distintas?", sino **"¿cambian juntas y dependen entre sí?"**.

### Misma app

Van juntas las entidades que:

- están unidas por claves foráneas que forman una jerarquía o un agregado;
- comparten reglas de negocio;
- suelen cambiar en el mismo PR.

Ejemplo: Zona, Edificio y Unidad van en `structure` ([ADR 0002](../../docs/decisiones-adr/0002-una-app-structure-para-la-jerarquia.md)).

### Otra app

Conviene separar cuando aparece otro **dominio**, con su propio ciclo de vida y sus propias reglas:

| App | Contenido | Por qué va separada |
|-----|-----------|---------------------|
| `structure` | Zona, Edificio, Unidad | La jerarquía física |
| `accounts` | Usuarios, roles, invitaciones | Autenticación y permisos: otro tema |
| `logbook` | Bitácora | Registra eventos sobre la estructura, pero no es la estructura |

Una app puede tener una clave foránea hacia otra, por ejemplo una entrada de bitácora que apunta a un edificio. Lo importante es que cada app tenga un tema claro.

### Señales de una mala división

| Señal | Qué indica |
|-------|------------|
| Cada cambio toca varias apps a la vez | Se separó lo que debía ir junto |
| Dos apps se importan mutuamente | Las dos son, en realidad, una sola |
| Una app mezcla temas sin relación (usuarios y edificios) | Hay que separarla |
| Un `models.py` muy largo, pero de un solo tema | No hace falta otra app: se divide en un paquete `models/` con un archivo por modelo |
