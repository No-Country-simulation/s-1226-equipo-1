# Registro de decisiones de arquitectura (ADR)

Cada decisión de diseño que ya se tomó queda escrita en un archivo corto: qué se decidió, por qué y qué implica. Así cualquier integrante puede entender por qué el código es como es sin tener que reconstruir la conversación.

> **ADR o consulta pendiente.** Un ADR registra una decisión **ya tomada**. Las preguntas que todavía esperan la respuesta del equipo o del cliente se registran en `docs/decisiones/`.

## Índice

| N.º | Decisión | Estado |
|-----|----------|--------|
| [0001](0001-zona-con-edificios-no-se-borra.md) | Una zona con edificios no se puede borrar | Aceptada |
| [0002](0002-una-app-structure-para-la-jerarquia.md) | Una sola app `structure` para Zona, Edificio y Unidad | Aceptada |
| [0003](0003-permisos-editables-por-superadmin.md) | Permisos por rol editables desde la aplicación | Propuesta |
| [0004](0004-urls-por-recurso-no-por-app.md) | Las URLs de la API nombran recursos, no apps | Aceptada |
| [0005](0005-contrato-openapi-fuente-unica-de-tipos.md) | El contrato OpenAPI es la fuente única de los tipos del frontend | Aceptada |
| [0006](0006-esquemas-zod-generados-desde-el-contrato.md) | Los esquemas de validación del frontend se generan desde el contrato | Aceptada |
| [0007](0007-modelo-de-usuario-propio.md) | Modelo de usuario propio desde el principio | Aceptada |
| [0008](0008-rol-en-el-usuario-y-permisos-por-rol-en-codigo.md) | Rol en el usuario y permisos por rol definidos en código | Aceptada |
| [0009](0009-zona-y-quien-gestiona-la-estructura.md) | Si existe la entidad Zona y quién gestiona zonas y edificios | Propuesta |

## Reglas

| Regla | Detalle |
|-------|---------|
| Una decisión por archivo | Si un archivo trata dos decisiones, se divide en dos ADR |
| Nombre del archivo | `NNNN-titulo-en-minusculas-con-guiones.md`, con el número siguiente del índice |
| Numeración | Los números son correlativos y no se reutilizan, aunque un ADR quede rechazado o reemplazado |
| Una decisión aceptada no se reescribe | Si la decisión cambia, se escribe un ADR nuevo que la reemplaza. En el ADR anterior solo cambia el estado |
| Breve | Una o dos pantallas. Si necesita más, probablemente son dos decisiones |
| Escrito como decisión | La sección "Decisión" empieza con "Se decide…" y dice qué se hace, no qué se podría hacer |
| Consecuencias completas | Se registran las positivas y las negativas. Una decisión sin costos casi nunca es real |
| Autoexplicativo | Se entiende leyendo solo el ADR. El contexto explica todo lo necesario para entender la decisión |
| Sin enlaces a otros archivos | No enlaza documentos ni código fuera de esta carpeta, para que mover o editar esos archivos no deje referencias rotas. Puede mencionar otro ADR por su número, por ejemplo "ADR 0001" |
| Autor | La tabla de encabezado incluye **Autor**: quién redactó el ADR. Si la decisión la toma otra persona, se registra en la sección "Decisión" |
| Sin comparaciones con otros frameworks | Los conceptos se explican en sus propios términos, sin equivalencias con otras tecnologías |

## Estados

| Estado | Significado |
|--------|-------------|
| Propuesta | Está en discusión. Todavía no se aplica |
| Aceptada | Se aplica. El código tiene que respetarla |
| Rechazada | Se evaluó y no se aplica. Se conserva para no repetir la discusión sin información nueva |
| Reemplazada por NNNN | Dejó de aplicarse. El ADR indicado explica qué la reemplaza |

## Cómo agregar un ADR

1. Copiar la plantilla de abajo en un archivo nuevo con el número siguiente.
2. Completar todas las secciones. Si una sección todavía no se puede completar, indicar qué falta y cuándo se completa.
3. Agregar la fila al índice.
4. Si reemplaza a otro ADR, cambiar el estado del anterior a "Reemplazada por NNNN" y agregar el enlace.

## Plantilla

```markdown
# NNNN. Título de la decisión

| | |
|---|---|
| **Estado** | Propuesta / Aceptada / Rechazada / Reemplazada por NNNN |
| **Fecha** | AAAA-MM-DD |
| **Afecta** | Partes del sistema que toca |
| **Autor** | Quién crea el ADR |

## Contexto

Qué problema o necesidad obliga a decidir. Hechos y restricciones, sin opinar todavía.

## Opciones consideradas

| Opción | Qué implica |
|--------|-------------|
| Opción A | … |
| Opción B | … |

## Decisión

Se decide … porque …

## Consecuencias

**Positivas**

- …

**Negativas**

- …

## Implementación

Dónde y cómo se aplica en el código.
```

## Referencias

- Michael Nygard, [Documenting Architecture Decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) (2011): el formato original de los ADR.
- [adr.github.io](https://adr.github.io/): plantillas y herramientas para trabajar con ADR.
