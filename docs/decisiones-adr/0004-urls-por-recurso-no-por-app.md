# 0004. Las URLs de la API nombran recursos, no apps

| | |
|---|---|
| **Estado** | Aceptada |
| **Fecha** | 2026-12-12 |
| **Afecta** | Backend: rutas de la API REST; frontend: cliente HTTP |
| **Autor** | alelex10 |

## Contexto

Cada app de Django tiene su propio `urls.py`, y `config/urls.py` lo monta bajo un prefijo. El primer endpoint de edificios quedó montado en `api/structure/`, así que la URL era `/api/structure/buildings/`.

La URL es parte del contrato con el frontend. En cambio, la app donde vive cada modelo es un detalle interno del backend (ver ADR 0002).

## Opciones consideradas

| Opción | URL de ejemplo | Qué implica |
|--------|----------------|-------------|
| Prefijo con el nombre de la app | `/api/structure/buildings/` | Si un modelo cambia de app, la URL cambia y el frontend se rompe |
| Prefijo común, URL por recurso | `/api/buildings/` | La organización interna en apps puede cambiar sin tocar el contrato |

## Decisión

Se decide montar todas las apps bajo el mismo prefijo `api/`. Cada ruta nombra el recurso en plural: `api/zones/`, `api/buildings/`.

## Consecuencias

**Positivas**

- El frontend no depende de cómo el backend reparte los modelos en apps.
- Las URLs siguen la convención REST habitual.

**Negativas**

- Dos apps no pueden definir el mismo nombre de recurso. Si chocan, Django usa la primera ruta que coincide, así que hay que revisar los nombres al agregar una app.

## Implementación

En `backend/config/urls.py`, cada app se incluye con `path("api/", include("<app>.urls"))`. Las rutas de cada app, por ejemplo `buildings/`, se definen en su propio `urls.py`.
