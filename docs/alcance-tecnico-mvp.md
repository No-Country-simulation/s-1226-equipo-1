# Ediflow --- alcance técnico del MVP

> Documento complementario a `docs/especificaciones-tecnologicas.md` y
> al análisis inicial de requerimientos inicial. Se elaboró con la
> especificación tecnológica compartida por Alex, los flujos y diagramas
> UX/UI aportados por el equipo y el estado visible de los PR. Su
> objetivo es convertir esas referencias en un orden de trabajo para las
> tres semanas restantes de la simulación.
>
> **Estado:** propuesta para revisión y aprobación del equipo. No
> reemplaza las decisiones de la Project Manager ni convierte los
> elementos pendientes en requisitos aprobados.

## 1. Objetivo de la primera entrega

Construir un MVP demostrable de Ediflow que permita:

1.  Invitar usuarios, activar sus cuentas e iniciar sesión.
2.  Reconocer el perfil y las autorizaciones asignadas.
3.  Relacionar usuarios con la estructura **Zona → Edificio → Unidad**.
4.  Registrar entradas y salidas de visitas y consultar su historial
    según los permisos.
5.  Conectar las pantallas prioritarias con una API documentada y
    persistencia de datos.

La prioridad es completar un flujo funcional de extremo a extremo.
Finanzas y otros módulos secundarios no deben desplazar este flujo.

## 2. Alcance funcional propuesto

### Incluido en el MVP prioritario

-   **Autenticación:** inicio y cierre de sesión.
-   **Invitación y activación:** un usuario autorizado invita a otro; el
    destinatario recibe un enlace/token, completa el registro y activa
    su cuenta.
-   **Perfiles y permisos:** el backend identifica el perfil y aplica
    las autorizaciones correspondientes.
-   **Estructura organizativa:** Zona → Edificio → Unidad.
-   **Accesos/visitas:** registrar entrada y salida, asociando el evento
    al edificio y, cuando corresponda, a la unidad y al usuario
    responsable.
-   **Historial:** consultar registros según los permisos y el alcance
    del usuario. Filtros mínimos a confirmar: fecha, edificio, unidad y
    responsable.

### Elementos que aparecen en los diseños y requieren confirmación

Los materiales UX/UI también muestran o mencionan paquetes/deliveries,
uso de áreas comunes, mudanzas, solicitudes, mantenimiento, proveedores,
comunicación, documentación y finanzas. El análisis inicial también
enumera estas áreas. No se debe asumir que todas forman parte de la
primera entrega.

**Propuesta:** mantener visitas/accesos e historial como primer proceso
operativo completo. La PM debe confirmar si paquetes, áreas comunes y
mudanzas entran como segundo proceso del MVP o se dejan para una fase
posterior.

### Fuera de la prioridad de esta entrega

-   Finanzas, cobros y reportes financieros.
-   Analítica avanzada y KPIs no indispensables.
-   Automatizaciones y notificaciones en tiempo real (WebSockets/SSE),
    salvo que la PM las declare imprescindibles.
-   Implementación completa de todos los módulos del dashboard de
    referencia.

## 3. Perfiles y autorización

Los diseños compartidos muestran perfiles de **Super Admin,
Administrador, Residente, Mantenimiento y Seguridad**. El flujo de
invitación menciona la creación de usuarios Administrador, Seguridad y
Residente. En el análisis previo se indicó que cada usuario tendrá un
único rol.

Reglas propuestas:

-   Cada usuario tiene **un solo perfil/rol**.
-   El backend determina qué acciones puede ejecutar ese perfil.
-   El acceso a datos también debe limitarse por Zona, Edificio o Unidad
    asignados; no basta con comprobar el rol.
-   La interfaz adapta el menú y el dashboard al perfil, pero la API
    verifica los permisos en cada operación.
-   Las operaciones relevantes conservan quién las realizó y cuándo.

**Pendiente:** confirmar si "Super Admin" y "Dueño" son el mismo perfil;
si Super Admin usa el mismo flujo de login; cómo se crea la primera
cuenta Super Admin; y definir la matriz concreta de permisos. No inferir
permisos únicamente por el nombre del rol.

## 4. Flujo principal de usuario

1.  Un usuario autorizado crea una invitación para un perfil permitido.
2.  El sistema genera un token/enlace de activación con vigencia y uso
    controlados.
3.  El destinatario abre el enlace y completa el registro.
4.  El sistema activa la cuenta y vincula perfil y asignaciones
    organizativas.
5.  El usuario inicia sesión.
6.  El backend devuelve identidad, perfil y alcance de acceso.
7.  La interfaz presenta el dashboard correspondiente.
8.  El usuario realiza únicamente las acciones permitidas.

El diseño muestra selección/identificación de perfil y redirección según
permisos. El equipo debe decidir si el usuario selecciona el perfil en
pantalla o si el backend lo determina desde su cuenta. La autorización
siempre debe provenir del backend.

## 5. Datos mínimos a definir

El DER debe reflejar, como mínimo, las entidades y relaciones
necesarias:

-   **Usuario:** identidad de acceso, estado de cuenta y perfil único.
-   **Perfil/Rol:** catálogo de perfiles y reglas de autorización.
-   **Zona.**
-   **Edificio:** relacionado con una Zona.
-   **Unidad:** relacionada con un Edificio.
-   **Asignación de acceso:** relación que define a qué
    zona/edificio/unidad puede acceder un usuario, si aplica.
-   **Invitación:** destinatario, perfil previsto, token seguro o hash,
    vencimiento, estado, creador y fechas.
-   **Registro de visita/acceso:** visitante, edificio/unidad
    relacionada cuando aplique, fecha/hora de entrada, fecha/hora de
    salida, responsable y observaciones/estado si el equipo los
    confirma.

Los nombres definitivos, cardinalidades, campos obligatorios y reglas de
borrado deben salir del DER revisado. No implementar un modelo
definitivo hasta resolver las relaciones esenciales.

## 6. Stack y estado técnico conocido

La especificación tecnológica de Alex documenta:

-   Frontend: React, TypeScript, Vite, React Router y Tailwind CSS.
-   Backend: Python 3.12, Django y Django REST Framework.
-   Dependencias backend listadas: SimpleJWT, django-filter,
    drf-spectacular, psycopg, entre otras.
-   Gestor Python: uv.
-   PostgreSQL como base objetivo y Neon como hosting previsto.
-   El documento de Alex indica SQLite como base de desarrollo actual y
    migración a PostgreSQL pendiente.

**Diferencia que debe resolverse antes de repartir implementación:** hay
PR abiertos con propuestas de arquitectura distintas. El PR #3 propone
reorganizar el proyecto como monorepo con `apps/api`, React y
PostgreSQL; el PR #5 propone una prueba de contrato OpenAPI/tipos
generados y describe la estructura `backend/` + `frontend/`; el PR #6 de
Alex documenta el stack y el estado SQLite/PostgreSQL. Estos PR no deben
tratarse como decisiones integradas hasta que el equipo acuerde cuál
será la base oficial y qué propuesta se adapta o descarta.

Antes de abrir ramas dependientes de rutas/configuración, confirmar:

1.  Qué PR/base de arquitectura se adopta (#3, #5 o una combinación
    explícita).
2.  Qué estructura de carpetas será oficial.
3.  Si PostgreSQL será obligatorio desde desarrollo local y cómo se
    configurará sin subir secretos.
4.  Si se adopta OpenAPI y generación de tipos del PR #5.

Las versiones deben consultarse en los archivos de dependencias de la
rama finalmente adoptada; no copiar versiones de documentación si el
código integrado difiere.

## 7. API: recursos y operaciones iniciales

Los nombres y rutas son orientativos; se cierran al aprobar modelos y
contrato API.

  -----------------------------------------------------------------------
  Recurso                             Operaciones mínimas
  ----------------------------------- -----------------------------------
  Sesión/autenticación                iniciar sesión, cerrar
                                      sesión/invalidar sesión y obtener
                                      usuario actual

  Invitaciones                        crear invitación, validar token y
                                      completar activación

  Usuarios                            consultar datos propios y
                                      administrar usuarios según permisos

  Estructura                          consultar zonas, edificios y
                                      unidades autorizadas

  Visitas/accesos                     registrar entrada, registrar salida
                                      y consultar detalle

  Historial                           listar registros autorizados con
                                      filtros y paginación
  -----------------------------------------------------------------------

Cada endpoint debe documentar autenticación, permisos, parámetros,
validaciones, respuestas y errores. Si el equipo adopta el PR #5,
OpenAPI será la fuente del contrato y los tipos del frontend se
generarán desde él.

## 8. Plan sugerido para las tres semanas restantes

La secuencia es una propuesta para ajustar con la PM. Conviene integrar
cambios pequeños durante la semana y no esperar al final para unir
frontend y backend.

### Sprint 1 --- cerrar base y cimientos (semana 2)

**Objetivo:** arquitectura única, modelos acordados y entorno
reproducible.

1.  Resolver PR #3, #5 y #6: aprobar, combinar o descartar
    explícitamente.
2.  Confirmar alcance del MVP, roles, permisos y DER.
3.  Integrar estructura del proyecto y configuración de base de datos
    elegida.
4.  Implementar modelos y migraciones de Zona, Edificio, Unidad,
    Usuario/Perfil, asignaciones e Invitación.
5.  Publicar contrato inicial de API y acordar consumo desde frontend.

**Resultado demostrable:** proyecto ejecutable por el equipo, base
conectada, migraciones aplicables y estructura organizativa consultable
por API.

### Sprint 2 --- identidad y permisos (semana 3)

**Objetivo:** completar el ciclo de usuario y proteger los recursos.

1.  Implementar autenticación.
2.  Implementar creación y validación de invitaciones.
3.  Implementar activación de cuenta.
4.  Aplicar autorización por perfil y alcance Zona/Edificio/Unidad.
5.  Conectar login, invitación/registro y dashboard inicial.

**Resultado demostrable:** una persona invitada activa su cuenta, inicia
sesión y accede únicamente a las opciones/datos que le corresponden.

### Sprint 3 --- primera bitácora e integración (semana 4)

**Objetivo:** entregar el primer proceso operativo completo y navegable.

1.  Implementar registro de entrada y salida de visitas.
2.  Implementar listado, detalle e historial con filtros acordados.
3.  Conectar las pantallas correspondientes del frontend.
4.  Completar documentación del contrato API y guía de ejecución.
5.  Preparar una demostración de extremo a extremo.

**Resultado demostrable:** un usuario autorizado registra una visita,
registra su salida y consulta el historial permitido desde la interfaz.

## 9. Criterios de aceptación del MVP

-   Una invitación válida permite completar el registro una sola vez y
    dentro de su vigencia.
-   Una cuenta activada puede iniciar sesión y consultar
    identidad/perfil.
-   Un usuario no puede elevar su propio rol ni modificar asignaciones
    sin autorización.
-   La API rechaza operaciones no permitidas aunque se invoquen fuera de
    la interfaz.
-   Los usuarios solo consultan datos dentro de su alcance asignado.
-   Una visita puede registrarse con entrada y luego completarse con
    salida.
-   El historial muestra registros coherentes y respeta
    filtros/permisos.
-   Frontend y backend utilizan un contrato API documentado y
    consistente.

## 10. Decisiones que deben salir de la reunión

1.  ¿Qué PR define la arquitectura base y cuál será la estructura
    oficial?
2.  ¿El MVP obligatorio se limita a visitas/accesos e historial o
    incluye paquetes, áreas comunes y mudanzas?
3.  ¿Super Admin y Dueño son el mismo perfil? ¿Cómo se crea la primera
    cuenta?
4.  ¿Cuáles son los permisos por perfil y cómo se asignan Zona, Edificio
    y Unidad?
5.  ¿Qué campos son obligatorios en el registro de visita y quién
    registra entrada/salida?
6.  ¿PostgreSQL se usará desde el entorno local? ¿Se confirma Neon para
    el entorno remoto?
7.  ¿Se adopta OpenAPI + generación de tipos del PR #5?
8.  ¿Quién será responsable de backend, frontend, UX/UI, integración y
    revisión de PR por ticket?

## 11. Forma de trabajo en GitHub

Se mantiene el flujo descrito en la especificación tecnológica:

-   Un Issue por tarea concreta.
-   Una rama por Issue.
-   Un PR por tarea.
-   PR pequeño, con resumen, criterios de aceptación y referencia al
    Issue (`Closes #N` cuando corresponda).
-   Revisión de otra persona antes del merge.
-   Integrar frecuentemente contra la rama base acordada.
-   No asignar tareas sin confirmar disponibilidad y trabajo ya
    realizado.
-   Mantener el tablero actualizado con estados claros: Backlog, Ready,
    In Progress, In Review y Done.

**Importante:** el orden de los Issues expresa dependencias técnicas, no
una asignación automática de personas. La PM debe repartirlos según
capacidad y avances existentes.
