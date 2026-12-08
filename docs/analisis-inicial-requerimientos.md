# Ediflow — análisis inicial de requerimientos funcionales

> Documento de trabajo inicial elaborado a partir de la descripción compartida del proyecto. No sustituye los requerimientos oficiales ni representa decisiones aprobadas por el equipo. Los puntos pendientes deben validarse con la Project Manager y el equipo.

## 1. Propósito del producto

Ediflow busca centralizar la gestión operativa de edificios en una fuente única de información. La solución debe facilitar la consulta y el seguimiento de las operaciones relacionadas con edificios, unidades y residentes, reduciendo la dispersión de información entre conversaciones, planillas y herramientas independientes.

## 2. Problemas identificados

- Las solicitudes e incidencias pueden comenzar por WhatsApp y continuar entre recepción, administración y mantenimiento, dificultando su trazabilidad.
- El registro y control de accesos se realiza de forma manual o fragmentada.
- La recepción de deliveries y correspondencia no cuenta con un seguimiento centralizado.
- Las reservas de espacios comunes pueden generar duplicaciones o conflictos.
- No siempre es sencillo conocer el responsable, estado, historial y resolución de una solicitud o incidencia.
- La información operativa está distribuida, lo que dificulta obtener indicadores confiables.

## 3. Objetivo funcional

Permitir que una persona autorizada seleccione un edificio y, cuando corresponda, una unidad, para consultar la información operativa relacionada y su historial sin tener que saltar entre múltiples chats, planillas o sistemas.

## 4. Áreas funcionales identificadas

Estas áreas se desprenden de la descripción inicial y deberán priorizarse y delimitarse con el equipo:

1. **Edificios y unidades:** organización de los edificios y sus unidades.
2. **Residentes:** asociación de residentes con las unidades correspondientes.
3. **Accesos y visitantes:** registro y consulta de entradas, salidas y visitantes.
4. **Deliveries y correspondencia:** registro de recepciones y seguimiento de entregas.
5. **Reservas:** consulta y gestión de reservas de espacios comunes, evitando solapamientos.
6. **Mudanzas:** registro y seguimiento de mudanzas.
7. **Incidentes:** registro, asignación, actualización de estado y resolución.
8. **Mantenimiento:** seguimiento de tareas o reportes de mantenimiento y sus responsables.
9. **Solicitudes:** recepción, clasificación, seguimiento y cierre de solicitudes.
10. **Notificaciones:** comunicación de eventos y cambios relevantes a las personas correspondientes.
11. **Historial y trazabilidad:** consulta de las acciones y cambios asociados a los procesos.

## 5. Requerimientos funcionales preliminares

| ID | Requerimiento |
| --- | --- |
| RF-01 | El sistema debe permitir identificar y seleccionar un edificio. |
| RF-02 | El sistema debe permitir consultar las unidades asociadas a un edificio. |
| RF-03 | El sistema debe relacionar residentes con sus unidades, según los permisos definidos. |
| RF-04 | El sistema debe permitir registrar y consultar eventos de acceso y visitantes. |
| RF-05 | El sistema debe permitir registrar la recepción y el estado de deliveries o correspondencia. |
| RF-06 | El sistema debe permitir gestionar reservas de espacios comunes y detectar conflictos de horario. |
| RF-07 | El sistema debe permitir registrar y dar seguimiento a mudanzas. |
| RF-08 | El sistema debe permitir registrar incidentes, asignar responsables y actualizar su estado. |
| RF-09 | El sistema debe permitir registrar solicitudes y consultar su seguimiento y resolución. |
| RF-10 | El sistema debe permitir dar seguimiento a tareas de mantenimiento. |
| RF-11 | El sistema debe conservar un historial consultable de acciones y cambios relevantes. |
| RF-12 | El sistema debe ofrecer indicadores operativos sobre las áreas que se definan como prioritarias. |
| RF-13 | El sistema debe contemplar notificaciones relacionadas con eventos y cambios relevantes. |

## 6. Trazabilidad e información relacionada

Como modelo conceptual inicial, la información podría organizarse alrededor de estas relaciones:

- Edificio → Unidades.
- Unidad → Residentes.
- Edificio y/o unidad → Accesos, deliveries, reservas y mudanzas.
- Incidentes y solicitudes → Responsable, estado, fechas, comentarios y resolución.
- Mantenimiento → Tareas, responsables y estado.
- Procesos operativos → Historial de acciones y notificaciones.

Estas relaciones son una guía para el análisis; no constituyen todavía un modelo de base de datos aprobado.

## 7. Indicadores mencionados

Se identifican como posibles áreas de medición:

- Accesos y visitantes.
- Deliveries y correspondencia recibida.
- Reservas de espacios comunes.
- Mudanzas.
- Incidentes.
- Actividades de mantenimiento.
- Solicitudes recibidas, pendientes y resueltas.

La definición de métricas, fórmulas, filtros y periodos de consulta queda pendiente de validación.

## 8. Criterio de éxito inicial

Una persona autorizada puede seleccionar un edificio y una unidad, consultar la información operativa que le corresponde y revisar el historial relevante desde un único lugar, sin depender de búsquedas manuales en múltiples canales.

## 9. Preguntas por validar con el equipo

1. ¿Qué tipos de usuarios y roles tendrá el sistema (por ejemplo, administración, recepción, mantenimiento y residentes)?
2. ¿Qué información puede consultar y modificar cada rol?
3. ¿Cuáles son los módulos prioritarios para el MVP?
4. ¿El sistema gestionará uno o varios edificios por organización/cliente?
5. ¿Qué datos mínimos deben registrarse en accesos, deliveries, reservas, incidentes y solicitudes?
6. ¿Qué estados y reglas de transición tendrá cada proceso?
7. ¿Qué canales de notificación se contemplan?
8. ¿Qué indicadores son indispensables para la primera versión?
9. ¿Existen requerimientos oficiales, restricciones técnicas o decisiones previas que deban incorporarse?

## 10. Próximo paso propuesto

Validar este relevamiento con la Project Manager y el equipo, incorporar la documentación oficial y, a partir de las prioridades acordadas, convertir los requerimientos seleccionados en historias de usuario con criterios de aceptación.

---

**Estado:** borrador inicial para revisión del equipo.  
**Alcance:** análisis funcional preliminar; no define arquitectura, tecnologías ni permisos definitivos.
