-- AgriScan: usuario MySQL (error 1045). Ejecutar como root en Workbench.
-- localhost y 127.0.0.1 son cuentas distintas; .env con 127.0.0.1 requiere ambas.

CREATE DATABASE IF NOT EXISTS agriscan
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'agriscan_user'@'localhost' IDENTIFIED BY 'admin123';
ALTER USER 'agriscan_user'@'localhost' IDENTIFIED BY 'admin123';
GRANT ALL PRIVILEGES ON agriscan.* TO 'agriscan_user'@'localhost';

CREATE USER IF NOT EXISTS 'agriscan_user'@'127.0.0.1' IDENTIFIED BY 'admin123';
ALTER USER 'agriscan_user'@'127.0.0.1' IDENTIFIED BY 'admin123';
GRANT ALL PRIVILEGES ON agriscan.* TO 'agriscan_user'@'127.0.0.1';

FLUSH PRIVILEGES;

