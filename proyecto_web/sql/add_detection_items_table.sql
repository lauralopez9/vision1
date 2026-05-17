-- Si ya tenías la base agriscan con detection_runs pero sin filas por detección,
-- ejecuta esto en Workbench (una vez) para crear detection_items.

CREATE TABLE IF NOT EXISTS detection_items (
  id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  run_id VARCHAR(40) NOT NULL,
  species_label VARCHAR(512) NOT NULL,
  confidence_pct DOUBLE NOT NULL,
  sort_order INT NOT NULL DEFAULT 0,
  CONSTRAINT fk_detection_items_run
    FOREIGN KEY (run_id) REFERENCES detection_runs(id) ON DELETE CASCADE,
  INDEX idx_detection_items_run (run_id),
  INDEX idx_detection_items_species (species_label(191))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
