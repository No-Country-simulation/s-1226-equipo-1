# Ediflow --- backlog inicial de Issues para el MVP

> Propuesta para crear en GitHub después de que la PM valide el alcance.
> Los títulos incluyen sprint y prioridad para facilitar la
> organización. No asignar responsables hasta revisar disponibilidad y
> trabajo ya realizado. Las dependencias indican el orden recomendado.

## Sprint 1 --- base y cimientos

### Issue 1 --- \[P0\] Acordar y consolidar la arquitectura base (PR #3, #5 y #6)

**Objetivo:** definir una única base técnica integrada antes de repartir
tareas dependientes de rutas, estructura o configuración.

**Contexto** - PR #3 propone reorganizar el proyecto como monorepo con
`apps/api`, React y PostgreSQL. - PR #5 propone una prueba de contrato
OpenAPI/tipos generados y describe `backend/` + `frontend/`. - PR #6
documenta el stack y señala SQLite como desarrollo actual y
PostgreSQL/Neon como migración pendiente.

**Tareas** - \[ \] Revisar los cambios y dependencias de los tres PR. -
\[ \] Acordar la estructura oficial del repositorio. - \[ \] Decidir si
se adopta OpenAPI + generación de tipos del PR #5. - \[ \] Definir la
estrategia de base de datos local y remota. - \[ \] Documentar qué PR se
integra, adapta o cierra.

**Aceptación** - Decisión explícita comunicada por el equipo. - Una
única guía para ejecutar frontend y backend. - No quedan estructuras
incompatibles como instrucciones vigentes.

**Dependencias:** ninguna. Resolver antes de tareas dependientes de
rutas/configuración.

### Issue 2 --- \[P0\] Cerrar alcance del MVP, DER y matriz de permisos

**Objetivo:** convertir los diseños UX/UI y el análisis funcional en
reglas implementables.

**Alcance mínimo propuesto:** autenticación e invitación/activación,
perfiles y autorizaciones, Zona → Edificio → Unidad, registro de
entrada/salida de visitas e historial.

**Tareas** - \[ \] Validar DER y cardinalidades. - \[ \] Confirmar
perfiles: Super Admin, Administrador, Residente, Mantenimiento y
Seguridad. - \[ \] Confirmar si Super Admin y Dueño son el mismo perfil
y cómo se crea la cuenta inicial. - \[ \] Definir matriz de permisos por
perfil. - \[ \] Definir alcance de datos por Zona, Edificio y Unidad. -
\[ \] Confirmar si paquetes, áreas comunes y mudanzas entran en esta
entrega o quedan fuera. - \[ \] Definir campos mínimos del registro de
visita.

**Aceptación** - DER revisado y aprobado. - Matriz de permisos clara. -
Funcionalidades incluidas y excluidas del MVP documentadas.

**Dependencias:** ninguna; cerrar antes de implementar modelos y
permisos.

### Issue 3 --- \[P1\] Configurar PostgreSQL y migraciones para el entorno acordado

**Objetivo:** dejar la base reproducible para todo el equipo.

**Tareas** - \[ \] Confirmar PostgreSQL local y Neon remoto. - \[ \]
Configurar conexión mediante variables de entorno. - \[ \] Mantener
secretos fuera del repositorio. - \[ \] Definir creación y ejecución de
migraciones. - \[ \] Documentar inicialización local y datos mínimos. -
\[ \] Verificar que un clon limpio pueda levantar la base.

**Aceptación** - Configuración reproducible y documentada. - Migraciones
aplicables en una base vacía. - No se suben credenciales reales.

**Dependencias:** Issue 1.

### Issue 4 --- \[P1\] Implementar modelos del dominio: Zona, Edificio, Unidad y asignaciones

**Objetivo:** implementar la estructura organizativa según el DER
aprobado.

**Tareas** - \[ \] Implementar Zona → Edificio → Unidad. - \[ \]
Implementar relaciones de usuario con perfiles y asignaciones. - \[ \]
Crear migraciones. - \[ \] Añadir validaciones de integridad. - \[ \]
Exponer consultas API mínimas para la estructura autorizada.

**Aceptación** - Modelos coinciden con DER aprobado. - Migraciones
aplicables desde una base limpia. - La API devuelve solo la estructura
que el usuario puede consultar.

**Dependencias:** Issues 1, 2 y 3.

## Sprint 2 --- identidad y permisos

### Issue 5 --- \[P0\] Implementar autenticación y ciclo de invitación/activación

**Objetivo:** completar el flujo desde la invitación hasta el primer
inicio de sesión.

**Flujo:** usuario autorizado crea invitación → destinatario recibe
enlace → valida token → completa registro → cuenta se activa → inicia
sesión.

**Tareas** - \[ \] Definir mecanismo de autenticación según arquitectura
aprobada. - \[ \] Implementar inicio y cierre de sesión. - \[ \]
Implementar creación de invitaciones para perfiles permitidos. - \[ \]
Implementar token seguro, expiración y uso único. - \[ \] Implementar
validación y activación. - \[ \] Manejar invitaciones vencidas,
inválidas o ya utilizadas. - \[ \] Documentar endpoints y errores.

**Aceptación** - Invitación válida activa una cuenta una sola vez. -
Invitaciones inválidas o vencidas no permiten registrarse. - Cuenta
activada inicia sesión. - El sistema devuelve identidad y perfil.

**Dependencias:** Issues 2 y 4.

### Issue 6 --- \[P0\] Aplicar autorización por perfil y alcance organizativo

**Objetivo:** asegurar que el backend aplique las reglas de acceso
acordadas.

**Tareas** - \[ \] Implementar permisos por perfil según matriz
aprobada. - \[ \] Restringir consultas y operaciones por Zona, Edificio
y Unidad asignados. - \[ \] Proteger endpoints, no solo elementos de
navegación. - \[ \] Impedir cambios de perfil/asignaciones sin
autorización. - \[ \] Definir respuestas para acceso denegado.

**Aceptación** - Cada endpoint protegido valida identidad, perfil y
alcance. - Un usuario no accede a datos fuera de sus asignaciones. - La
seguridad se aplica en backend.

**Dependencias:** Issues 2, 4 y 5.

## Sprint 3 --- bitácora e integración

### Issue 7 --- \[P0\] Implementar bitácora de visitas: entrada y salida

**Objetivo:** entregar el primer proceso operativo completo del MVP.

**Tareas** - \[ \] Implementar modelo de visita/acceso según DER. - \[
\] Registrar entrada con fecha/hora y responsable. - \[ \] Registrar
salida y evitar cierres duplicados o fechas inconsistentes. - \[ \]
Relacionar visita con edificio y unidad cuando corresponda. - \[ \]
Aplicar permisos por perfil y alcance. - \[ \] Exponer endpoints de
creación, salida y detalle.

**Aceptación** - Usuario autorizado registra entrada y salida. - El
registro conserva quién realizó cada acción y cuándo. - Usuarios no
autorizados no pueden crear ni modificar registros.

**Dependencias:** Issues 4, 5 y 6.

### Issue 8 --- \[P1\] Consultar historial de visitas y conectar el flujo en frontend

**Objetivo:** consultar la bitácora desde la interfaz con datos reales.

**Tareas** - \[ \] Implementar listado y detalle de visitas. - \[ \]
Añadir filtros acordados: fecha, edificio, unidad y responsable. - \[ \]
Añadir paginación si el volumen lo requiere. - \[ \] Documentar el
contrato API. - \[ \] Conectar formulario y vista de historial del
frontend. - \[ \] Manejar estados de carga, vacío y error. - \[ \]
Preparar recorrido demostrable de extremo a extremo.

**Aceptación** - El usuario registra una visita desde la UI. - Consulta
el registro y la salida cuando se completa. - Filtros y permisos se
respetan. - El flujo principal usa datos reales del backend.

**Dependencias:** Issues 5, 6 y 7.

------------------------------------------------------------------------

## Reglas comunes para los ocho Issues

-   Una rama por Issue y un PR por tarea.
-   El PR incluye resumen, criterios de aceptación y referencia
    `Closes #N`.
-   Otra persona revisa el PR antes del merge.
-   No trabajar en paralelo sobre una base arquitectónica aún no
    acordada.
-   Si el equipo ya tiene trabajo equivalente en curso, actualizar este
    backlog en lugar de duplicarlo.
-   Los Issues no están asignados: la PM debe repartirlos considerando
    capacidad y avances existentes.

## Distribución temporal orientativa

  -----------------------------------------------------------------------
  Semana                  Sprint                  Entrega
  ----------------------- ----------------------- -----------------------
  Semana 2                Sprint 1                Arquitectura acordada,
                                                  DER/permisos cerrados,
                                                  base y modelos
                                                  iniciales

  Semana 3                Sprint 2                Invitación, activación,
                                                  login y autorización
                                                  por perfil/alcance

  Semana 4                Sprint 3                Bitácora de visitas,
                                                  historial y flujo
                                                  integrado
                                                  frontend-backend
  -----------------------------------------------------------------------
