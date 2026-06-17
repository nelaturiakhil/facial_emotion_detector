import os
import sqlite3
import logging
from datetime import datetime
from typing import List, Dict

from src.config import DB_PATH

logger = logging.getLogger("emotion_detector")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT    NOT NULL,
    ended_at   TEXT,
    camera_idx INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS detections (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    timestamp  TEXT    NOT NULL,
    emotion    TEXT    NOT NULL,
    confidence REAL    NOT NULL,
    face_count INTEGER NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);
"""


class Database:
    """
    Thin SQLite wrapper.

    One session row per app run; one detection row per logged frame
    (logged every DB_LOG_EVERY_N_FRAMES frames, not every frame).
    """

    def __init__(self) -> None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        self._conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=10)
        # WAL mode allows concurrent readers (e.g. VS Code SQLite extension)
        # while main.py is writing — eliminates "database is locked" errors
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()
        logger.info("SQLite database ready → %s", DB_PATH)

    # ── Session lifecycle ──────────────────────────────────────────────────

    def start_session(self, camera_idx: int = 0) -> int:
        cur = self._conn.execute(
            "INSERT INTO sessions (started_at, camera_idx) VALUES (?, ?)",
            (datetime.now().isoformat(timespec="seconds"), camera_idx),
        )
        self._conn.commit()
        sid = cur.lastrowid
        logger.info("DB session started (id=%d, camera=%d)", sid, camera_idx)
        return sid

    def end_session(self, session_id: int) -> None:
        self._conn.execute(
            "UPDATE sessions SET ended_at = ? WHERE id = ?",
            (datetime.now().isoformat(timespec="seconds"), session_id),
        )
        self._conn.commit()
        logger.info("DB session ended (id=%d)", session_id)

    # ── Detection logging ──────────────────────────────────────────────────

    def log_detections(self, session_id: int, detections: List[Dict]) -> None:
        if not detections:
            return
        ts   = datetime.now().isoformat(timespec="milliseconds")
        rows = [
            (session_id, ts, d["dominant_emotion"], round(d["confidence"], 4), len(detections))
            for d in detections
        ]
        self._conn.executemany(
            "INSERT INTO detections (session_id, timestamp, emotion, confidence, face_count) "
            "VALUES (?, ?, ?, ?, ?)",
            rows,
        )
        self._conn.commit()

    # ── Cleanup ────────────────────────────────────────────────────────────

    def close(self) -> None:
        self._conn.close()
        logger.info("SQLite connection closed")
