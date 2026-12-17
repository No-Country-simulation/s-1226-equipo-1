# Historias de usuario del PRD — versión corregida

| | |
|---|---|
| **Estado** | Documento de trabajo en construcción; se actualiza a medida que se decide cada corrección |
| **Fecha** | 2026-12-16 |
| **Fuente original** | `docs/PRD_Ediflow_NoCountry.md` (transcripción del PRD de la PM, sin correcciones) |
| **Contradicciones registradas** | `docs/contradicciones-prd.md` |

Este archivo reproduce las historias de usuario HU-01 a HU-10 del PRD **ya corregidas** con las decisiones que se van tomando en el análisis. Debajo de cada historia se indica la diferencia contra el original en forma acotada y su estado.

## Correcciones generales aplicadas

| ID | Corrección | Alcance |
|---|---|---|
| G-01 | **Finanzas fuera del MVP.** La Sec. 2 del PRD enuncia la transparencia financiera como objetivo del MVP y la Sec. 7 le asigna entregas; por decisión de reunión es un objetivo general del producto (Fase 2), no del MVP. Ninguna HU del PRD trata de finanzas. | Todo el documento (ver C-01 en `docs/contradicciones-prd.md`) |
| G-02 | **Super Admin diferido.** La definición funcional del Super Admin queda pendiente para después; el foco actual es el Administrador. | HU-02 (la única HU que nombra al Super Admin) |
| G-03 | **El Administrador puede hacer todo lo que hace Seguridad en la bitácora:** registrar y editar visitas, paquetes y uso de áreas comunes/mudanzas, dentro de su alcance asignado. | HU-04, HU-05, HU-06 (decisión del 2026-12-16) |

---

## Módulo 1 — Autenticación y Permisos

### HU-01 — Inicio de sesión

**Historia:** Como usuario registrado, quiero iniciar sesión con mi correo y contraseña, para acceder a la vista correspondiente a mi rol.

**Criterios de aceptación:**

- Validación de formato de correo electrónico.
- Mensaje genérico ante credenciales inválidas (sin revelar qué dato falló).
- Redirección automática según el rol asignado.

**Diferencia con el PRD original:** ninguna de fondo. La definición del Super Admin está diferida (G-02) y no altera esta historia.

**Estado:** sin corrección aplicada.

### HU-02 — Registro de usuarios

**Historia (corregida):** Como Administrador, quiero registrar nuevos usuarios, asignarles un rol y enviarles una invitación por correo electrónico, para que puedan completar su registro y acceder al sistema según los permisos correspondientes.

**Criterios de aceptación:**

- Validación de campos obligatorios y formato de correo electrónico.
- Validación de correos electrónicos duplicados.
- Asignación de roles según los permisos del usuario que realiza el registro.
- Envío automático de un correo de invitación con un enlace de activación.
- Creación de contraseña por parte del usuario invitado.
- Activación de la cuenta al completar exitosamente el registro.
- Mensaje de confirmación y redirección al dashboard.

**Diferencia con el PRD original:** el actor "Superadministrador o Administrador" queda solo en Administrador, porque el Super Admin está diferido (G-02). Sigue pendiente definir qué roles puede asignar el Administrador: el criterio "según los permisos del usuario que realiza el registro" no enumera los roles permitidos (ver C-02/C-04).

**Estado:** corregida parcialmente; límite de roles asignables pendiente de decisión.

### HU-03 — Recuperación de contraseña

**Historia:** Como usuario, quiero restablecer mi contraseña mediante correo electrónico, para recuperar el acceso si la olvido.

**Criterios de aceptación:**

- Envío de enlace o código temporal de restablecimiento al correo registrado.
- Validación de contraseña nueva con un mínimo de 8 caracteres.

**Diferencia con el PRD original:** ninguna.

**Estado:** sin corrección aplicada.

---

## Módulo 2 — Bitácoras de Portería

### HU-04 — Registro de entradas y salidas de visitas

**Historia (corregida):** Como Seguridad/Recepción o Administrador, quiero registrar la entrada y salida de visitantes asociándolos a una unidad, para llevar control de acceso.

**Criterios de aceptación:**

- Campos obligatorios: nombre del visitante, documento de identidad, unidad destino y hora de entrada automática.
- Botón de acción rápida para registrar la hora de salida.

**Diferencia con el PRD original:** se suma el Administrador como actor con capacidad de registrar y editar, igual que Seguridad (G-03). El original solo asignaba el registro a Seguridad/Recepción.

**Estado:** corregida.

### HU-05 — Recepción y retiro de paquetes

**Historia (corregida):** Como Seguridad/Recepción o Administrador, quiero registrar paquetes recibidos y marcar su entrega, para evitar extravíos.

**Criterios de aceptación:**

- Registro de unidad destinataria, descripción breve (ej. caja, sobre) y fecha/hora de recepción.
- Cambio de estado a "Retirado" registrando fecha, hora y nombre de quien recibe.

**Diferencia con el PRD original:** se suma el Administrador como actor con capacidad de registrar y editar, igual que Seguridad (G-03).

**Estado:** corregida.

### HU-06 — Uso de áreas comunes y mudanzas

**Historia (corregida):** Como Seguridad/Recepción o Administrador, quiero registrar mudanzas y uso de áreas comunes, para controlar la ocupación del edificio.

**Criterios de aceptación:**

- Selección de tipo de evento (mudanza o área común), unidad responsable, fecha y rango de horas.
- Campo de observaciones para anotar novedades o estado de entrega.

**Diferencia con el PRD original:** se suma el Administrador como actor con capacidad de registrar y editar, igual que Seguridad (G-03).

**Estado:** corregida.

### HU-07 — Consulta de historial de bitácoras

**Historia:** Como Administrador, quiero filtrar el historial de bitácoras, para auditar eventos pasados.

**Criterios de aceptación:**

- Listado cronológico de todos los registros (visitas, paquetes, áreas comunes).
- Filtros por rango de fechas, número de unidad y usuario responsable del registro.

**Diferencia con el PRD original:** ninguna en el texto de la historia. La capacidad del Administrador de registrar y editar bitácora se asentó en HU-04 a HU-06 (G-03); esta HU conserva solo la consulta/auditoría.

**Estado:** sin corrección aplicada en el texto; permisos cruzados con HU-04 a HU-06.

---

## Módulo 3 — Tickets de Mantenimiento

### HU-08 — Reportar una incidencia

**Historia:** Como Residente o Conserje, quiero crear un ticket describiendo una falla, para solicitar su reparación.

**Criterios de aceptación:**

- Campos: título, descripción, ubicación (unidad o área común) y carga opcional de fotografía.
- Al crearse, el ticket queda en estado "Abierto".

**Diferencia con el PRD original:** ninguna todavía. Queda pendiente resolver quién es "Conserje": no es un rol definido en la Sec. 3 del PRD (ver C-06). Hasta resolverlo, el actor válido de esta historia está incompleto.

**Estado:** pendiente de definición de actor (C-06).

### HU-09 — Asignar responsable al ticket

**Historia:** Como Administrador, quiero asignar un técnico o proveedor a un ticket abierto, para gestionar su resolución.

**Criterios de aceptación:**

- Cambio de estado de "Abierto" a "En progreso".
- Campo para registrar el nombre del responsable asignado y añadir notas internas.

**Diferencia con el PRD original:** ninguna todavía. Queda pendiente la contradicción con la Sec. 3: si el Personal de Mantenimiento "a partir de la segunda entrega" actualiza tickets asignados, hay que definir quién mueve cada estado (ver C-05).

**Estado:** pendiente de definición de flujo por actor (C-05).

### HU-10 — Registrar solución y cerrar ticket

**Historia:** Como Administrador, quiero documentar la solución aplicada y cerrar el ticket, para finalizar el reporte.

**Criterios de aceptación:**

- Obligatoriedad de escribir un comentario de cierre/solución para pasar a estado "Cerrado".
- Visibilidad del historial de cambios y solución final para el usuario que reportó.

**Diferencia con el PRD original:** ninguna todavía. Misma pendiente que HU-09: quién documenta la solución y quién cierra cuando interviene un técnico asignado (ver C-05).

**Estado:** pendiente de definición de flujo por actor (C-05).
