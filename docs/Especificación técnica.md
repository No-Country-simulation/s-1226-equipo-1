# Ediflow — Especificación técnica
**Versión:** 0.1 — Borrador para revisión del equipo  
**Alcance:** Primera etapa del MVP

## 1. Propósito

Definir la estructura técnica inicial de Ediflow, sus componentes principales, el modelo funcional de usuarios y permisos, y los criterios necesarios para implementar la primera etapa del MVP.

La primera etapa se concentra en:
- Autenticación y administración básica de usuarios.
- Acceso controlado según rol y asignación.
- Bitácoras operativas del edificio.
- Consulta del historial de actividades.

Finanzas queda fuera del alcance de esta etapa y se considera una posible ampliación futura.

## 2. Tecnologías

| Componente | Tecnología | Estado |
|---|---|---|
| Frontend | React | Confirmado |
| Lenguaje frontend | TypeScript | Confirmado |
| Herramienta frontend | Vite | Confirmado e instalado |
| Backend | Python + Django | Confirmado por el equipo |
| Base de datos | PostgreSQL | Confirmado |
| Hosting de base de datos | Neon | Seleccionado |
| API REST | Django REST Framework | Propuesta pendiente de confirmación |
| Control de versiones | GitHub | Confirmado |
| Gestión de tareas | GitHub Projects | Confirmado |
| Diseño de DER | Draw.io | Confirmado |

## 3. Arquitectura lógica propuesta

La aplicación tendrá una arquitectura frontend-backend separada:

1. React presenta las interfaces y recoge las acciones del usuario.
2. El frontend realiza solicitudes HTTP al backend.
3. Django valida la identidad, el rol, las asignaciones y las reglas de negocio.
4. Django consulta o modifica los datos mediante el ORM.
5. PostgreSQL almacena la información.
6. El backend devuelve respuestas para actualizar la interfaz.

**Flujo general:**

React + TypeScript → API Django → ORM Django → PostgreSQL (Neon).

Django REST Framework se propone para construir la API REST. Su adopción debe quedar confirmada por el equipo.

## 4. Estructura organizativa

La jerarquía confirmada es:

**Zona → Edificio → Unidad**

Relaciones funcionales:
- Una zona puede contener varios edificios.
- Un edificio pertenece a una zona.
- Un edificio puede contener varias unidades.
- Una unidad pertenece a un edificio.

La relación de usuarios con edificios y unidades debe permitir validar el alcance de sus permisos.

## 5. Usuarios y roles

Se confirma que cada usuario tendrá un solo rol.

Los perfiles que aparecen en los materiales del proyecto son:

- Superadmin / Dueño.
- Administrador.
- Residente.
- Mantenimiento.
- Seguridad.

La equivalencia entre Superadmin y Dueño debe confirmarse antes de implementar los valores definitivos.

Regla general:
- Un usuario tiene un rol.
- El rol determina las operaciones que puede realizar.
- La asignación organizativa determina sobre qué zona, edificio o unidad puede realizarlas.
- El frontend muestra las opciones correspondientes al usuario.
- El backend valida los permisos en cada operación protegida.

No debe confiarse únicamente en ocultar botones o menús en React.

## 6. Autenticación y registro

El flujo funcional propuesto a partir de las reuniones y el diseño es:

1. El Superadmin accede al sistema.
2. Ingresa al módulo de administración de usuarios y accesos.
3. Crea una invitación indicando los datos y el rol del usuario.
4. El sistema envía un enlace de invitación.
5. El invitado abre el enlace.
6. Completa su registro y establece su contraseña.
7. El sistema valida la invitación y activa la cuenta.
8. El usuario accede al dashboard correspondiente a su rol.

Funciones previstas:
- Inicio de sesión.
- Registro mediante invitación.
- Activación de cuenta.
- Recuperación de contraseña.
- Cierre de sesión.
- Validación de permisos.

**Decisión pendiente:** el material de UX/UI menciona un inicio de sesión único excepto para Superadmin. Debe aclararse si Superadmin tendrá un mecanismo separado o si todos utilizarán el mismo formulario de acceso.

## 7. Bitácoras

La primera etapa contempla registros de:

- Entradas y salidas de visitantes.
- Recepción y retiro de paquetes.
- Uso de áreas comunes.
- Mudanzas.
- Historial por unidad, fecha y responsable.

Cada registro deberá permitir identificar, según corresponda:
- Tipo de actividad.
- Edificio y unidad relacionados.
- Fecha y hora.
- Usuario responsable.
- Información descriptiva.
- Estado, cuando aplique.

Los datos específicos de visitantes, paquetes, reservas y mudanzas deberán definirse con las reglas de negocio antes de cerrar el modelo de datos.

## 8. Seguridad y permisos

Requisitos:
- Validar la identidad del usuario en el backend.
- Validar el rol antes de permitir operaciones.
- Validar el edificio y la unidad asociados a cada operación.
- No exponer contraseñas en texto plano.
- Proteger los enlaces de invitación mediante tokens seguros y de uso limitado.
- Validar la expiración de invitaciones y recuperación de contraseña.
- Registrar las acciones relevantes para mantener trazabilidad.
- No permitir que un usuario cambie su rol por una acción del frontend.

La estrategia concreta de sesión o tokens (por ejemplo, JWT o sesiones seguras) debe definirse con el equipo. JWT aparece en el diseño, pero no se considera una decisión técnica cerrada.

## 9. Módulos de frontend

La aplicación utilizará layouts y navegación coherentes, adaptados al rol.

Vistas iniciales:
- Login.
- Registro por invitación.
- Recuperación de contraseña.
- Dashboard.
- Administración de usuarios y accesos.
- Bitácoras.
- Consulta de historial.
- Perfil y cierre de sesión.

No se implementará un selector de rol para que el usuario elija permisos. Como cada cuenta tiene un único rol, el sistema deberá identificarlo y redirigir al dashboard correspondiente.

## 10. Estados de interfaz

Las pantallas que consulten información deberán contemplar:
- Loading: indicador de carga o skeleton.
- Empty State: mensaje cuando no existen registros.
- Error: mensaje comprensible y posibilidad de reintentar.
- Success: confirmación de una operación completada.

Los listados deberán contemplar filtros y paginación cuando el volumen de información lo requiera.

## 11. API propuesta

Los siguientes endpoints son una propuesta inicial, no contratos aprobados:

| Método | Ruta propuesta | Propósito |
|---|---|---|
| POST | /api/auth/login | Iniciar sesión |
| POST | /api/auth/logout | Cerrar sesión |
| POST | /api/auth/forgot-password | Solicitar recuperación |
| POST | /api/auth/reset-password | Restablecer contraseña |
| GET | /api/auth/me | Consultar usuario autenticado |
| POST | /api/invitations | Crear invitación |
| GET | /api/invitations/validate | Validar invitación |
| POST | /api/invitations/accept | Completar registro |
| GET | /api/users | Consultar usuarios autorizados |
| PATCH | /api/users/{id} | Actualizar información permitida |
| GET | /api/bitacoras | Consultar registros |
| POST | /api/bitacoras | Crear registro |
| GET | /api/bitacoras/{id} | Consultar detalle |
| PATCH | /api/bitacoras/{id} | Actualizar registro permitido |

Las rutas definitivas, convenciones, códigos HTTP y estructuras JSON deberán acordarse entre frontend y backend.

## 12. Entidades preliminares

Entidades a considerar en el DER:

- Zona.
- Edificio.
- Unidad.
- Usuario.
- Rol.
- Invitación.
- Asignación de usuario a edificio o unidad, si las reglas lo requieren.
- Registro de bitácora.
- Visitante.
- Paquete.
- Área común.
- Registro de uso de área común.
- Mudanza.
- Historial de acciones.

Esta lista no representa todavía un modelo relacional definitivo. Algunas entidades podrían integrarse o separarse después de analizar los datos y las reglas de negocio.

## 13. Fuera del alcance de la primera etapa

- Finanzas, cuotas y cobros.
- Fondo de reserva.
- Gastos y estados de cuenta.
- Conciliación de pagos.
- Indicadores financieros.
- Funciones avanzadas de comunicación.
- Automatizaciones y notificaciones en tiempo real, salvo que se acuerde una necesidad imprescindible.

## 14. Decisiones pendientes

1. ¿Superadmin y Dueño son el mismo rol?
2. ¿Superadmin utiliza el mismo login que los demás usuarios?
3. ¿Un usuario puede tener asignaciones en varios edificios?
4. ¿Un residente puede estar asociado a más de una unidad?
5. ¿Cómo se asigna el personal de mantenimiento y seguridad?
6. ¿Qué datos específicos se requieren para cada tipo de bitácora?
7. ¿Qué registros pueden editarse y quién puede hacerlo?
8. ¿Se conservará un historial de modificaciones?
9. ¿Se utilizará Django REST Framework?
10. ¿Se utilizará JWT o autenticación mediante sesiones?
11. ¿Qué proveedor se utilizará para enviar correos?
12. ¿Qué funcionalidades exactas tendrá cada rol en el MVP?

## 15. Criterio general de finalización

La primera etapa estará funcional cuando los usuarios puedan completar el flujo de acceso autorizado, ingresar al espacio correspondiente a su rol y consultar o registrar las actividades de bitácora permitidas, manteniendo la relación con la zona, el edificio y la unidad correspondiente.