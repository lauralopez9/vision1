"""Historial AgriScan: SQLite (proyecto_web/data/) o MySQL (variables MYSQL_*). Imágenes en history_media/."""

from __future__ import annotations

import csv
import io
import json
import logging
import os
import re
import sqlite3
from collections import defaultdict
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

WEB_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = WEB_ROOT / "data"
DB_PATH = DATA_DIR / "agriscan.db"
HISTORY_MEDIA = WEB_ROOT / "history_media"
IN_DIR = HISTORY_MEDIA / "in"
OUT_DIR = HISTORY_MEDIA / "out"


def history_species_subdir(detections: list[dict[str, Any]]) -> str:
    """Carpeta bajo history_media según resultado: sin_deteccion, slug de una especie o varias_especies."""
    if not detections:
        return "sin_deteccion"
    labels = [str(d.get("class", "?")).strip() for d in detections]
    unique = sorted({x for x in labels if x and x != "?"})
    if not unique:
        return "sin_deteccion"
    if len(unique) == 1:
        return _slug_species_folder(unique[0])
    return "varias_especies"


def _slug_species_folder(label: str) -> str:
    s = label.strip().lower()
    s = re.sub(r"[^\w]+", "_", s, flags=re.UNICODE)
    s = re.sub(r"_+", "_", s).strip("_")
    return (s[:72] if s else "desconocido")


_AGRISCAN_DB = os.environ.get("AGRISCAN_DB", "auto").strip().lower()


def _mysql_params() -> dict[str, Any] | None:
    def _clean(s: str) -> str:
        s = (s or "").strip().replace("\r", "")
        if s.startswith("\ufeff"):
            s = s[1:].strip()
        return s

    host = _clean(os.environ.get("MYSQL_HOST", ""))
    user = _clean(os.environ.get("MYSQL_USER", ""))
    database = _clean(os.environ.get("MYSQL_DATABASE", ""))
    password = _clean(os.environ.get("MYSQL_PASSWORD", ""))
    if not host or not user or not database:
        return None
    return {
        "host": host,
        "port": int(os.environ.get("MYSQL_PORT", "3306")),
        "user": user,
        "password": password,
        "database": database,
        "charset": "utf8mb4",
    }


def _use_mysql() -> bool:
    if _AGRISCAN_DB == "sqlite":
        return False
    if _AGRISCAN_DB == "mysql":
        if _mysql_params() is None:
            raise RuntimeError(
                "AGRISCAN_DB=mysql pero faltan variables: MYSQL_HOST, MYSQL_USER, MYSQL_DATABASE "
                "(y opcionalmente MYSQL_PASSWORD, MYSQL_PORT)."
            )
        return True
    if _AGRISCAN_DB == "auto":
        return _mysql_params() is not None
    raise RuntimeError("AGRISCAN_DB debe ser sqlite, mysql o auto.")


USE_MYSQL: bool = False


_SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS detection_runs (
  id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL,
  model_name TEXT NOT NULL,
  weights_path TEXT,
  original_filename TEXT NOT NULL,
  original_relpath TEXT NOT NULL,
  processed_relpath TEXT NOT NULL,
  total_detections INTEGER NOT NULL DEFAULT 0,
  message TEXT,
  detections_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_detection_runs_created
  ON detection_runs(created_at DESC);

CREATE TABLE IF NOT EXISTS detection_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL,
  species_label TEXT NOT NULL,
  confidence_pct REAL NOT NULL,
  sort_order INTEGER NOT NULL DEFAULT 0,
  FOREIGN KEY (run_id) REFERENCES detection_runs(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_detection_items_run ON detection_items(run_id);
CREATE INDEX IF NOT EXISTS idx_detection_items_species ON detection_items(species_label);
"""

_MYSQL_CREATE_ITEMS = """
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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
"""

_MYSQL_CREATE_TABLE = """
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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
"""


def _row_as_dict(row: Any) -> dict[str, Any]:
    if isinstance(row, dict):
        return row
    return {k: row[k] for k in row.keys()}


@contextmanager
def _conn_sqlite() -> Generator[sqlite3.Connection, None, None]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    IN_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@contextmanager
def _conn_mysql() -> Generator[Any, None, None]:
    import pymysql
    from pymysql.cursors import DictCursor

    params = _mysql_params()
    assert params is not None
    IN_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = pymysql.connect(**params, cursorclass=DictCursor)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@contextmanager
def _conn() -> Generator[Any, None, None]:
    if USE_MYSQL:
        with _conn_mysql() as c:
            yield c
    else:
        with _conn_sqlite() as c:
            yield c


def _fetch_all(conn: Any, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> list[dict[str, Any]]:
    if USE_MYSQL:
        sql = sql.replace("?", "%s")
    cur = conn.cursor()
    try:
        cur.execute(sql, tuple(params))
        rows = cur.fetchall()
        if USE_MYSQL:
            return [dict(r) for r in rows]
        return [_row_as_dict(r) for r in rows]
    finally:
        cur.close()


def _fetch_one(conn: Any, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> dict[str, Any] | None:
    if USE_MYSQL:
        sql = sql.replace("?", "%s")
    cur = conn.cursor()
    try:
        cur.execute(sql, tuple(params))
        row = cur.fetchone()
        if row is None:
            return None
        return dict(row) if USE_MYSQL else _row_as_dict(row)
    finally:
        cur.close()


def _exec_write(conn: Any, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> None:
    if USE_MYSQL:
        sql = sql.replace("?", "%s")
    cur = conn.cursor()
    try:
        cur.execute(sql, tuple(params))
    finally:
        cur.close()


def _mysql_init_schema(conn: Any) -> None:
    import pymysql
    from pymysql import err as pymysql_err

    with conn.cursor() as cur:
        cur.execute(_MYSQL_CREATE_TABLE)
    with conn.cursor() as cur:
        cur.execute(_MYSQL_CREATE_ITEMS)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "CREATE INDEX idx_detection_runs_created ON detection_runs (created_at DESC)"
            )
    except pymysql_err.OperationalError as e:
        if e.args[0] != 1061:
            raise


def _init_sqlite_schema() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    IN_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(_SQLITE_SCHEMA)


def init_db() -> None:
    global USE_MYSQL
    USE_MYSQL = _use_mysql()

    if USE_MYSQL:
        try:
            import pymysql  # noqa: F401
        except ImportError as e:
            raise RuntimeError(
                "MySQL activado pero falta el paquete PyMySQL. Ejecuta: pip install PyMySQL"
            ) from e
        try:
            with _conn_mysql() as conn:
                _mysql_init_schema(conn)
        except Exception as e:
            from pymysql import err as pymysql_err

            allow_fb = os.environ.get("MYSQL_FALLBACK_SQLITE", "").lower() in ("1", "true", "yes")
            if isinstance(e, pymysql_err.OperationalError) and e.args[0] == 1045 and allow_fb:
                USE_MYSQL = False
                logging.getLogger(__name__).warning(
                    "MySQL 1045: usando SQLite (MYSQL_FALLBACK_SQLITE). "
                    "Corregir usuario en sql/fix_mysql_user.sql y quitar el fallback."
                )
                _init_sqlite_schema()
                return

            hint = ""
            if isinstance(e, pymysql_err.OperationalError) and e.args[0] == 1045:
                sql_fix = WEB_ROOT / "sql" / "fix_mysql_user.sql"
                sql_diag = WEB_ROOT / "sql" / "diagnostico_usuario.sql"
                hint = (
                    "\n\n(MySQL 1045: rechazo de usuario/contraseña o cuenta equivocada para el host.)\n"
                    "- Tener varias bases de datos NO causa esto; los usuarios son globales en el servidor.\n"
                    "- Si .env usa MYSQL_HOST=127.0.0.1, hace falta la cuenta 'agriscan_user'@'127.0.0.1', "
                    "no solo @'localhost'.\n\n"
                    "1) En Workbench como root, ejecuta: " + str(sql_fix) + "\n"
                    "2) Opcional: ejecuta " + str(sql_diag) + " y comprueba que salgan localhost y 127.0.0.1.\n"
                    "3) Si tienes XAMPP y MySQL instalado aparte, revisa que el PUERTO en .env sea el del "
                    "servidor donde creaste el usuario.\n"
                    "4) Temporal: MYSQL_FALLBACK_SQLITE=1 en .env para arrancar con SQLite.\n"
                )
            raise RuntimeError(
                f"No se pudo conectar a MySQL ({e}).{hint}"
            ) from e
    else:
        _init_sqlite_schema()


def insert_run(
    run_id: str,
    model_name: str,
    weights_path: str,
    original_filename: str,
    original_relpath: str,
    processed_relpath: str,
    detections: list[dict[str, Any]],
    message: str | None,
) -> None:
    created = datetime.now(timezone.utc).isoformat()
    payload = json.dumps(detections, ensure_ascii=False)
    total = len(detections)
    with _conn() as conn:
        _exec_write(
            conn,
            """
            INSERT INTO detection_runs (
              id, created_at, model_name, weights_path,
              original_filename, original_relpath, processed_relpath,
              total_detections, message, detections_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                created,
                model_name,
                weights_path,
                original_filename,
                original_relpath,
                processed_relpath,
                total,
                message or "",
                payload,
            ),
        )
        for i, d in enumerate(detections):
            _exec_write(
                conn,
                """
                INSERT INTO detection_items (run_id, species_label, confidence_pct, sort_order)
                VALUES (?, ?, ?, ?)
                """,
                (
                    run_id,
                    str(d.get("class", "?")),
                    float(d.get("confidence", 0)),
                    i,
                ),
            )


def list_runs(
    limit: int = 50,
    offset: int = 0,
    q: str | None = None,
    order_desc: bool = True,
    species: str | None = None,
) -> list[dict[str, Any]]:
    limit = max(1, min(200, int(limit)))
    offset = max(0, int(offset))
    order = "DESC" if order_desc else "ASC"
    wheres: list[str] = []
    params: list[Any] = []
    if q and q.strip():
        like = f"%{q.strip()}%"
        wheres.append("(r.original_filename LIKE ? OR r.detections_json LIKE ?)")
        params.extend([like, like])
    if species and species.strip():
        like_s = f"%{species.strip()}%"
        wheres.append(
            "EXISTS (SELECT 1 FROM detection_items di WHERE di.run_id = r.id AND di.species_label LIKE ?)"
        )
        params.append(like_s)

    where_clause = ("WHERE " + " AND ".join(wheres)) if wheres else ""

    sql = f"""
      SELECT r.id, r.created_at, r.model_name, r.original_filename, r.total_detections, r.detections_json
      FROM detection_runs r
      {where_clause}
      ORDER BY r.created_at {order}
      LIMIT ? OFFSET ?
    """
    params.extend([limit, offset])
    from models.detection_run import DetectionRunSummary

    with _conn() as conn:
        raw_rows = _fetch_all(conn, sql, params)

    out: list[dict[str, Any]] = []
    for rowd in raw_rows:
        try:
            dets = json.loads(rowd["detections_json"])
        except (json.JSONDecodeError, KeyError, TypeError):
            dets = []
        rid = rowd["id"]
        out.append(
            {
                "id": rid,
                "created_at": rowd["created_at"],
                "model_name": rowd["model_name"],
                "original_filename": rowd["original_filename"],
                "total_detections": int(rowd["total_detections"]),
                "species_preview": DetectionRunSummary.species_preview_from_detections(dets),
                "thumb_original_url": f"/api/history/{rid}/image/original",
                "thumb_processed_url": f"/api/history/{rid}/image/processed",
            }
        )
    return out


def get_run(run_id: str) -> dict[str, Any] | None:
    with _conn() as conn:
        rowd = _fetch_one(conn, "SELECT * FROM detection_runs WHERE id = ?", (run_id,))
        item_rows = _fetch_all(
            conn,
            """
            SELECT species_label, confidence_pct
            FROM detection_items
            WHERE run_id = ?
            ORDER BY sort_order ASC, id ASC
            """,
            (run_id,),
        )
    if not rowd:
        return None
    if item_rows:
        detections = [
            {"class": str(r["species_label"]), "confidence": round(float(r["confidence_pct"]), 2)}
            for r in item_rows
        ]
    else:
        try:
            detections = json.loads(rowd["detections_json"])
        except (json.JSONDecodeError, KeyError, TypeError):
            detections = []
    species = aggregate_by_species(detections)
    rid = rowd["id"]
    return {
        "id": rid,
        "created_at": rowd["created_at"],
        "model_name": rowd["model_name"],
        "weights_path": rowd.get("weights_path") or "",
        "original_filename": rowd["original_filename"],
        "original_image_url": f"/api/history/{rid}/image/original",
        "processed_image_url": f"/api/history/{rid}/image/processed",
        "total_detections": int(rowd["total_detections"]),
        "message": rowd.get("message") or None,
        "detections": detections,
        "species_summary": species,
    }


def aggregate_by_species(detections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    acc: dict[str, dict[str, Any]] = {}
    for d in detections:
        sp = str(d.get("class", "?"))
        conf = float(d.get("confidence", 0))
        if sp not in acc:
            acc[sp] = {"species": sp, "count": 0, "confidence_sum": 0.0}
        acc[sp]["count"] += 1
        acc[sp]["confidence_sum"] += conf
    out = []
    for sp, v in sorted(acc.items(), key=lambda x: (-x[1]["count"], x[0])):
        c = int(v["count"])
        avg = v["confidence_sum"] / c if c else 0.0
        out.append({"species": sp, "count": c, "avg_confidence_pct": round(avg, 2)})
    return out


def delete_run(run_id: str) -> bool:
    row = get_run_paths(run_id)
    if not row:
        return False
    orig_rel, proc_rel = row
    with _conn() as conn:
        _exec_write(conn, "DELETE FROM detection_items WHERE run_id = ?", (run_id,))
        _exec_write(conn, "DELETE FROM detection_runs WHERE id = ?", (run_id,))
    _unlink_media(orig_rel, proc_rel)
    return True


def delete_all_runs() -> int:
    with _conn() as conn:
        paths_rows = _fetch_all(conn, "SELECT original_relpath, processed_relpath FROM detection_runs", ())
        paths = [(r["original_relpath"], r["processed_relpath"]) for r in paths_rows]
        _exec_write(conn, "DELETE FROM detection_items", ())
        _exec_write(conn, "DELETE FROM detection_runs", ())
    for o, p in paths:
        _unlink_media(o, p)
    return len(paths)


def get_run_paths(run_id: str) -> tuple[str, str] | None:
    with _conn() as conn:
        rowd = _fetch_one(
            conn,
            "SELECT original_relpath, processed_relpath FROM detection_runs WHERE id = ?",
            (run_id,),
        )
    if not rowd:
        return None
    return rowd["original_relpath"], rowd["processed_relpath"]


def _unlink_media(original_relpath: str, processed_relpath: str) -> None:
    for rel in (original_relpath, processed_relpath):
        p = safe_media_path(rel)
        if p and p.is_file():
            try:
                p.unlink()
            except OSError:
                pass


def safe_media_path(rel: str) -> Path | None:
    if not rel or ".." in rel:
        return None
    rel_posix = rel.replace("\\", "/").lstrip("/")
    if rel_posix.startswith(("/", "\\")):
        return None
    base = HISTORY_MEDIA.resolve()
    candidate = (base / rel_posix).resolve()
    try:
        common = Path(os.path.commonpath([str(base), str(candidate)]))
    except ValueError:
        return None
    if common != base:
        return None
    return candidate


def stats() -> dict[str, Any]:
    with _conn() as conn:
        nr = _fetch_one(conn, "SELECT COUNT(*) AS c FROM detection_runs", ())
        td = _fetch_one(conn, "SELECT COALESCE(SUM(total_detections), 0) AS s FROM detection_runs", ())
    assert nr is not None and td is not None
    return {
        "total_runs": int(nr["c"]),
        "total_detections_all_time": int(td["s"]),
    }


def export_csv_buffer() -> io.StringIO:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(
        [
            "id",
            "created_at",
            "model_name",
            "original_filename",
            "total_detections",
            "species_counts",
            "avg_confidence_by_species",
        ]
    )
    with _conn() as conn:
        rows = _fetch_all(
            conn,
            "SELECT id, created_at, model_name, original_filename, total_detections, detections_json FROM detection_runs ORDER BY created_at DESC",
            (),
        )
        for rowd in rows:
            try:
                dets = json.loads(rowd["detections_json"])
            except (json.JSONDecodeError, KeyError, TypeError):
                dets = []
            counts: dict[str, int] = defaultdict(int)
            conf_sum: dict[str, float] = defaultdict(float)
            for d in dets:
                sp = str(d.get("class", "?"))
                counts[sp] += 1
                conf_sum[sp] += float(d.get("confidence", 0))
            parts_count = ";".join(f"{k}:{v}" for k, v in sorted(counts.items()))
            avg_parts = []
            for k, v in counts.items():
                avg = conf_sum[k] / v if v else 0
                avg_parts.append(f"{k}:{avg:.2f}%")
            avg_str = ";".join(sorted(avg_parts))
            w.writerow(
                [
                    rowd["id"],
                    rowd["created_at"],
                    rowd["model_name"],
                    rowd["original_filename"],
                    rowd["total_detections"],
                    parts_count,
                    avg_str,
                ]
            )
    buf.seek(0)
    return buf


def db_engine_label() -> str:
    return "mysql" if USE_MYSQL else "sqlite"


def list_species_with_counts() -> list[dict[str, Any]]:
    sql = """
    SELECT species_label, COUNT(*) AS detection_count
    FROM detection_items
    GROUP BY species_label
    ORDER BY detection_count DESC, species_label ASC
    """
    try:
        with _conn() as conn:
            rows = _fetch_all(conn, sql, ())
    except Exception:
        return []
    return [
        {"species": str(r["species_label"]), "detection_count": int(r["detection_count"])}
        for r in rows
    ]
