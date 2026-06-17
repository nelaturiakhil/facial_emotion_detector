"""
Real-Time Facial Emotion Detector
----------------------------------
Entry point. Wires Camera → EmotionDetector → Display in a tight loop.

Controls:
  Q  – quit
  S  – save screenshot
  R  – reset emotion statistics
  P  – toggle stats panel
  C  – toggle per-face score bars
"""

import sys
import argparse
import cv2

from src.logger   import setup_logger
from src.camera   import Camera
from src.detector import EmotionDetector
from src.display  import Display
from src.database import Database
from src.config   import (
    QUIT_KEY, SCREENSHOT_KEY, RESET_STATS_KEY,
    TOGGLE_PANEL_KEY, TOGGLE_CHART_KEY,
    DB_LOG_EVERY_N_FRAMES, CAMERA_INDEX,
)


def _list_cameras() -> None:
    backends = [
        ("MSMF (default)", cv2.CAP_MSMF),
        ("DirectShow",     cv2.CAP_DSHOW),
    ]
    print("\nScanning for available cameras...\n")
    found = False
    for backend_name, backend in backends:
        print(f"  Backend: {backend_name}")
        for i in range(5):
            cap = cv2.VideoCapture(i, backend)
            if cap.isOpened():
                w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                print(f"    [index {i}]  {w}x{h}")
                found = True
                cap.release()
        print()
    if not found:
        print("  No cameras found. Make sure the webcam is plugged in.")
    print("Use:  python main.py --camera <index>\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Real-Time Facial Emotion Detector")
    parser.add_argument("--camera", type=int, default=None,
                        help="Camera index to use (default: 0 built-in, 1+ for external)")
    parser.add_argument("--list-cameras", action="store_true",
                        help="Scan and list all available cameras, then exit")
    args = parser.parse_args()

    if args.list_cameras:
        _list_cameras()
        sys.exit(0)

    camera_index = args.camera if args.camera is not None else CAMERA_INDEX

    logger = setup_logger()
    logger.info("=== Real-Time Emotion Detector starting ===")

    print("\n+--------------------------------------+")
    print("|   Real-Time Facial Emotion Detector  |")
    print("+--------------------------------------+")
    print("|  Q  Quit            S  Screenshot    |")
    print("|  R  Reset stats     P  Toggle panel  |")
    print("|  C  Toggle chart                     |")
    print("+--------------------------------------+\n")
    print(f"  Using camera index: {camera_index}  (tip: --list-cameras to see all)\n")

    display = Display()
    db      = Database()
    session_id  = db.start_session(camera_index)
    frame_count = 0

    try:
        with Camera(index=camera_index) as cam:
            detector = EmotionDetector()
            logger.info("All systems ready – entering capture loop")

            while True:
                frame = cam.read()
                if frame is None:
                    logger.error("Frame capture failed; stopping.")
                    break

                detections  = detector.detect(frame)
                output      = display.render(frame, detections)
                display.show(output)

                frame_count += 1
                if frame_count % DB_LOG_EVERY_N_FRAMES == 0:
                    db.log_detections(session_id, detections)

                key = cv2.waitKey(1) & 0xFF
                if   key == QUIT_KEY:          break
                elif key == SCREENSHOT_KEY:    display.screenshot(output)
                elif key == RESET_STATS_KEY:   display.reset_stats();  print("  [Stats] Reset")
                elif key == TOGGLE_PANEL_KEY:  display.toggle_panel()
                elif key == TOGGLE_CHART_KEY:  display.toggle_chart()

    except RuntimeError as exc:
        logger.error("Startup error: %s", exc)
        print(f"\n[ERROR] {exc}")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Stopped by keyboard interrupt")
        print("\n  [Stopped] Ctrl+C")
    finally:
        db.end_session(session_id)
        db.close()
        display.destroy()
        logger.info("=== Detector shut down ===")


if __name__ == "__main__":
    main()
