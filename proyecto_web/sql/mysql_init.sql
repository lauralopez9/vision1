-- AgriScan: tabla de historial (MySQL 8+ / MariaDB 10.5+)
-- Paso 1: crear la base de datos (desde mysql como root o admin):
--   CREATE DATABASE agriscan CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- Paso 2: ejecutar este script sobre esa base:
--   mysql -u TU_USUARIO -p agriscan < mysql_init.sql

CREATE TABLE IF NOT EXISTS detection_runs (
  id VARCHAR(40) NOT NULL PRIMARY KEY,
  created_at VARCHAR(40) NOT NULL,
  model_name VARCHAR(64) NOT NULL,
  weights_path VARCHAR(512) NULL,
  original_filename VARCHAR(512) NOT NULL,
  original_relpath VARCHAR(512) NOT NULL,
  processed_relpath VARCHAR(512) NOT NULL,
  total_detections INT NOT NULL DEFAULT 0,
  message TEXT NULL,
  detections_json LONGTEXT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Índice para listar por fecha (si ya existe, MySQL devolverá error 1061; ignóralo o elimina el índice antes).
CREATE INDEX idx_detection_runs_created ON detection_runs (created_at DESC);
