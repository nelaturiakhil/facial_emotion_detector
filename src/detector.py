import logging
from typing import List, Dict

import cv2
import numpy as np
import onnxruntime as ort

from src.config import PROCESS_EVERY_N_FRAMES, MIN_CONFIDENCE
from src.model_utils import ensure_model

logger = logging.getLogger("emotion_detector")

# FER+ model outputs 8 classes — map them to our 7 display labels
_FERPLUS_LABELS = [
    "neutral", "happiness", "surprise", "sadness",
    "anger", "disgust", "fear", "contempt",
]
_LABEL_MAP = {
    "neutral":   "neutral",
    "happiness": "happy",
    "surprise":  "surprise",
    "sadness":   "sad",
    "anger":     "angry",
    "disgust":   "disgust",
    "fear":      "fear",
    "contempt":  "disgust",   # merge contempt into disgust
}


def _softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max())
    return e / e.sum()


class EmotionDetector:
    """
    Face detection  → OpenCV Haar Cascade  (fast, no extra download)
    Emotion scoring → FER+ ONNX model via onnxruntime  (no TF / PyTorch needed)
    """

    def __init__(self):
        # Face detector
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self._face_cascade = cv2.CascadeClassifier(cascade_path)
        if self._face_cascade.empty():
            raise RuntimeError(
                "OpenCV Haar Cascade not found. Reinstall opencv-python."
            )

        # Emotion ONNX session
        model_path = ensure_model()
        logger.info("Loading ONNX emotion model from %s", model_path)
        self._session    = ort.InferenceSession(model_path,
                                                providers=["CPUExecutionProvider"])
        self._input_name = self._session.get_inputs()[0].name
        logger.info("ONNX session ready (input: %s)", self._input_name)

        # CLAHE enhances local contrast — critical for subtle expressions like disgust
        self._clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

        self._frame_idx = 0
        self._cached: List[Dict] = []

    def detect(self, frame: np.ndarray) -> List[Dict]:
        """
        Detect faces and classify emotions.

        Returns a list of dicts:
            {
                "box":              (x, y, w, h),
                "emotions":         {"happy": 0.85, "neutral": 0.10, ...},
                "dominant_emotion": "happy",
                "confidence":       0.85,
            }
        """
        self._frame_idx += 1
        if self._frame_idx % PROCESS_EVERY_N_FRAMES != 0:
            return self._cached

        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self._face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(48, 48)
        )

        fh, fw = gray.shape[:2]
        results = []
        for (x, y, w, h) in (faces if len(faces) else []):
            try:
                # Expand the crop by 15% on each side so the model sees the full
                # face including chin and forehead — important for disgust / surprise
                pad  = int(0.15 * min(w, h))
                x1   = max(0,  x - pad)
                y1   = max(0,  y - pad)
                x2   = min(fw, x + w + pad)
                y2   = min(fh, y + h + pad)
                emotions = self._classify(gray[y1:y2, x1:x2])
            except Exception as exc:
                logger.warning("Emotion classification failed for face: %s", exc)
                continue

            dominant   = max(emotions, key=emotions.get)
            confidence = emotions[dominant]
            if confidence < MIN_CONFIDENCE:
                continue

            results.append({
                "box":              (int(x), int(y), int(w), int(h)),
                "emotions":         emotions,
                "dominant_emotion": dominant,
                "confidence":       confidence,
            })

        self._cached = results
        return results

    def _classify(self, face_gray: np.ndarray) -> Dict[str, float]:
        face = cv2.resize(face_gray, (64, 64))
        face = self._clahe.apply(face)                     # enhance local contrast
        blob = face.astype(np.float32)[np.newaxis, np.newaxis, :, :]  # (1,1,64,64)

        logits = self._session.run(None, {self._input_name: blob})[0][0]
        scores = _softmax(logits)

        # Merge the 8 FER+ classes → 7 display labels
        emotions: Dict[str, float] = {}
        for label, score in zip(_FERPLUS_LABELS, scores.tolist()):
            mapped = _LABEL_MAP[label]
            emotions[mapped] = emotions.get(mapped, 0.0) + score

        return emotions
