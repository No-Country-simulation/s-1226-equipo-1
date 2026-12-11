# Ediflow — Revisión UX/UI y recomendaciones
**Versión:** 0.1 — Observaciones para el equipo de Diseño y Producto

## 1. Objetivo

Revisar la propuesta de experiencia de usuario y arquitectura de información de Ediflow desde las necesidades del MVP, identificando mejoras que faciliten la implementación y mantengan coherencia entre diseño, frontend y backend.

## 2. Alcance de la primera etapa

El MVP inicial se concentra en:
- Autenticación.
- Invitaciones y registro.
- Roles y permisos.
- Bitácoras operativas.
- Consulta de historial.

Finanzas queda fuera de la primera etapa y se considera una posible segunda fase.

El dashboard puede mantener una estructura visual preparada para crecer, pero no es necesario desarrollar todos sus módulos desde el inicio.

## 3. Recomendaciones sobre navegación

### 3.1 Login

Mantener un único punto de entrada para los usuarios, sujeto a confirmar la excepción de Superadmin indicada en el material de diseño.

Debe incluir:
- Correo electrónico.
- Contraseña.
- Mostrar u ocultar contraseña.
- Recuperar contraseña.
- Mensajes de validación.
- Estado de carga.
- Mensaje de error ante credenciales inválidas.

### 3.2 Selección de rol

El prototipo contempla `/select-role`.

Como se decidió que cada usuario tendrá un solo rol, recomendamos eliminar la selección manual de rol del flujo normal.

Propuesta:
1. El usuario inicia sesión.
2. El backend devuelve la identidad y el rol.
3. El frontend identifica el destino autorizado.
4. El usuario es dirigido al dashboard correspondiente.

Esto evita que una persona pueda intentar elegir un perfil con permisos diferentes.

### 3.3 Dashboard

Mantener un layout compartido:
- Sidebar.
- Topbar.
- Perfil activo.
- Notificaciones.
- Área de contenido.

El contenido del menú debe depender de los permisos reales del usuario.

Para el MVP, se recomienda priorizar:
- Inicio.
- Bitácoras.
- Historial.
- Administración de usuarios, para los perfiles autorizados.
- Mi cuenta.

Los módulos adicionales podrán incorporarse posteriormente.

## 4. Revisión de los seis módulos del dashboard de Administrador

| Módulo del diseño | Recomendación |
|---|---|
| Finanzas | Segunda fase |
| Solicitudes | Revisar alcance; no es prioridad confirmada del MVP |
| Comunicación | Funcionalidad futura o mínima si es indispensable |
| Proveedores | Fuera del MVP inicial, salvo necesidad operativa |
| Bitácoras | Prioridad de primera etapa |
| Documentación | Revisar si hay una necesidad indispensable para el lanzamiento |

Los nombres y rutas pueden conservarse en el diseño de arquitectura de información, pero no deben interpretarse como funcionalidades ya comprometidas para la primera entrega.

## 5. Recomendaciones para bitácoras

La navegación debería permitir reconocer fácilmente los tipos de registro:

- Visitantes: entradas y salidas.
- Paquetes: recepción y retiro.
- Áreas comunes: uso y responsable.
- Mudanzas: registro e historial.

Cada tipo debe tener un formulario adaptado a los datos que necesita.

Recomendaciones visuales:
- Listados con filtros visibles.
- Identificación clara del tipo de actividad.
- Fecha y hora fácilmente localizables.
- Identificación del responsable.
- Edificio y unidad relacionados.
- Detalle accesible desde cada registro.
- Confirmación antes de acciones sensibles.
- Estados visuales claros.

No se recomienda utilizar un único formulario genérico si los tipos de actividad requieren información diferente.

## 6. Indicadores y notificaciones

El diseño contempla KPIs como ingresos, solicitudes abiertas, proveedores activos y eventos de bitácora.

Para la primera etapa:
- Retirar los indicadores financieros.
- Evitar mostrar métricas sin datos reales.
- Utilizar indicadores de bitácoras solo cuando existan datos y una definición acordada.
- Priorizar notificaciones básicas relacionadas con las operaciones del MVP.

WebSockets, Server-Sent Events y polling son alternativas técnicas que deben evaluarse más adelante. No son requisitos confirmados para la primera entrega.

## 7. Estados que deben diseñarse

Todas las vistas de consulta o formulario deben contemplar:

**Loading**
- Skeleton o indicador de carga.
- Evitar que la pantalla parezca rota mientras se consulta la información.

**Empty State**
- Explicar que todavía no existen registros.
- Ofrecer una acción para crear el primer registro cuando corresponda.

**Error**
- Explicar que no se pudo completar la operación.
- Permitir reintentar cuando sea posible.
- No mostrar errores técnicos internos ni información sensible.

**Success**
- Confirmar que la acción fue completada.
- Indicar qué sucedió.
- Evitar mensajes ambiguos.

**Access Denied**
- Informar que el usuario no tiene permisos.
- No revelar información que no esté autorizado a consultar.

## 8. Filtros y consulta

Para las bitácoras se recomienda contemplar:
- Tipo de actividad.
- Fecha o rango de fechas.
- Edificio.
- Unidad.
- Responsable.

Los filtros deben mantenerse al navegar entre páginas del listado cuando sea posible.

El diseño debe prever paginación y resultados vacíos.

## 9. Jerarquía de información

La organización confirmada para los datos es:

Zona → Edificio → Unidad.

Las interfaces que permitan registrar o consultar información deben respetar esta relación.

Ejemplo de navegación:
1. Seleccionar zona, cuando el usuario tenga acceso a más de una.
2. Seleccionar edificio.
3. Seleccionar unidad cuando la operación lo requiera.
4. Consultar o registrar la actividad.

No todos los usuarios necesariamente tendrán acceso a todos los niveles. El backend determinará las opciones autorizadas.

## 10. Recomendaciones para responsive

Aunque el prototipo descrito se enfoca en desktop, conviene preparar las pantallas principales para dispositivos móviles.

Especialmente:
- Login y registro.
- Consulta de visitantes.
- Recepción y retiro de paquetes.
- Registro de actividades.
- Consulta rápida del historial.

En pantallas pequeñas, el menú lateral puede transformarse en navegación desplegable. Los formularios deben ser cómodos para interacción táctil.

## 11. Preguntas para Diseño, UX y Producto

1. ¿Superadmin y Dueño representan el mismo perfil?
2. ¿Se mantiene una excepción de login para Superadmin?
3. ¿Qué dashboard corresponde a cada uno de los cinco roles?
4. ¿Qué acciones puede realizar cada rol en las bitácoras?
5. ¿Qué datos se requieren para registrar visitantes?
6. ¿Qué datos se requieren para registrar paquetes?
7. ¿El uso de áreas comunes incluye reservas o solo registro de uso en esta etapa?
8. ¿Qué información debe registrarse para una mudanza?
9. ¿Qué indicadores se mostrarán realmente en el MVP?
10. ¿Qué notificaciones son imprescindibles para la primera entrega?
11. ¿Qué pantallas deben estar optimizadas para móvil?

## 12. Propuesta de mejora del flujo

**Flujo de acceso:**

Login → Validación de credenciales → Identificación del rol → Validación de asignaciones → Dashboard autorizado.

**Flujo de registro por invitación:**

Invitación por correo → Validación del enlace → Formulario de registro → Activación de cuenta → Inicio de sesión → Dashboard autorizado.

**Flujo de bitácora:**

Dashboard → Bitácoras → Tipo de actividad → Formulario → Validación → Guardado → Confirmación → Consulta en historial.

## 13. Conclusión

La propuesta visual proporciona una base para organizar los perfiles y módulos de Ediflow. La recomendación es conservar la visión general, pero diseñar y desarrollar primero los recorridos esenciales de autenticación y bitácoras.

El diseño debe acompañar las decisiones funcionales y técnicas del equipo, no anticipar funcionalidades que todavía no están dentro del alcance aprobado del MVP.