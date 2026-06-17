"""
query_db.py -- view what's stored in emotions.db
Run:  python query_db.py
"""

import sqlite3
from src.config import DB_PATH

SEP = "-" * 52


def bar(pct: float, width: int = 24) -> str:
    filled = round(width * pct)
    return "#" * filled + "-" * (width - filled)


def run() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    sessions = conn.execute(
        "SELECT id, started_at, ended_at, camera_idx FROM sessions ORDER BY id"
    ).fetchall()

    print("\n" + SEP)
    print("   Facial Emotion Detector -- DB Report")
    print(SEP)

    if not sessions:
        print("\n  No sessions recorded yet. Run main.py first.\n")
        conn.close()
        return

    print(f"\n  Total sessions: {len(sessions)}\n")
    print(f"  {'ID':<4}  {'Started':<20}  {'Ended':<20}  Camera")
    print(f"  {'----':<4}  {'-------':<20}  {'-----':<20}  ------")
    for s in sessions:
        ended = s["ended_at"] or "still running"
        print(f"  {s['id']:<4}  {s['started_at']:<20}  {ended:<20}  cam {s['camera_idx']}")

    print()
    sid_input  = input("  Enter session ID to inspect (Enter = latest): ").strip()
    session_id = int(sid_input) if sid_input.isdigit() else sessions[-1]["id"]

    total_rows = conn.execute(
        "SELECT COUNT(*) FROM detections WHERE session_id = ?", (session_id,)
    ).fetchone()[0]

    if total_rows == 0:
        print(f"\n  Session {session_id} has no detections recorded.\n")
        conn.close()
        return

    # -- Emotion distribution --------------------------------------------------
    rows = conn.execute(
        """
        SELECT emotion, COUNT(*) AS cnt
        FROM   detections
        WHERE  session_id = ?
        GROUP  BY emotion
        ORDER  BY cnt DESC
        """,
        (session_id,),
    ).fetchall()

    print(f"\n  Session {session_id} -- emotion distribution ({total_rows} logged frames)\n")
    print(f"  {'Emotion':<10}  {'Frames':>6}  {'%':>5}  Chart")
    print(f"  {'-------':<10}  {'------':>6}  {'---':>5}  -----")
    for r in rows:
        pct = r["cnt"] / total_rows
        print(f"  {r['emotion']:<10}  {r['cnt']:>6}  {pct:>4.0%}  {bar(pct)}")

    # -- Avg confidence per emotion --------------------------------------------
    conf_rows = conn.execute(
        """
        SELECT emotion, AVG(confidence) AS avg_conf
        FROM   detections
        WHERE  session_id = ?
        GROUP  BY emotion
        ORDER  BY avg_conf DESC
        """,
        (session_id,),
    ).fetchall()

    print(f"\n  Average confidence per emotion\n")
    print(f"  {'Emotion':<10}  {'Avg conf':>8}")
    print(f"  {'-------':<10}  {'--------':>8}")
    for r in conf_rows:
        print(f"  {r['emotion']:<10}  {r['avg_conf']:>7.1%}")

    # -- Last 10 detections ---------------------------------------------------
    recent = conn.execute(
        """
        SELECT timestamp, emotion, confidence, face_count
        FROM   detections
        WHERE  session_id = ?
        ORDER  BY id DESC
        LIMIT  10
        """,
        (session_id,),
    ).fetchall()

    print(f"\n  Last 10 detections\n")
    print(f"  {'Timestamp':<27}  {'Emotion':<10}  {'Conf':>5}  Faces")
    print(f"  {'---------':<27}  {'-------':<10}  {'----':>5}  -----")
    for r in recent:
        print(
            f"  {r['timestamp']:<27}  {r['emotion']:<10}  "
            f"{r['confidence']:>4.0%}  {r['face_count']:>5}"
        )

    print()
    conn.close()


if __name__ == "__main__":
    run()
