# 0007. Modelo de usuario propio desde el principio

| | |
|---|---|
| **Estado** | Aceptada |
| **Fecha** | 2026-12-15 |
| **Afecta** | Backend: app `accounts`, configuración de autenticación, única tabla de usuarios |
| **Autor** | alelex10 |

## Contexto

El backend necesita usuarios de aplicación (administrador, residente, seguridad/recepción) además de las cuentas técnicas del equipo de desarrollo. Ambas deben autenticarse contra la misma base de usuarios, y el modelo va a necesitar campos propios (el primero es el rol).

Django trae un modelo de usuario por defecto. La decisión es si usarlo tal cual, o definir uno propio desde el inicio, porque `AUTH_USER_MODEL` tiene que fijarse antes de la primera migración: cambiar el modelo de usuario cuando ya hay datos y relaciones obliga a reescribir claves foráneas a mano.

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **Usar el usuario por defecto de Django** | Cero código: autenticación, admin y API funcionan sin tocar nada | El día que haga falta un campo propio hay que reemplazar el modelo con datos ya creados; la app no es dueña de su modelo central |
| **Modelo propio desde cero (`AbstractBaseUser`)** | Control total de los campos | Hay que redefinir username, permisos, fechas y manager: solo `id`, `password` y `last_login` vienen dados; es reescribir lo que ya funciona |
| **Modelo propio que hereda de `AbstractUser`** | Trae completo el usuario por defecto (campos, manager, permisos, admin) y se extiende con campos propios y migraciones normales | El equipo mantiene su propio modelo de usuario; `AUTH_USER_MODEL` queda prácticamente fijo una vez creados los datos |

## Decisión

Se decide crear un modelo `User` propio en la app `accounts`, que hereda de `AbstractUser`, y apuntar `AUTH_USER_MODEL` a ese modelo antes de crear las migraciones. Hay una sola tabla de usuarios: las cuentas técnicas se distinguen por `is_staff` e `is_superuser` y no llevan rol de la aplicación; las cuentas de la aplicación llevan su rol en un campo propio. El usuario por defecto de Django no se usa.

## Consecuencias

**Positivas**

- Agregar campos propios al usuario (rol y los que sigan) es una migración normal, no un reemplazo del modelo de autenticación.
- Todo lo que Django y DRF ya resuelven contra el usuario por defecto —login, sesiones, admin, permisos, `request.user`— funciona sin cambios contra el modelo propio.
- La responsabilidad del modelo queda dentro de la aplicación, en su propia app.

**Negativas**

- Fijar `AUTH_USER_MODEL` temprano es una decisión difícil de revertir una vez que hay datos: quedó decidido antes de conocer todos los campos que el usuario va a necesitar.
- Una sola tabla mezcla cuentas técnicas y de la aplicación; distinguirlas depende de que cada uso respete los campos (`is_staff`, `is_superuser`, `role`) en vez de crear modelos separados.

## Implementación

- Modelo: `accounts.User(AbstractUser)` en la app `accounts`, registrada en `INSTALLED_APPS`.
- Configuración: `AUTH_USER_MODEL = "accounts.User"` en `settings.py`, definida antes de la primera migración.
- Cuentas técnicas: se crean con `createsuperuser`, que fuerza `is_staff=True` e `is_superuser=True`, y quedan sin rol de la aplicación.
