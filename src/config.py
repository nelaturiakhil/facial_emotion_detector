import os

# Emotion labels and visual styling
EMOTIONS = ['angry', 'disgust', 'fear', 'happy', 'sad', 'surprise', 'neutral']

EMOTION_COLORS = {
    'angry':    (0,   0,   255),   # Red   (BGR)
    'disgust':  (0,   100, 0),     # Dark Green
    'fear':     (128, 0,   128),   # Purple
    'happy':    (0,   215, 255),   # Gold
    'sad':      (255, 100, 100),   # Light Blue
    'surprise': (0,   165, 255),   # Orange
    'neutral':  (200, 200, 200),   # Light Gray
}

# Camera
CAMERA_INDEX  = 1
FRAME_WIDTH   = 1280
FRAME_HEIGHT  = 720

# Detection
# Set PROCESS_EVERY_N_FRAMES > 1 to skip frames and boost FPS on slow machines.
PROCESS_EVERY_N_FRAMES = 1
MIN_CONFIDENCE = 0.0   # Filter out detections below this score

# Display
HISTORY_SIZE = 60   # Emotion records kept for the stats panel and timeline

# Keyboard controls
QUIT_KEY          = ord('q')
SCREENSHOT_KEY    = ord('s')
RESET_STATS_KEY   = ord('r')
TOGGLE_PANEL_KEY  = ord('p')
TOGGLE_CHART_KEY  = ord('c')

# Paths
BASE_DIR        = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS_DIR        = os.path.join(BASE_DIR, 'logs')
SCREENSHOTS_DIR = os.path.join(BASE_DIR, 'screenshots')
DB_PATH         = os.path.join(BASE_DIR, 'data', 'emotions.db')
EXPORTS_DIR     = os.path.join(BASE_DIR, 'exports')

# Database — log a DB row every N frames (avoids write-per-frame at 25 fps)
DB_LOG_EVERY_N_FRAMES = 15
