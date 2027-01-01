# Corregir el rol del administrador inicial

`bootstrap_admin` solo crea la cuenta cuando no hay ningún usuario. Si ya existe
una cuenta con rol `security`, el comando la conserva y la omite; nunca corrige
ni reemplaza usuarios existentes. Por eso volver a ejecutar el arranque no
concede permisos de aplicación de administrador.

Para corregir una cuenta existente, desde la consola de Render del servicio
backend ejecuta este comando con la base de producción ya configurada:

```powershell
python manage.py promote_bootstrap_admin --username ediflowadmin --email admin@ediflow.test
```

El comando requiere que coincidan ambos identificadores y que la cuenta ya sea
`is_staff=True` e `is_superuser=True`. Solo cambia `role` de `security` a
`admin`; preserva contraseña, usuario, edificios y demás datos. Si el rol ya es
`admin`, responde sin cambios. Ante una identidad distinta o una cuenta que no
sea superusuario, falla sin modificar datos.

Después, inicia sesión con la misma cuenta y confirma que el dashboard muestre
“Panel de administración” y que `/admin/users` pueda cargar usuarios y
edificios. El comando no crea cuentas, no usa SQL manual y no debe agregarse al
Start Command: es una corrección manual de una sola vez para una cuenta
confirmada.
