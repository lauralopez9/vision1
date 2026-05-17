"""AgriScan: detección YOLOv9. Arranque: python app.py"""

from __future__ import annotations

import base64
import logging
import mimetypes
import os
import shutil
import sys
import uuid
from pathlib import Path

_APP_DIR = Path(__file__).resolve().parent
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

try:
    from dotenv import load_dotenv

    load_dotenv(_APP_DIR / ".env", override=True)
except ImportError:
    pass

from flask import Flask, Response, abort, jsonify, render_template, request, send_file

from services.history_repository import (
    IN_DIR,
    OUT_DIR,
    db_engine_label,
    delete_all_runs,
    delete_run,
    export_csv_buffer,
    get_run,
    get_run_paths,
    history_species_subdir,
    init_db,
    insert_run,
    list_runs,
    list_species_with_counts,
    safe_media_path,
    stats,
)

REPO_ROOT = _APP_DIR.parent
WEIGHTS = REPO_ROOT / "modelos_entrenados" / "yolov9" / "pesos" / "best.pt"
UPLOAD_DIR = _APP_DIR / "uploads"
STATIC_DIR = _APP_DIR / "static"
LOGO_PNG = STATIC_DIR / "logo.png"
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

_log = logging.getLogger(__name__)


def _configure_logging() -> None:
    root = logging.getLogger()
    if root.handlers:
        return
    logging.basicConfig(level=logging.INFO, format="%(message)s")


_configure_logging()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

init_db()
_log.info("AgriScan historial: base de datos = %s", db_engine_label())

_model = None


def get_model():
    global _model
    if _model is None:
        from ultralytics import YOLO

        if not WEIGHTS.is_file():
            raise FileNotFoundError(f"No se encuentra el modelo: {WEIGHTS}")
        _model = YOLO(str(WEIGHTS))
    return _model


@app.route("/")
def index():
    has_png_logo = LOGO_PNG.is_file()
    logo_file = "logo.png" if has_png_logo else "logo.svg"
    return render_template(
        "index.html",
        logo_file=logo_file,
        hide_brand_text=has_png_logo,
    )


@app.route("/predict", methods=["POST"])
def predict():
    if "image" not in request.files:
        return jsonify({"ok": False, "error": "No se envió ninguna imagen (campo 'image')."}), 400

    f = request.files["image"]
    if not f or f.filename == "":
        return jsonify({"ok": False, "error": "Archivo vacío o sin nombre."}), 400

    suffix = Path(f.filename).suffix.lower()
    if suffix not in ALLOWED_EXT:
        return jsonify(
            {
                "ok": False,
                "error": f"Formato no permitido. Use: {', '.join(sorted(ALLOWED_EXT))}",
            }
        ), 400

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex
    in_path = UPLOAD_DIR / f"{token}_in{suffix}"
    out_path = UPLOAD_DIR / f"{token}_out.jpg"
    f.save(str(in_path))

    try:
        import cv2

        model = get_model()
        results = model.predict(
            source=str(in_path),
            imgsz=640,
            conf=0.25,
            verbose=False,
        )
        r = results[0]
        plotted = r.plot()
        cv2.imwrite(str(out_path), plotted)

        detections = []
        boxes = r.boxes
        if boxes is not None and len(boxes) > 0:
            names = model.names if hasattr(model, "names") else {}
            confs = boxes.conf.cpu().numpy()
            clss = boxes.cls.cpu().numpy().astype(int)
            for ci, cls_id in enumerate(clss):
                label = names.get(int(cls_id), str(int(cls_id)))
                detections.append(
                    {
                        "class": label,
                        "confidence": round(float(confs[ci]) * 100, 2),
                    }
                )

        try:
            rel_w = WEIGHTS.relative_to(REPO_ROOT)
            w_str = str(rel_w).replace("\\", "/")
        except ValueError:
            w_str = str(WEIGHTS)

        message = None
        if not detections:
            message = "No se detectaron objetos por encima del umbral de confianza."

        history_id: str | None = None
        hid = uuid.uuid4().hex
        species_sub = history_species_subdir(detections)
        orig_rel = f"in/{species_sub}/{hid}{suffix}"
        proc_rel = f"out/{species_sub}/{hid}.jpg"
        dest_in = IN_DIR / species_sub / f"{hid}{suffix}"
        dest_out = OUT_DIR / species_sub / f"{hid}.jpg"
        try:
            IN_DIR.mkdir(parents=True, exist_ok=True)
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            dest_in.parent.mkdir(parents=True, exist_ok=True)
            dest_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(in_path, dest_in)
            shutil.copy2(out_path, dest_out)
            insert_run(
                hid,
                "YOLOv9",
                w_str,
                f.filename or "imagen",
                orig_rel,
                proc_rel,
                detections,
                message,
            )
            history_id = hid
        except Exception:
            history_id = None
            try:
                if dest_in.is_file():
                    dest_in.unlink()
                if dest_out.is_file():
                    dest_out.unlink()
            except OSError:
                pass

        with open(out_path, "rb") as img_f:
            b64 = base64.b64encode(img_f.read()).decode("ascii")

        try:
            if out_path.is_file():
                out_path.unlink()
        except OSError:
            pass

        return jsonify(
            {
                "ok": True,
                "model": "YOLOv9",
                "weights": w_str,
                "image_base64": b64,
                "image_mime": "image/jpeg",
                "detections": detections,
                "message": message,
                "history_id": history_id,
            }
        )
    except Exception as e:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(e)}), 500
    finally:
        try:
            if in_path.is_file():
                in_path.unlink()
        except OSError:
            pass
        try:
            if out_path.is_file():
                out_path.unlink()
        except OSError:
            pass


@app.route("/api/history", methods=["GET"])
def api_history_list():
    limit = request.args.get("limit", 50, type=int)
    offset = request.args.get("offset", 0, type=int)
    q = request.args.get("q", type=str)
    order = request.args.get("order", "desc", type=str)
    order_desc = order.lower() != "asc"
    items = list_runs(limit=limit, offset=offset, q=q, order_desc=order_desc, species=request.args.get("species", type=str))
    return jsonify({"ok": True, "items": items})


@app.route("/api/history/stats", methods=["GET"])
def api_history_stats():
    return jsonify({"ok": True, **stats()})


@app.route("/api/history/export.csv", methods=["GET"])
def api_history_export_csv():
    buf = export_csv_buffer()
    payload = "\ufeff" + buf.getvalue()
    return Response(
        payload.encode("utf-8"),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=agriscan_historial.csv"},
    )


@app.route("/api/history/species", methods=["GET"])
def api_history_species():
    return jsonify({"ok": True, "species": list_species_with_counts()})


@app.route("/api/history/<run_id>", methods=["GET"])
def api_history_detail(run_id: str):
    row = get_run(run_id)
    if not row:
        return jsonify({"ok": False, "error": "Registro no encontrado."}), 404
    return jsonify({"ok": True, "item": row})


@app.route("/api/history/<run_id>", methods=["DELETE"])
def api_history_delete(run_id: str):
    if delete_run(run_id):
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Registro no encontrado."}), 404


@app.route("/api/history", methods=["DELETE"])
def api_history_clear():
    n = delete_all_runs()
    return jsonify({"ok": True, "deleted": n})


@app.route("/api/history/<run_id>/image/<which>", methods=["GET"])
def api_history_image(run_id: str, which: str):
    paths = get_run_paths(run_id)
    if not paths:
        abort(404)
    orig_rel, proc_rel = paths
    rel = orig_rel if which == "original" else proc_rel if which == "processed" else None
    if rel is None:
        abort(404)
    path = safe_media_path(rel)
    if not path or not path.is_file():
        abort(404)
    mt = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return send_file(path, mimetype=mt, conditional=True)


if __name__ == "__main__":
    os.environ.setdefault("FLASK_ENV", "production")
    host = os.environ.get("AGRISCAN_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    _log.info("Modelo: %s", WEIGHTS)
    _log.info("Servidor: http://%s:%s", host, port)
    app.run(host=host, port=port, debug=False)
