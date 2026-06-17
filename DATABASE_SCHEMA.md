# Database Schema — Facial Emotion Detector

**Engine:** SQLite 3  
**File:** `data/emotions.db`  
**Journal mode:** WAL (Write-Ahead Logging — allows concurrent readers while writing)

---

## Entity-Relationship Diagram

```
┌──────────────────────────────┐         ┌────────────────────────────────────────┐
│           sessions           │         │              detections                │
├──────────────────────────────┤         ├────────────────────────────────────────┤
│ PK  id          INTEGER      │◄────────│ FK  session_id  INTEGER   NOT NULL     │
│     started_at  TEXT         │  1 : N  │ PK  id          INTEGER                │
│     ended_at    TEXT         │         │     timestamp   TEXT      NOT NULL     │
│     camera_idx  INTEGER      │         │     emotion     TEXT      NOT NULL     │
└──────────────────────────────┘         │     confidence  REAL      NOT NULL     │
                                         │     face_count  INTEGER   NOT NULL     │
                                         └────────────────────────────────────────┘
```

One **session** row is created each time the app starts and closed when it exits.  
Many **detections** rows are inserted throughout that session (one per logged frame per detected face).

---

## Table: `sessions`

Tracks each application run.

```sql
CREATE TABLE IF NOT EXISTS sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TEXT    NOT NULL,
    ended_at    TEXT,
    camera_idx  INTEGER NOT NULL DEFAULT 0
);
```

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | Unique session identifier |
| `started_at` | TEXT | NOT NULL | ISO 8601 timestamp when the app launched — e.g. `2024-06-17T14:30:05` |
| `ended_at` | TEXT | nullable | ISO 8601 timestamp when the app exited cleanly. `NULL` if the process was killed. |
| `camera_idx` | INTEGER | NOT NULL, DEFAULT 0 | Camera device index passed via `--camera` flag |

**Notes:**
- `started_at` and `ended_at` use Python's `datetime.isoformat(timespec="seconds")` format.
- `ended_at` is `NULL` only if the process crashed or was killed (SIGKILL). `Q` key and `Ctrl+C` both stamp it correctly.

---

## Table: `detections`

One row per detected face per logged frame.

```sql
CREATE TABLE IF NOT EXISTS detections (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER NOT NULL,
    timestamp   TEXT    NOT NULL,
    emotion     TEXT    NOT NULL,
    confidence  REAL    NOT NULL,
    face_count  INTEGER NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);
```

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY, AUTOINCREMENT | Unique detection row ID |
| `session_id` | INTEGER | NOT NULL, FK → sessions(id) | Links this detection to its session |
| `timestamp` | TEXT | NOT NULL | Millisecond-precision ISO 8601 — e.g. `2024-06-17T14:30:15.382` |
| `emotion` | TEXT | NOT NULL | Dominant emotion label: `angry`, `disgust`, `fear`, `happy`, `sad`, `surprise`, or `neutral` |
| `confidence` | REAL | NOT NULL | Softmax probability of the dominant emotion, rounded to 4 decimal places (0.0 – 1.0) |
| `face_count` | INTEGER | NOT NULL | Total number of faces detected in the same frame |

**Notes:**
- Rows are inserted every **15 frames** (`DB_LOG_EVERY_N_FRAMES`) to avoid per-frame writes at 25 fps (~1.7 writes/sec average).
- If 3 faces are detected in one frame, 3 rows are inserted with the same `timestamp` and `face_count = 3`.
- `emotion` values are always one of the 7 fixed labels — no free-form text.

---

## Relationships

| Relationship | Type | Detail |
|---|---|---|
| `sessions` → `detections` | One-to-Many | One session has zero or many detection rows |
| `detections.session_id` → `sessions.id` | Foreign Key | Enforced via SQLite FK pragma |

---

## Design Decisions

| Decision | Reason |
|---|---|
| WAL journal mode | Allows a SQLite viewer (e.g. DB Browser, VS Code extension) to read `emotions.db` while the app is writing — eliminates "database is locked" errors |
| `TEXT` for timestamps | SQLite has no native `DATETIME` type; ISO 8601 strings sort correctly and are human-readable |
| Logging every 15 frames instead of every frame | At 25 fps, per-frame writes would produce ~1,500 rows/minute. At 1 per 15 frames the rate is ~100 rows/minute — enough resolution for analysis without excess I/O |
| `confidence` rounded to 4 dp | Softmax outputs 6+ decimal places; 4 dp is sufficient precision for analysis |
| `face_count` stored per row | Avoids a GROUP BY query to know how many faces were in frame when a detection was recorded |

---

## Example Queries

### List all sessions
```sql
SELECT id, started_at, ended_at, camera_idx
FROM   sessions
ORDER  BY id;
```

### Emotion distribution for session 1
```sql
SELECT   emotion,
         COUNT(*)              AS frames,
         ROUND(AVG(confidence) * 100, 1) AS avg_confidence_pct,
         ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct
FROM     detections
WHERE    session_id = 1
GROUP BY emotion
ORDER BY frames DESC;
```

### Average confidence per emotion (all sessions)
```sql
SELECT   emotion,
         COUNT(*)                        AS total_frames,
         ROUND(AVG(confidence) * 100, 1) AS avg_confidence_pct
FROM     detections
GROUP BY emotion
ORDER BY total_frames DESC;
```

### Last 10 detections across all sessions
```sql
SELECT   d.timestamp, s.id AS session_id, d.emotion, d.confidence, d.face_count
FROM     detections d
JOIN     sessions   s ON s.id = d.session_id
ORDER BY d.id DESC
LIMIT    10;
```

### Sessions where happy was the dominant emotion
```sql
SELECT   session_id,
         COUNT(*) AS happy_frames
FROM     detections
WHERE    emotion = 'happy'
GROUP BY session_id
ORDER BY happy_frames DESC;
```

### Peak face count per session
```sql
SELECT   session_id,
         MAX(face_count) AS peak_faces
FROM     detections
GROUP BY session_id;
```

---

## Live Database Evidence

The following screenshots were taken from DB Browser for SQLite on a real run of the application.

### Table structure (`Database Structure` tab)

![DB structure showing sessions and detections tables](docs/images/db_structure.png)

Both tables are visible with their column names, types, and full CREATE TABLE schema. The `sqlite_sequence` table is an internal SQLite table created automatically by AUTOINCREMENT — it is not part of the application schema.

### Live detection data — angry / disgust session (`Browse Data` tab)

![Browse Data showing angry and disgust detections](docs/images/db_data_angry.png)

Each row is one logged frame. The `session_id`, millisecond `timestamp`, `emotion`, `confidence` score, and `face_count` columns are all populated. The highlighted rows show the dominant emotion switching between `angry` and `disgust` in real time. Total rows at this point: **1,863**.

### Live detection data — sad / neutral / happy session (`Browse Data` tab)

![Browse Data showing sad, neutral and happy detections](docs/images/db_data_sad.png)

Same table from a different session showing `sad`, `neutral`, and `happy` detections with varying confidence values. The `happy` row at row 1678 shows confidence = **1.0** (100%), demonstrating the full dynamic range of the softmax output.

---

## Browsing the Database

Any SQLite viewer can open `data/emotions.db` while the app is running (WAL mode keeps reads safe):

- **DB Browser for SQLite** — [sqlitebrowser.org](https://sqlitebrowser.org/) (free, GUI)
- **VS Code** — install the *SQLite Viewer* extension
- **Command line** — `sqlite3 data/emotions.db` then `.tables` / `.schema`

You can also export the data without opening the file directly:

```bash
# Export all sessions to CSV and JSON
python export.py

# Export a specific session
python export.py --session 1 --format csv

# View a formatted DB report in the terminal
python query_db.py
```
