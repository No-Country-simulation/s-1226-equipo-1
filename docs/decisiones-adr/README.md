# Decisiones

Registro de decisiones de producto y técnicas que necesitan una consulta con el equipo o con el cliente. Cada archivo plantea una pregunta, las opciones posibles y lo que implica cada una en el código, para decidir con información y no por intuición.

## Índice

| N.º | Decisión | Estado |
|-----|----------|--------|
| 001 | [Permisos por rol editables desde la aplicación](001-permisos-editables-por-superadmin.md) | Pendiente de consulta |

## Estados

| Estado | Significado |
|--------|-------------|
| Pendiente de consulta | Falta la respuesta del equipo o del cliente |
| Aceptada | La funcionalidad entra. Se indica en qué etapa |
| Descartada | La funcionalidad no entra. Se registra el motivo para no volver a discutirlo sin información nueva |

## Cómo agregar una decisión

1. Crear un archivo `NNN-tema.md` con el número siguiente del índice.
2. Usar la misma estructura que [001](001-permisos-editables-por-superadmin.md): pregunta, contexto, opciones, qué implica en el código, preguntas para el cliente y recomendación.
3. Agregar la fila al índice con estado "Pendiente de consulta".
4. Cuando se resuelva, completar la sección "Decisión" del archivo y actualizar el estado en el índice.
