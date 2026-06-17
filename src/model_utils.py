"""
Downloads the FER+ emotion ONNX model on first run and caches it in models/.

FER+ model (ONNX Model Zoo):
  Input : (1, 1, 64, 64)  float32   — grayscale face, pixel values 0-255
  Output: (1, 8)           float32   — raw logits for 8 emotions
  Labels: neutral, happiness, surprise, sadness, anger, disgust, fear, contempt
"""

import os
import urllib.request
import logging

logger = logging.getLogger("emotion_detector")

_BASE    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR  = os.path.join(_BASE, "models")
MODEL_FILE = "emotion-ferplus-8.onnx"
MODEL_PATH = os.path.join(MODEL_DIR, MODEL_FILE)

# Primary: GitHub LFS mirror  (most reliable)
# Fallback: raw GitHub path
_URLS = [
    "https://media.githubusercontent.com/media/onnx/models/main/validated/"
    "vision/body_analysis/emotion_ferplus/model/emotion-ferplus-8.onnx",
    "https://github.com/onnx/models/raw/main/validated/"
    "vision/body_analysis/emotion_ferplus/model/emotion-ferplus-8.onnx",
]


def _download(url: str, dest: str) -> bool:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as f:
            total = int(resp.headers.get("Content-Length", 0))
            downloaded = 0
            chunk = 65536
            while True:
                data = resp.read(chunk)
                if not data:
                    break
                f.write(data)
                downloaded += len(data)
                if total:
                    pct = downloaded * 100 // total
                    print(f"\r  [Model] Downloading... {pct}%", end="", flush=True)
        print()
        return True
    except Exception as exc:
        logger.warning("Download failed from %s: %s", url, exc)
        return False


def ensure_model() -> str:
    """Return the local path to the ONNX model, downloading it if necessary."""
    os.makedirs(MODEL_DIR, exist_ok=True)

    if os.path.exists(MODEL_PATH) and os.path.getsize(MODEL_PATH) > 100_000:
        return MODEL_PATH

    print("  [Model] Emotion model not found — downloading (~2.9 MB)...")
    logger.info("Downloading FER+ ONNX model...")

    for url in _URLS:
        if _download(url, MODEL_PATH):
            logger.info("Model saved to %s", MODEL_PATH)
            return MODEL_PATH
        if os.path.exists(MODEL_PATH):
            os.remove(MODEL_PATH)

    raise RuntimeError(
        "Could not download the emotion model automatically.\n"
        "Please download it manually from:\n"
        "  https://github.com/onnx/models/tree/main/validated/vision/"
        "body_analysis/emotion_ferplus\n"
        f"and save it to: {MODEL_PATH}"
    )
