"""Modelo de resumen de análisis para listados de historial."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DetectionRunSummary:
    id: str
    created_at_iso: str
    model_name: str
    original_filename: str
    total_detections: int
    species_preview: str
    thumb_original_url: str
    thumb_processed_url: str

    @staticmethod
    def species_preview_from_detections(detections: list[dict[str, Any]], max_len: int = 120) -> str:
        if not detections:
            return "Sin detecciones"
        counts: dict[str, int] = {}
        for d in detections:
            label = str(d.get("class", "?"))
            counts[label] = counts.get(label, 0) + 1
        parts = [f"{k}: {v}" for k, v in sorted(counts.items(), key=lambda x: (-x[1], x[0]))]
        text = " · ".join(parts)
        if len(text) <= max_len:
            return text
        return text[: max_len - 1] + "…"
