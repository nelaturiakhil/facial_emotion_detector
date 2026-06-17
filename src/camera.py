import cv2
import logging
from src.config import CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT

logger = logging.getLogger("emotion_detector")


class Camera:
    """Wraps OpenCV VideoCapture with context-manager support."""

    def __init__(self, index: int = CAMERA_INDEX):
        self.index = index
        self.cap: cv2.VideoCapture | None = None
        self._open()

    def _open(self) -> None:
        # Try MSMF first (reliable on Windows for both built-in and USB cams),
        # fall back to the default backend if MSMF fails.
        self.cap = cv2.VideoCapture(self.index, cv2.CAP_MSMF)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(self.index)
        if not self.cap.isOpened():
            raise RuntimeError(
                f"Cannot open camera at index {self.index}. "
                "Run 'python main.py --list-cameras' to see available indices."
            )
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

        actual_w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        logger.info("Camera %d opened at %dx%d", self.index, actual_w, actual_h)

    def read(self):
        """Return a frame, or None if capture fails."""
        if self.cap is None or not self.cap.isOpened():
            return None
        ret, frame = self.cap.read()
        if not ret:
            logger.warning("Failed to grab frame from camera %d", self.index)
            return None
        return frame

    def release(self) -> None:
        if self.cap and self.cap.isOpened():
            self.cap.release()
            logger.info("Camera %d released", self.index)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.release()
