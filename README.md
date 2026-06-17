# Real-Time Facial Emotion Detector

Detects and classifies **7 facial emotions** from a live webcam feed using Python, OpenCV, and the FER+ ONNX model — no TensorFlow or PyTorch required.

## Features

| Feature | Detail |
|---|---|
| Real-time webcam capture | OpenCV VideoCapture, up to 1280×720 |
| Face detection | Haar Cascade (fast, CPU-only) |
| 7 emotions | Angry · Disgust · Fear · Happy · Sad · Surprise · Neutral |
| Bounding box | Color-coded per emotion with corner accents |
| Confidence score | Label badge + per-emotion bar chart (toggleable) |
| FPS counter | Live in top-left HUD |
| Multi-face support | Handles multiple faces simultaneously |
| Stats panel | Cumulative emotion distribution (toggleable) |
| Emotion timeline | Color strip at the bottom showing recent history |
| Screenshot | Save annotated frame with one keypress |
| Session logging | SQLite DB records every detection with timestamps |
| Data export | Export sessions to CSV or JSON |
| Logging | Timestamped log files written to `logs/` |

## Project Structure

```
facial_emotion_detector/
├── src/
│   ├── config.py        ← all tuneable constants
│   ├── logger.py        ← file + console logging setup
│   ├── camera.py        ← webcam capture (context manager)
│   ├── detector.py      ← FER+ ONNX inference, result caching
│   ├── display.py       ← all OpenCV rendering
│   ├── database.py      ← SQLite session and detection logging
│   ├── exporter.py      ← CSV and JSON export from the DB
│   └── model_utils.py   ← downloads FER+ model on first run
├── models/              ← auto-created; ONNX model cached here
├── data/                ← auto-created; emotions.db lives here
├── logs/                ← auto-created at runtime
├── screenshots/         ← auto-created at runtime
├── exports/             ← auto-created when you export data
├── main.py              ← entry point
└── requirements.txt
```

## Requirements

- Python 3.9 or later
- A working webcam
- ~15 MB disk space for the ONNX model

## Installation

```bash
# 1. Enter the project directory
cd facial_emotion_detector

# 2. Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

On first run the FER+ ONNX model (~2.9 MB) is downloaded automatically and cached in `models/`. Subsequent launches are instant.

### Selecting a camera

```bash
# List all cameras detected on your system
python main.py --list-cameras

# Use a specific camera index
python main.py --camera 1
```

The default camera index is set by `CAMERA_INDEX` in `src/config.py`.

### Keyboard Controls

| Key | Action |
|-----|--------|
| `Q` | Quit |
| `S` | Save screenshot to `screenshots/` |
| `R` | Reset cumulative emotion statistics |
| `P` | Toggle the stats sidebar panel |
| `C` | Toggle the per-face score bar chart |

## Configuration

Edit `src/config.py` to tune behaviour without touching any other file:

| Constant | Default | Description |
|---|---|---|
| `CAMERA_INDEX` | `1` | Change if you have multiple cameras |
| `FRAME_WIDTH / HEIGHT` | 1280 × 720 | Requested capture resolution |
| `PROCESS_EVERY_N_FRAMES` | `1` | Set to `2` or `3` to boost FPS on slow hardware |
| `MIN_CONFIDENCE` | `0.0` | Filter out detections below this threshold (0.0–1.0) |
| `HISTORY_SIZE` | `60` | Frames tracked in the timeline strip and stats panel |
| `DB_LOG_EVERY_N_FRAMES` | `15` | How often a detection row is written to the DB |

## Data Logging and Export

Every session is recorded in `data/emotions.db` (SQLite). Each run creates one `sessions` row and one `detections` row every 15 frames per detected face.

To export data, open a Python shell with the venv active:

```python
from src.exporter import export_csv, export_json

export_csv()               # all sessions → exports/detections_all_<timestamp>.csv
export_csv(session_id=3)   # single session → exports/detections_session_3_<timestamp>.csv

export_json()              # all sessions with nested detections + summary
export_json(session_id=3)  # single session
```

You can also browse `data/emotions.db` directly with any SQLite viewer (e.g. DB Browser for SQLite). The database uses WAL journal mode so it stays readable while the detector is running.

## Troubleshooting

**Camera not opening**
- Make sure no other app (Teams, Zoom, etc.) is using the webcam.
- Run `python main.py --list-cameras` to find the correct index.
- Change `CAMERA_INDEX` in `src/config.py` to match.

**Low FPS**
- Set `PROCESS_EVERY_N_FRAMES = 2` or `3` in `src/config.py`.

**Model download fails**
- Download `emotion-ferplus-8.onnx` manually from the [ONNX Model Zoo](https://github.com/onnx/models/tree/main/validated/vision/body_analysis/emotion_ferplus) and place it in the `models/` directory.

**`ModuleNotFoundError`**
- Make sure you activated the virtual environment before running.
- Re-run `pip install -r requirements.txt`.

## Documentation

| Document | Description |
|---|---|
| `README.md` | Setup instructions and usage guide (this file) |
| `api_docs.html` | Full module API reference — open in any browser |
| `DATABASE_SCHEMA.md` | Database schema, ER diagram, column definitions, example queries |

## License

MIT — free to use, modify, and distribute.
