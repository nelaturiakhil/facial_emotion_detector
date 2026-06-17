import os
import csv
import json
import sqlite3
import logging
from datetime import datetime
from typing import Optional

from src.config import DB_PATH, EXPORTS_DIR

logger = logging.getLogger("emotion_detector")


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _fetch_sessions(conn: sqlite3.Connection, session_id: Optional[int]):
    if session_id is not None:
        return conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchall()
    return conn.execute("SELECT * FROM sessions ORDER BY id").fetchall()


def _fetch_detections(conn: sqlite3.Connection, session_id: Optional[int]):
    if session_id is not None:
        return conn.execute(
            "SELECT * FROM detections WHERE session_id = ? ORDER BY id",
            (session_id,),
        ).fetchall()
    return conn.execute("SELECT * FROM detections ORDER BY id").fetchall()


# ── CSV ────────────────────────────────────────────────────────────────────

def export_csv(session_id: Optional[int] = None) -> str:
    """
    Export detections joined with session info to a CSV file.
    Returns the path of the written file.
    """
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    conn = _connect()

    suffix = f"session_{session_id}" if session_id is not None else "all"
    path   = os.path.join(EXPORTS_DIR, f"detections_{suffix}_{_timestamp()}.csv")

    rows = conn.execute(
        """
        SELECT
            s.id          AS session_id,
            s.started_at,
            s.ended_at,
            s.camera_idx,
            d.timestamp,
            d.emotion,
            d.confidence,
            d.face_count
        FROM detections d
        JOIN sessions   s ON s.id = d.session_id
        {}
        ORDER BY d.id
        """.format("WHERE s.id = ?" if session_id is not None else ""),
        (session_id,) if session_id is not None else (),
    ).fetchall()

    conn.close()

    if not rows:
        raise ValueError("No detections found for the given session.")

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows([dict(r) for r in rows])

    logger.info("CSV exported -> %s (%d rows)", path, len(rows))
    return path


# ── JSON ───────────────────────────────────────────────────────────────────

def export_json(session_id: Optional[int] = None) -> str:
    """
    Export sessions with their detections nested as JSON.
    Returns the path of the written file.
    """
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    conn = _connect()

    sessions   = _fetch_sessions(conn, session_id)
    detections = _fetch_detections(conn, session_id)
    conn.close()

    if not sessions:
        raise ValueError("No sessions found.")

    det_by_session: dict = {}
    for d in detections:
        det_by_session.setdefault(d["session_id"], []).append({
            "timestamp":  d["timestamp"],
            "emotion":    d["emotion"],
            "confidence": d["confidence"],
            "face_count": d["face_count"],
        })

    output = []
    for s in sessions:
        sid = s["id"]

        det_list   = det_by_session.get(sid, [])
        counts: dict = {}
        for d in det_list:
            counts[d["emotion"]] = counts.get(d["emotion"], 0) + 1
        total = len(det_list)

        output.append({
            "session_id":   sid,
            "started_at":   s["started_at"],
            "ended_at":     s["ended_at"],
            "camera_idx":   s["camera_idx"],
            "total_logged": total,
            "summary": {
                e: {
                    "count": c,
                    "pct":   round(c / total * 100, 1) if total else 0,
                }
                for e, c in sorted(counts.items(), key=lambda kv: -kv[1])
            },
            "detections": det_list,
        })

    suffix = f"session_{session_id}" if session_id is not None else "all"
    path   = os.path.join(EXPORTS_DIR, f"sessions_{suffix}_{_timestamp()}.json")

    with open(path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    logger.info("JSON exported -> %s (%d sessions)", path, len(output))
    return path
