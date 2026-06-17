"""
debug_emotions.py
-----------------
Shows live emotion scores for every detected face in the terminal.
Use this to calibrate your disgust expression — watch the scores update
as you change your face.

Run:  python debug_emotions.py
Quit: Ctrl+C
"""

import time
import cv2
from src.detector import EmotionDetector
from src.camera   import Camera
from src.config   import CAMERA_INDEX

EMOTIONS_ORDER = ['disgust', 'angry', 'fear', 'sad', 'surprise', 'happy', 'neutral']
BAR_WIDTH = 30


def bar(score: float) -> str:
    filled = round(BAR_WIDTH * score)
    return "[" + "#" * filled + "-" * (BAR_WIDTH - filled) + "]"


def clear_lines(n: int) -> None:
    for _ in range(n):
        print("\033[A\033[K", end="")


def main() -> None:
    detector = EmotionDetector()

    print(f"\nLive emotion scores (camera {CAMERA_INDEX}) -- Ctrl+C to quit\n")
    print("Make a DISGUST face: wrinkle your nose, raise your upper lip, push cheeks up\n")

    header_lines = 2 + len(EMOTIONS_ORDER) + 2
    first = True

    with Camera(index=CAMERA_INDEX) as cam:
        while True:
            frame = cam.read()
            if frame is None:
                continue

            detections = detector.detect(frame)

            if not first:
                clear_lines(header_lines)

            if not detections:
                print("  No face detected -- move closer or improve lighting")
                print()
                for e in EMOTIONS_ORDER:
                    print(f"  {e:<10}  {bar(0.0)}  ---")
                print()
                print(f"  Tip: stay 40-80 cm from camera, face well-lit from the front")
            else:
                det     = detections[0]
                scores  = det["emotions"]
                dominant = det["dominant_emotion"]

                print(f"  Dominant: {dominant.upper():<10}  (confidence {det['confidence']:.0%})")
                print()
                for e in EMOTIONS_ORDER:
                    score    = scores.get(e, 0.0)
                    marker   = " <-- DETECTED" if e == dominant else ""
                    print(f"  {e:<10}  {bar(score)}  {score:5.1%}{marker}")
                print()
                print(f"  Tip: wrinkle nose + raise upper lip + squint slightly = disgust")

            first = False
            time.sleep(0.12)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nStopped.")
