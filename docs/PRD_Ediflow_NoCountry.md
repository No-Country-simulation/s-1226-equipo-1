<!-- Convertido desde PRD_Ediflow_NoCountry.docx el 2026-12-16. Documento fuente de la PM; las correcciones acordadas se registran en docs/contradicciones-prd.md y docs/historias-de-usuario-prd.md. -->

# DOCUMENTO DE REQUISITOS DEL PRODUCTO (PRD)

Ediflow – Plataforma de Gestión de Edificios y Propiedad Horizontal

- **Proyecto: Ediflow**
- **Equipo / Organización: No Country S-1226-equipo-1**
- **Responsable (Project Manager): Karen González**
- **Duración y Estado: 5 semanas - Necesita validación técnica.**

## 1. Resumen Ejecutivo y Problema

**Problema identificado: **La administración de edificios y conjuntos residenciales suele depender de cuadernos físicos en portería, hojas de cálculo desactualizadas y mensajes informales por WhatsApp. Esto provoca pérdida de trazabilidad en el ingreso de visitas y paquetes, falta de seguimiento en las reparaciones del edificio y poca transparencia en el cobro de cuotas y gastos comunes.

**Solución propuesta: **Ediflow es una plataforma web centralizada con acceso basado en roles que digitaliza la operación diaria de una propiedad horizontal, integrando en un solo lugar el control de portería (bitácoras), la gestión de mantenimiento (tickets) y la administración financiera básica.

## 2. Objetivos y Métricas de Éxito del MVP

Validar que el equipo puede entregar un producto funcional de extremo a extremo que resuelva los flujos críticos de un edificio sin fricciones técnicas:

**Adopción del flujo de portería: **Registrar el 100 % de entradas/salidas de visitas y paquetes en formato digital con filtros de búsqueda.

**Trazabilidad de mantenimiento: **Completar el ciclo de vida de un ticket desde su creación por un residente hasta su cierre documentado por el administrador.

**Transparencia financiera: **Permitir que un residente consulte su estado de cuenta actualizado y el balance general del edificio sin intervención manual.

## 3. Público Objetivo y Roles del Sistema

**Super Administrador (Super Admin):** Tiene acceso a todas las funcionalidades de la plataforma. Administra los edificios, usuarios, roles y permisos a nivel general del sistema.

Administrador: Super Administrador (Super Admin): Tiene acceso a todas las funcionalidades de la plataforma. Administra los edificios, usuarios, roles y permisos a nivel general del sistema.

**Seguridad / Recepción: **Permiso que se otorga al usuario encargado de cubrir la portería, permitiéndole registrar las visitas, la recepción de paquetes y el uso de las áreas comunes del edificio.

**Residente (Propietario / Inquilino): **Reporta incidencias de mantenimiento y consulta su estado de cuenta y el balance del edificio.

**Personal de Mantenimiento:** Comprende al personal de servicios recurrentes, como jardineros y técnicos. A partir de la segunda entrega, podrá consultar y actualizar el estado de los tickets de mantenimiento que tenga asignados.

## 4. Alcance del Proyecto (Validar con el equipo)

4.1 Dentro del alcance (MVP)

### Módulo 1 – Autenticación y Permisos: Registro, inicio de sesión, recuperación de contraseña y control de acceso por rol y edificio.

### Módulo 2 – Bitácoras (Portería): Registro de visitas, paquetes, uso de áreas comunes/mudanzas e historial filtrable.

### Módulo 3 – Tickets de Mantenimiento: Creación de reportes, asignación de responsable, documentación de solución y cierre.

4.2 Fuera de alcance (Fase 2 – Propuesta inicial)

Para garantizar la entrega en 5 semanas, se propone dejar fuera de esta primera versión los siguientes elementos:

Finanzas: Gestión de cuotas por unidad, registro de gastos, control de fondo de reserva y visualización de estados de cuenta.

Pasarela de pagos en línea (los pagos se registran manualmente por el administrador tras recibir transferencia o efectivo).

Notificaciones push o integración automática con WhatsApp.

Calendario de reservas autogestionado por residentes.

Generación de códigos QR dinámicos para visitantes.

## 5. Requisitos Funcionales e Historias de Usuario

### Módulo 1: Autenticación y Permisos (Prioridad: Alta)

### HU-01 | Inicio de sesión

**Historia: **Como usuario registrado, quiero iniciar sesión con mi correo y contraseña, para acceder a la vista correspondiente a mi rol.

Criterios de aceptación:

Validación de formato de correo electrónico.

Mensaje genérico ante credenciales inválidas (sin revelar qué dato falló).

Redirección automática según el rol asignado.

### HU-02 | Registro de usuarios

Historia:**** Como Superadministrador o Administrador, quiero registrar nuevos usuarios, asignarles un rol y enviarles una invitación por correo electrónico, para que puedan completar su registro y acceder al sistema según los permisos correspondientes.

Criterios de aceptación:

- Validación de campos obligatorios y formato de correo electrónico.

- Validación de correos electrónicos duplicados.

- Asignación de roles según los permisos del usuario que realiza el registro.

- Envío automático de un correo de invitación con un enlace de activación.

- Creación de contraseña por parte del usuario invitado.

- Activación de la cuenta al completar exitosamente el registro.

- Mensaje de confirmación y redirección al dashboard.

### HU-03 | Recuperación de contraseña

**Historia: **Como usuario, quiero restablecer mi contraseña mediante correo electrónico, para recuperar el acceso si la olvido.

Criterios de aceptación:

Envío de enlace o código temporal de restablecimiento al correo registrado.

Validación de contraseña nueva con un mínimo de 8 caracteres.

### Módulo 2: Bitácoras de Portería (Prioridad: Alta)

### HU-04 | Registro de entradas y salidas de visitas

**Historia: **Como Seguridad/Recepcion, quiero registrar la entrada y salida de visitantes asociándolos a una unidad, para llevar control de acceso.

Criterios de aceptación:

Campos obligatorios: nombre del visitante, documento de identidad, unidad destino y hora de entrada automática.

Botón de acción rápida para registrar la hora de salida.

### HU-05 | Recepción y retiro de paquetes

**Historia: **Como Seguridad/Recepción, quiero registrar paquetes recibidos y marcar su entrega, para evitar extravíos.

Criterios de aceptación:

Registro de unidad destinataria, descripción breve (ej. caja, sobre) y fecha/hora de recepción.

Cambio de estado a 'Retirado' registrando fecha, hora y nombre de quien recibe.

### HU-06 | Uso de áreas comunes y mudanzas

**Historia: **Como seguridad/recepción, quiero registrar mudanzas y uso de áreas comunes, para controlar la ocupación del edificio.

Criterios de aceptación:

Selección de tipo de evento (mudanza o área común), unidad responsable, fecha y rango de horas.

Campo de observaciones para anotar novedades o estado de entrega.

### HU-07 | Consulta de historial de bitácoras

**Historia: **Como Administrador, quiero filtrar el historial de bitácoras, para auditar eventos pasados.

Criterios de aceptación:

Listado cronológico de todos los registros (visitas, paquetes, áreas comunes).

Filtros por rango de fechas, número de unidad y usuario responsable del registro.

### Módulo 3: Tickets de Mantenimiento (Prioridad: Alta)

### HU-08 | Reportar una incidencia

**Historia: **Como Residente o Conserje, quiero crear un ticket describiendo una falla, para solicitar su reparación.

Criterios de aceptación:

Campos: título, descripción, ubicación (unidad o área común) y carga opcional de fotografía.

Al crearse, el ticket queda en estado 'Abierto'.

### HU-09 | Asignar responsable al ticket

**Historia: **Como Administrador, quiero asignar un técnico o proveedor a un ticket abierto, para gestionar su resolución.

Criterios de aceptación:

Cambio de estado de 'Abierto' a 'En progreso'.

Campo para registrar el nombre del responsable asignado y añadir notas internas.

### HU-10 | Registrar solución y cerrar ticket

**Historia: **Como Administrador, quiero documentar la solución aplicada y cerrar el ticket, para finalizar el reporte.

Criterios de aceptación:

Obligatoriedad de escribir un comentario de cierre/solución para pasar a estado 'Cerrado'.

Visibilidad del historial de cambios y solución final para el usuario que reportó.

## 6. Diseño y Experiencia de Usuario (UX/UI)

**Responsables: **Diseñador UX/UI 1 y Diseñador UX/UI 2.

**Entregables: **Arquitectura de información, guía de estilos (paleta de colores, tipografía, componentes) y prototipos navegables en Figma.

Enlace a Figma: https://www.figma.com/design/4a4FcwnJgpi0D3N6xEJI22/EdFlow?node-id=0-1&t=0QoZumKMZ9kLGH0I-1

## 7. Estructura del Equipo y Cronograma de Entregas

Distribución de responsabilidades y fechas límite para las 5 semanas de desarrollo (07/12/2026 al 08/01/2027):

| Responsable | Entregable / Módulo Asignado | Fecha Límite |
| --- | --- | --- |
| Project Manager | PRD aprobado, historias de usuario y tablero de gestión activo. | 14/12/2026 |
| Diseñador UX/UI 1 | Flujos y pantallas en Figma: Autenticación y Bitácoras. | 18/12/2026 |
| Diseñador UX/UI 2 | Sistema de diseño y pantallas en Figma: Tickets y Finanzas. | 21/12/2026 |
| Desarrollador Backend | Base de datos, servidor, autenticación y permisos por rol/edificio. | 23/12/2026 |
| Desarrollador Frontend | Estructura del proyecto, rutas protegidas y vistas de Login y Dashboard. | 23/12/2026 |
| Full Stack 1 | Desarrollo completo (API + UI): Módulo de Bitácoras. | 30/12/2026 |
| Full Stack 2 | Desarrollo completo (API + UI): Módulo de Tickets de Mantenimiento. | 30/12/2026 |
| Full Stack 3 | Desarrollo completo (API + UI): Módulo de Finanzas. | 02/01/2027 |
| Todo el equipo | Integración total, pruebas cruzadas, despliegue y Demo Day. | 08/01/2027 |

## 8. Dependencias y Riesgos Identificados

**Días festivos (25 de diciembre y 1 de enero): **El cronograma contempla entregas críticas los miércoles previos (23/12 y 30/12) para evitar bloqueos durante los festivos.

**Ausencia de QA dedicado: **Los desarrolladores realizarán pruebas cruzadas (peer testing) entre módulos antes de pasar una historia a 'Terminado' en el tablero.

**Contratos de API tempranos: **Backend y Full Stack deberán acordar los contratos de API (estructura de datos) durante la Semana 1 para evitar retrasos en la integración.
