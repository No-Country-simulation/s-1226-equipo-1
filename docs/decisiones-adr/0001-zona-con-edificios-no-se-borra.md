# 0001. Una zona con edificios no se puede borrar

| | |
|---|---|
| **Estado** | Aceptada |
| **Fecha** | 2026-12-12 |
| **Afecta** | Backend: modelos Zona y Edificio, y el endpoint que borra zonas |
| **Relacionado** | [Especificación técnica, sección 4](<../Especificación técnica.md#4-estructura-organizativa>) |

## Contexto

La jerarquía del sistema es **Zona → Edificio → Unidad**. Una zona contiene varios edificios y cada edificio pertenece a una sola zona. En la base, cada edificio guarda una referencia (clave foránea) a su zona.

Cuando alguien borra una zona que todavía tiene edificios, el sistema tiene que hacer algo con esas referencias. Django obliga a elegir ese comportamiento al definir la clave foránea, así que la decisión no se puede postergar.

## Opciones consideradas

| Opción | Qué implica |
|--------|-------------|
| Borrar los edificios junto con la zona | Un solo borrado se lleva todos los edificios de la zona y lo que dependa de ellos. Un error es muy costoso |
| Dejar los edificios sin zona | Contradice la regla "un edificio pertenece a una zona" y obliga a la base a aceptar edificios sin zona |
| Impedir el borrado mientras haya edificios | Primero hay que reasignar o borrar los edificios. No se pierde nada por accidente |

## Decisión

Se decide que **una zona no se puede borrar mientras tenga edificios asociados**. Para borrarla, primero hay que mover sus edificios a otra zona o borrarlos.

## Consecuencias

**Positivas**

- Un borrado por error no se lleva los edificios ni lo que dependa de ellos.
- La regla se aplica en el modelo, así que se cumple en cualquier punto de entrada: la API, el admin de Django o la consola.
- Nunca quedan edificios sin zona.

**Negativas**

- Borrar una zona exige un paso previo: reasignar o borrar sus edificios.
- Cuando se intenta borrar una zona con edificios, Django lanza un error. La API tiene que convertirlo en una respuesta clara, no en un error 500. Se resuelve al construir el endpoint de zonas.

**Pendiente**

- La relación Edificio → Unidad plantea la misma pregunta. Se decide en un ADR propio.

## Implementación

La clave foránea de Edificio hacia Zona usa `on_delete=models.PROTECT`. Si se intenta borrar una zona que tiene edificios, Django cancela el borrado y lanza `ProtectedError`.
