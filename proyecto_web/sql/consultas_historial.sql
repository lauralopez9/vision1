-- AgriScan: consultas de historial en MySQL (Workbench)

USE agriscan;

SHOW TABLES;

DESCRIBE detection_runs;

SELECT COUNT(*) AS total_analisis FROM detection_runs;
SELECT
  id,
  created_at,
  model_name,
  original_filename,
  total_detections,
  LEFT(message, 80) AS mensaje_corto
FROM detection_runs
ORDER BY created_at DESC
LIMIT 10;

SELECT COALESCE(SUM(total_detections), 0) AS total_malezas_registradas
FROM detection_runs;

DESCRIBE detection_items;

SELECT COUNT(*) AS total_filas_deteccion FROM detection_items;

SELECT species_label, COUNT(*) AS veces_detectada
FROM detection_items
GROUP BY species_label
ORDER BY veces_detectada DESC;
