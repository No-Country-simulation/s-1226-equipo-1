# 0009. Si existe la entidad Zona y quién gestiona zonas y edificios

| | |
|---|---|
| **Estado** | Aceptada |
| **Fecha** | 2026-12-16 |
| **Afecta** | Backend: app `structure`, roles y permisos. Frontend: pantallas de estructura y administración |
| **Autor** | alelex10 |

## Pregunta

Dos reglas de negocio pendientes que hay que resolver con el cliente:

1. **¿La "Zona" existe como entidad del negocio o es solo una agrupación técnica?**
2. **¿Quién gestiona las zonas y los edificios: el Superadmin, el Administrador, o cada uno dentro de su alcance?** Superadmin y Administrador son dos roles distintos (ver ADR 0008).

## Contexto

El código ya tiene la jerarquía técnica **Zona → Edificio → Unidad** en la app `structure` (modelos `Zone`, `Building` y `Unit`, migraciones aplicadas). Los ADR 0001 y 0002 ya decidieron reglas técnicas sobre esa jerarquía: una zona con edificios no se puede borrar, y todo vive en una sola app. Esas decisiones técnicas siguen siendo válidas aunque la respuesta de negocio cambie.

Sobre los roles:

- El modelo `User` ya tiene los roles `admin`, `resident` y `security` (ADR 0008). El Superadmin del negocio todavía **no existe** como valor del campo `role`: está pendiente definir si es un perfil distinto del Administrador, si "Super Admin" y "Dueño" son lo mismo, y cómo se crea la primera cuenta.
- Los permisos se definen en un mapa en código por rol, y las vistas consultan permisos, nunca roles. El alcance de datos por Zona, Edificio o Unidad asignados también está pendiente de implementar.
- El backlog del MVP lista la Zona como dato mínimo ("Zona. Edificio: relacionado con una Zona. Unidad: relacionada con un Edificio") pero deja abiertas las preguntas de perfiles y matriz de permisos.

Si la Zona no existe en la operación real del cliente, el modelo técnico puede quedar como agrupación interna sin pantalla propia, o eliminarse — pero eliminarlo afecta los ADR 0001 y 0002 y el alcance de permisos ya decidido.

## Opciones

### Sobre la existencia de la Zona

| Opción | Qué implica |
|--------|-------------|
| **A: la Zona existe y es visible** | Agrupa edificios con sentido para el negocio (barrio, región, cliente, consorcio). Tiene pantalla propia y entra en la asignación de alcances de usuarios |
| B: la Zona existe solo como agrupación técnica | El modelo queda en la base, pero la operación del MVP trabaja con Edificio → Unidad. Sin pantalla de zonas ni asignación por zona |
| C: la Zona no existe | Se elimina el modelo `Zone` y `Building` cuelga directo del nivel superior. Requiere ADR nuevo que reemplace los ADR 0001 y 0002, y rehace las migraciones y el alcance de permisos |

### Sobre quién gestiona zonas y edificios

| Opción | Qué implica |
|--------|-------------|
| **A: el Superadmin gestiona la estructura completa** | Zonas y edificios son configuración de plataforma. El Administrador opera dentro de su alcance asignado pero no crea ni edita estructura |
| B: el Administrador gestiona edificios de su alcance, el Superadmin gestiona zonas | División por nivel: cada rol administra lo que está debajo de su nivel. Exige definir bien los alcances asignados |
| C: ambos gestionan según permisos asignados | La estructura se vuelve editable por cualquiera con el permiso `manage_buildings`/`manage_zones`, sin importar el rol. Más flexible, más que definir |

Las opciones de existencia y de gestión son independientes: se puede tener Zona visible con gestión solo del Superadmin, o Zona técnica con gestión del Administrador.

## Preguntas para el cliente

1. ¿Qué es una "Zona" en la operación real? ¿Agrupa edificios por barrio, por región, por consorcio o por cliente?
2. ¿Cuántos edificios maneja el cliente hoy y con qué frecuencia se crean o cambian?
3. ¿Super Admin y Dueño son el mismo perfil? ¿Cómo se crea la primera cuenta de cada uno?
4. ¿Quién da de alta un edificio nuevo hoy, y quién lo edita después?
5. ¿El Administrador necesita ver o editar la estructura, o solo operar sobre ella (visitas, residentes, incidencias)?

## Recomendación

**Dejar el modelo como está hasta tener las respuestas.** `Zone → Building → Unit` ya existe y no molesta: si la Zona termina siendo solo técnica, no hace falta tocar la base; si el cliente la usa, ya está. Lo que sí conviene decidir pronto es la gestión por permisos (`manage_zones`, `manage_buildings`) en lugar de por rol, coherente con el ADR 0008: las vistas declaran el permiso y no preguntan si el usuario es Superadmin o Administrador.

Si la respuesta es que la Zona no existe en el negocio (opción C), se abre un ADR nuevo que reemplace el 0001 y el 0002 antes de borrar nada.

## Decisión

El cliente confirmó que la Zona existe y es visible en la operación (opción A de existencia), y que **tanto el Administrador como el Superadmin gestionan el CRUD de zonas, edificios y unidades** (opción C de gestión). El acceso se controla por permisos asignados —`manage_zones`, `manage_buildings` y `manage_units`—, no por rol: las vistas declaran el permiso y no preguntan si el usuario es Administrador o Superadmin, coherente con el ADR 0008.

| | |
|---|---|
| **Resultado** | Zona visible con pantalla propia; ambos roles editan la estructura completa según permisos asignados |
| **Fecha** | 2026-12-15 |
| **Quién decidió** | alelex10 (con respuesta del cliente) |
| **Motivo** | El cliente opera con ambos perfiles administrando la estructura; la diferenciación real entre roles queda para el alcance de datos (qué zonas/edificios/unidades puede tocar cada usuario), no para quién puede crear o editar |
