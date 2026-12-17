# Contradicciones del PRD de Ediflow — registro para consulta con el equipo

| | |
|---|---|
| **Estado** | Borrador para consulta con el equipo y la PM |
| **Fecha** | 2026-12-16 |
| **Fuente** | PRD_Ediflow_NoCountry.docx (Karen González, PM) — cruzado contra la documentación y los ADR del repositorio |
| **Uso** | Este archivo no modifica ninguna issue de GitHub. Registra las contradicciones detectadas, las decisiones ya tomadas y las preguntas pendientes, para resolverlas con el equipo antes de reescribir las issues una por una. |

## Resumen

| ID | Tema | Estado |
|---|---|---|
| C-01 | Finanzas: ¿adentro o afuera del MVP? | **Decidido: fuera del MVP.** Falta que la PM corrija el PRD. |
| C-02 | Super Admin, "Dueño" y Administrador | **Decisión funcional tomada; definición del Super Admin diferida.** El análisis actual se centra en el Administrador. Falta oficializar el nombre del perfil superior y cómo se crea su primera cuenta. |
| C-03 | La "Zona" no aparece en el PRD | **Decidido en el repo (ADR 0009).** Falta reflejarlo en el PRD. |
| C-04 | Matriz de permisos no definida | Pendiente de aprobación por el equipo; el mecanismo ya está decidido (ADR 0008). **Decisión parcial:** el Administrador registra y edita la bitácora como Seguridad. |
| C-05 | Rol Mantenimiento vs. HU-09/HU-10 | Pendiente de consulta. |
| C-06 | "Conserje" en HU-08 no es un rol definido | Pendiente de consulta. |
| C-07 | DER: prerrequisito vs. construcción progresiva | **Aclarado: el DER se construye progresivamente.** Falta definir el mínimo por incremento. |
| C-08 | Cronograma (Sec. 7) contradice al alcance (Sec. 4.2) | Pendiente de corrección junto con C-01. |

---

## C-01 — Finanzas en el MVP

**Lo que dice el PRD:**

- Sec. 2 ("Objetivos y Métricas de Éxito del MVP"): *"Transparencia financiera: Permitir que un residente consulte su estado de cuenta actualizado y el balance general del edificio sin intervención manual."*
- Sec. 7 (cronograma): Diseñador UX/UI 2 entrega pantallas de "Tickets y Finanzas" el 21/12/2026 y el Full Stack 3 desarrolla "Módulo de Finanzas" el 02/01/2027.
- Sec. 4.2 ("Fuera de alcance — Fase 2"): las finanzas quedan fuera: cuotas por unidad, gastos, fondo de reserva y estados de cuenta.

**Decisión (hablada en reunión):** Finanzas **queda fuera del MVP**. La Sec. 2 redacta mal: la transparencia financiera es un objetivo *general* del producto, pero por error lo enuncia como objetivo del MVP. La Sec. 4.2 es la redacción correcta.

**Evidencia en el repositorio (ya está bien, no requiere cambios):**

- `docs/Especificación técnica.md:15` y `docs/Especificación técnica.md:213-219`: finanzas fuera del alcance de esta etapa.
- `docs/Backlog del MVP.md:27`, `docs/Backlog del MVP.md:60-67`: finanzas "fuera de la prioridad de esta entrega".
- `docs/alcance-tecnico-mvp.md:27`, `docs/alcance-tecnico-mvp.md:62`: misma definición.
- `docs/revision-ux-ui.md:17` y `docs/revision-ux-ui.md:74`: "Finanzas queda fuera de la primera etapa"; en la tabla de módulos figura como "Segunda fase".

**Búsqueda realizada:** se buscaron las menciones a finanzas, cuotas, estados de cuenta y fondo de reserva en toda la documentación del repositorio. Ningún documento del repo ubica Finanzas dentro del MVP.

**Corrección a pedir a la PM en el PRD:**

1. Sec. 2: reformular el tercer objetivo como objetivo general del producto (Fase 2), no como métrica del MVP.
2. Sec. 7: retirar "y Finanzas" del entregable del Diseñador UX/UI 2 y retirar/reubicar la fila del Full Stack 3 (02/01/2027) en el cronograma del MVP.

**Impacto:** no se crean issues de Finanzas para el MVP. La fila del cronograma se libera o se reasigna a integración/pruebas.

---

## C-02 — Super Admin, "Dueño" y Administrador

**Lo que dice el PRD (Sec. 3):**

- Super Administrador: *"Tiene acceso a todas las funcionalidades de la plataforma. Administra los edificios, usuarios, roles y permisos a nivel general del sistema."*
- Administrador: **la misma descripción, palabra por palabra** (error de copiado del PRD).
- Residente: *"Propietario / Inquilino"* — el "dueño" como persona ya está absorbido por el rol Residente.

La documentación previa del repo dejaba abierta la pregunta "¿Super Admin y Dueño son el mismo perfil?" (`docs/Especificación técnica.md:69-75`, `docs/Especificación técnica.md:225`, `docs/Backlog del MVP.md:87-90`).

**Decisión funcional (tomada en la conversación de análisis):** da lo mismo si al perfil superior se lo llama Super Admin o Dueño; lo que importa es la función: es quien **administra al Administrador** y tiene **las mismas funciones del Administrador más adicionales**. Es decir, la relación es de jerarquía entre dos roles distintos, no una equivalencia con el propietario de una unidad.

**Alcance de la discusión actual (2026-12-16):** la definición funcional del Super Admin queda **pendiente para después**. De momento el análisis se centra en el **Administrador**; todo lo referido al Super Admin en este registro (incluida la columna correspondiente en el borrador de C-04) es provisional y no bloquea el trabajo sobre el Administrador.

**Pendiente de consulta con el equipo:**

1. Nombre oficial del perfil superior en el sistema (Super Admin vs. Dueño) y en la pantalla de login.
2. Funciones concretas que diferencian al Super Admin del Administrador más allá de "administrar administradores" (la descripción de la Sec. 3 hay que reescribirla para el Administrador).
3. Cómo se crea la **primera** cuenta Super Admin (HU-02 presupone que ya existe una).
4. Coherencia con el ADR 0008 (`docs/decisiones-adr/0008-rol-en-el-usuario-y-permisos-por-rol-en-codigo.md:27`): cuando exista, el Super Admin será un valor más del campo `role`, no el `is_superuser` técnico de Django.

**Impacto:** issues #9, #12, #13 y #27; ADR 0003 (permisos editables por el Super Admin) y ADR 0008.

---

## C-03 — La "Zona" no aparece en el PRD (decisión D3)

**Explicación simple de D3 — alcance organizativo:** es decidir *qué datos puede ver cada usuario*. No es lo mismo "qué puede hacer" (eso es D4/C-04) que "sobre qué edificios/unidades puede hacerlo". Ejemplo: dos administradores con los mismos permisos, uno asignado al Edificio A y otro al Edificio B: cada uno solo debe ver los registros de su edificio.

**Lo que dice el PRD:** jamás menciona la entidad Zona. El Módulo 1 (Sec. 4.1) habla de *"control de acceso por rol y edificio"*, y las HU usan "unidad" solo como destino de una visita o ubicación de un ticket.

**Lo que ya decidió el repositorio (ADR 0009, aceptada el 2026-12-16):**

- La Zona **existe y es visible** en la operación, con pantalla propia (`docs/decisiones-adr/0009-zona-y-quien-gestiona-la-estructura.md:65-72`).
- Tanto el Administrador como el Super Admin gestionan el CRUD de zonas, edificios y unidades, controlado por **permisos asignados** (`manage_zones`, `manage_buildings`, `manage_units`), no por rol.
- La diferenciación real entre usuarios queda en el **alcance de datos**: qué zonas/edificios/unidades tiene asignadas cada uno.
- La jerarquía técnica Zona → Edificio → Unidad ya existe en el código (app `structure`, ADR 0001 y 0002), y en los documentos de alcance (`docs/Backlog del MVP.md:39`, `docs/Especificación técnica.md:195-203`).

**Pregunta para la PM:** reflejar la entidad Zona y la jerarquía Zona → Edificio → Unidad en el PRD (en especial en la Sec. 4.1, Módulo 1), o confirmar explícitamente que el PRD simplifica a "rol y edificio" para el MVP aunque el repo ya modela Zona.

**Impacto:** issues #9, #11, #13 y #24; ADR 0001, 0002 y 0009.

---

## C-04 — Matriz de permisos no definida (decisión D4)

**Explicación simple de D4 — matriz de permisos:** es la tabla que dice, para cada rol, qué acciones puede realizar. Ejemplo: "Seguridad puede registrar entradas y salidas, pero no puede cerrar tickets; el Administrador sí". D3 define *sobre qué datos* actúa cada quien; D4 define *qué acciones* puede hacer.

**Lo que dice el PRD:** no incluye ninguna matriz. Los permisos se van infiriendo actor por actor en cada HU (Seguridad registra en HU-04/05/06; el Administrador filtra el historial en HU-07, asigna en HU-09 y cierra en HU-10; el Residente reporta en HU-08).

**Lo que ya decidió el repositorio (mecanismo, no contenido):** el ADR 0008 definió que cada usuario tiene un solo rol, que la relación rol → permisos vive en un único mapa en código (`ROLE_PERMISSIONS`) y que las vistas consultan permisos concretos, nunca roles (`docs/decisiones-adr/0008-rol-en-el-usuario-y-permisos-por-rol-en-codigo.md:23-27`, `docs/decisiones-adr/0008-rol-en-el-usuario-y-permisos-por-rol-en-codigo.md:41-48`). El filtrado por alcance (D3) se implementa aparte, en las vistas (issue #13).

**Decisión parcial (2026-12-16):** el Administrador **sí puede hacer todo lo que hace Seguridad en la bitácora**: registrar y editar visitas, paquetes y uso de áreas comunes/mudanzas, dentro de su alcance asignado. El resto de la matriz sigue pendiente de aprobación por el equipo. Borrador derivado de las HU del PRD:

| Acción | Super Admin | Administrador | Seguridad/Recepción | Residente | Mantenimiento |
|---|---|---|---|---|---|
| Gestionar usuarios, roles y permisos | Sí | Según permiso | No | No | No |
| Gestionar estructura (zonas, edificios, unidades) | Sí, por permiso | Sí, por permiso | No | No | No |
| Registrar y editar entrada/salida de visitas | — | Sí | Sí | No | No |
| Registrar y editar paquetes y retiro | — | Sí | Sí | No | No |
| Registrar y editar uso de áreas comunes/mudanzas | — | Sí | Sí | No | No |
| Consultar historial de bitácoras | Sí | Sí | Según alcance | No | No |
| Reportar un ticket | — | — | — | Sí | — |
| Asignar responsable al ticket | — | Sí | No | No | No |
| Actualizar un ticket asignado | — | Sí | No | No | ¿Desde la segunda entrega? (ver C-05) |
| Cerrar un ticket con solución | — | Sí | No | No | ¿Quién documenta la solución? (ver C-05) |

**Impacto:** issues #9 y #13; implementación del mapa del ADR 0008.

---

## C-05 — Rol Mantenimiento vs. HU-09/HU-10

**Lo que dice el PRD:**

- Sec. 3: el Personal de Mantenimiento *"a partir de la segunda entrega, podrá consultar y actualizar el estado de los tickets de mantenimiento que tenga asignados"*.
- HU-09: el Administrador asigna el responsable y cambia el estado a "En progreso".
- HU-10: el Administrador documenta la solución y cierra el ticket.

**La contradicción:** si el Mantenimiento actualiza tickets asignados, ¿quién mueve el estado y quién escribe la solución: el técnico que ejecuta el trabajo o el Administrador que supervisa? ¿"Segunda entrega" significa dentro del MVP (semanas 3–5) o una fase posterior, con lo cual en el MVP el registro lo carga el Administrador?

**Pregunta para el equipo:** definir el flujo exacto del ticket con nombre de actor en cada transición (Abierto → En progreso → Cerrado) y si Mantenimiento es rol del MVP o de una segunda etapa.

**Impacto:** issues futuras de tickets (HU-08 a HU-10) y la matriz de C-04.

---

## C-06 — "Conserje" en HU-08

**Lo que dice el PRD:** HU-08 permite reportar una incidencia al *"Residente o Conserje"*, pero la Sec. 3 no define ningún rol Conserje. Los roles definidos son Super Admin, Administrador, Seguridad/Recepción, Residente y Personal de Mantenimiento.

**Pregunta para el equipo:** ¿"Conserje" es otra forma de nombrar a Seguridad/Recepción (y por tanto puede reportar tickets además de operar la bitácora), o es el Personal de Mantenimiento, o es un sexto rol?

**Impacto:** HU-08 y la matriz de C-04.

---

## C-07 — DER: prerrequisito o construcción progresiva

**Lo que dicen hoy los documentos:** la issue #9 exige tener el DER revisado y aprobado antes de implementar modelos, y los documentos de alcance piden no implementar un modelo definitivo sin resolver las relaciones esenciales (`docs/Backlog del MVP.md:129-131`). La especificación técnica ubica el diseño del DER en Draw.io (`docs/Especificación técnica.md:30`), fuera del repositorio y sin enlace en la issue #9.

**Aclaración del equipo (2026-12-16):** el DER **no está definido todavía**; se va armando **progresivamente** a medida que se implementa. No es un artefacto previo que haya que aprobar entero antes de empezar.

**Pendiente de consulta:**

1. Qué relaciones mínimas se definen antes de cada modelo (p. ej., antes de #11 hacen falta Zona/Edificio/Unidad y las asignaciones usuario–estructura).
2. Dónde vive la fuente de verdad del DER a partir de ahora (documento en el repositorio vs. Draw.io) y cómo se versiona.

**Impacto:** criterio de aceptación de #9 y dependencias de #11 y #27. La redacción actual de #9 ("DER aprobado" como requisito único) deberá ajustarse cuando se reescriba esa issue.

---

## C-08 — Cronograma vs. alcance

Atado a C-01: la Sec. 7 mantiene entregas de Finanzas dentro de las 5 semanas (UX el 21/12/2026 y Full Stack 3 el 02/01/2027) mientras la Sec. 4.2 lo declara fuera de alcance. Además, el cronograma ya quedó parcialmente vencido respecto de la fecha de esta revisión (16/12/2026): el entregable de la PM figuraba para el 14/12/2026 y el de UX 1 (Auth y Bitácoras) para el 18/12/2026.

**Pregunta para la PM:** emitir una versión corregida del cronograma alineada con la Sec. 4.2 (sin Finanzas en el MVP) y con las fechas reales restantes.

**Impacto:** planificación de sprint de todo el equipo; ninguna issue debería nacer de la fila de Finanzas del cronograma.
