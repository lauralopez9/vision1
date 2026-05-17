-- Diagnóstico: ver qué cuentas existen para agriscan_user (sin mostrar hash de contraseña).
-- Ejecutar en Workbench como administrador.

SELECT user, host, plugin
FROM mysql.user
WHERE user = 'agriscan_user'
ORDER BY host;

-- Si solo aparece 'localhost' y tu .env usa MYSQL_HOST=127.0.0.1,
-- ejecuta fix_mysql_user.sql (crea también la cuenta @'127.0.0.1').
