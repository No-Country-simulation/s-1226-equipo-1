# 0002. Una sola app `structure` para Zona, Edificio y Unidad

| | |
|---|---|
| **Estado** | Aceptada |
| **Fecha** | 2026-12-12 |
| **Afecta** | Backend: organización en apps de Django |
| **Relacionado** | [Especificación técnica, sección 4](<../Especificación técnica.md#4-estructura-organizativa>) · [Apps de Django y cohesión](../../backend/doc/5-conceptos-de-django.md#apps-y-cohesión) · [ADR 0001](0001-zona-con-edificios-no-se-borra.md) |

## Contexto

Django organiza el código en apps: módulos que agrupan modelos, vistas, migraciones y tests. Hay que decidir si Zona, Edificio y Unidad van en una app cada una o en una sola.

Las tres forman una jerarquía (**Zona → Edificio → Unidad**) unida por claves foráneas, y sus reglas las involucran juntas. El ADR 0001, por ejemplo, define el borrado de una zona en función de sus edificios.

## Opciones consideradas

| Opción | Qué implica |
|--------|-------------|
| Una app por entidad (`zones`, `buildings`, `units`) | Claves foráneas y migraciones que cruzan de app a app. Para entender una regla hay que leer varias carpetas |
| Una sola app para la jerarquía | Todo lo que cambia junto queda junto |

## Decisión

Se decide crear **una sola app, `structure`**, con los modelos Zona, Edificio y, más adelante, Unidad. El nombre sigue la planificación de [Implementación base](../../backend/doc/1-implementacion-base.md).

Se crea otra app solo cuando aparece otro dominio con su propio ciclo de vida, por ejemplo `accounts` (usuarios y roles) o `logbook` (bitácora).

## Consecuencias

**Positivas**

- Las reglas de la jerarquía se leen y se prueban en un solo lugar.
- Las migraciones de la jerarquía no dependen de otras apps.

**Negativas**

- Si la app crece mucho, `models.py` se puede dividir en un paquete `models/` con un archivo por modelo, sin crear apps nuevas.

## Implementación

App en `backend/structure/`, con la configuración `StructureConfig` en `structure/apps.py`.
