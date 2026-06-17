import os
import time
import logging
from collections import deque
from datetime import datetime
from typing import List, Dict

import cv2
import numpy as np

from src.config import (
    EMOTION_COLORS, EMOTIONS,
    HISTORY_SIZE, SCREENSHOTS_DIR,
)

logger = logging.getLogger("emotion_detector")

_FONT       = cv2.FONT_HERSHEY_SIMPLEX
_FONT_BOLD  = cv2.FONT_HERSHEY_DUPLEX


class Display:
    """Handles all rendering: bounding boxes, labels, stats panel, timeline, FPS."""

    def __init__(self, window_name: str = "Real-Time Emotion Detector"):
        self.window_name = window_name

        self.emotion_history: deque[str] = deque(maxlen=HISTORY_SIZE)
        self.emotion_counts: Dict[str, int] = {e: 0 for e in EMOTIONS}

        self.show_panel   = False
        self.show_chart   = False
        self._fps         = 0.0
        self._frame_times: deque[float] = deque(maxlen=30)

        os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.window_name, 1280, 720)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def render(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        self._tick_fps()
        out = frame.copy()

        for det in detections:
            self._draw_face_box(out, det)
            if self.show_chart:
                self._draw_score_bars(out, det)
            self.emotion_history.append(det["dominant_emotion"])
            self.emotion_counts[det["dominant_emotion"]] += 1

        if not detections:
            self._draw_no_face_notice(out)

        self._draw_hud(out, len(detections))

        if self.show_panel:
            self._draw_stats_panel(out)

        self._draw_emotion_timeline(out)
        self._draw_controls_hint(out)

        return out

    def show(self, frame: np.ndarray) -> None:
        cv2.imshow(self.window_name, frame)

    def screenshot(self, frame: np.ndarray) -> None:
        ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(SCREENSHOTS_DIR, f"emotion_{ts}.png")
        cv2.imwrite(path, frame)
        logger.info("Screenshot saved → %s", path)
        print(f"  [Screenshot] {path}")

    def reset_stats(self) -> None:
        self.emotion_history.clear()
        self.emotion_counts = {e: 0 for e in EMOTIONS}
        logger.info("Emotion stats reset")

    def toggle_panel(self)  -> None: self.show_panel = not self.show_panel
    def toggle_chart(self)  -> None: self.show_chart = not self.show_chart

    def destroy(self) -> None:
        cv2.destroyAllWindows()

    # ------------------------------------------------------------------
    # Internal rendering helpers
    # ------------------------------------------------------------------

    def _tick_fps(self) -> None:
        now = time.perf_counter()
        self._frame_times.append(now)
        if len(self._frame_times) > 1:
            span = self._frame_times[-1] - self._frame_times[0] + 1e-9
            self._fps = (len(self._frame_times) - 1) / span

    def _draw_face_box(self, frame: np.ndarray, det: Dict) -> None:
        x, y, w, h = det["box"]
        emotion     = det["dominant_emotion"]
        color       = EMOTION_COLORS.get(emotion, (220, 220, 220))

        # Main rectangle
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)

        # Corner accent lines for a modern look
        L = 18
        for (cx, cy, sx, sy) in [(x, y, 1, 1), (x+w, y, -1, 1),
                                  (x, y+h, 1, -1), (x+w, y+h, -1, -1)]:
            cv2.line(frame, (cx, cy), (cx + sx * L, cy), color, 3)
            cv2.line(frame, (cx, cy), (cx, cy + sy * L), color, 3)

        # Emotion label
        label = emotion.upper()
        (tw, th), _ = cv2.getTextSize(label, _FONT_BOLD, 0.65, 1)
        ly = max(y - 8, th + 8)
        cv2.rectangle(frame, (x, ly - th - 6), (x + tw + 10, ly + 4), color, -1)
        lum        = 0.299 * color[2] + 0.587 * color[1] + 0.114 * color[0]
        text_color = (0, 0, 0) if lum > 128 else (255, 255, 255)
        cv2.putText(frame, label, (x + 5, ly - 2), _FONT_BOLD, 0.65, text_color, 1)

        # Bounding box coordinates below the box
        coords = f"x:{x} y:{y} w:{w} h:{h}"
        cv2.putText(frame, coords, (x, y + h + 16), _FONT, 0.45, color, 1)

    def _draw_score_bars(self, frame: np.ndarray, det: Dict) -> None:
        """Mini horizontal bar chart beside each face box."""
        x, y, w, _ = det["box"]
        emotions    = det["emotions"]

        bx = x + w + 10
        if bx + 160 > frame.shape[1]:
            bx = x - 165
        if bx < 0:
            return

        bar_w, bar_h, gap = 100, 13, 3

        for i, (emo, score) in enumerate(
            sorted(emotions.items(), key=lambda kv: -kv[1])
        ):
            by    = y + i * (bar_h + gap)
            if by + bar_h > frame.shape[0]:
                break
            color = EMOTION_COLORS.get(emo, (150, 150, 150))
            fill  = int(bar_w * score)

            cv2.rectangle(frame, (bx, by), (bx + bar_w, by + bar_h), (40, 40, 40), -1)
            if fill > 0:
                cv2.rectangle(frame, (bx, by), (bx + fill, by + bar_h), color, -1)
            cv2.rectangle(frame, (bx, by), (bx + bar_w, by + bar_h), (90, 90, 90), 1)
            cv2.putText(frame, f"{emo[:3].upper()} {score:.0%}",
                        (bx + bar_w + 4, by + bar_h - 1),
                        _FONT, 0.38, (210, 210, 210), 1)

    def _draw_no_face_notice(self, frame: np.ndarray) -> None:
        h, w = frame.shape[:2]
        msg  = "No face detected"
        (tw, th), _ = cv2.getTextSize(msg, _FONT_BOLD, 1.0, 2)
        cv2.putText(frame, msg, ((w - tw) // 2, (h + th) // 2),
                    _FONT_BOLD, 1.0, (0, 100, 255), 2)

    def _draw_hud(self, frame: np.ndarray, face_count: int) -> None:
        cv2.putText(frame, f"FPS: {self._fps:5.1f}", (10, 30),
                    _FONT, 0.75, (0, 230, 0), 2)
        cv2.putText(frame, f"Faces: {face_count}", (10, 60),
                    _FONT, 0.75, (0, 230, 0), 2)

    def _draw_stats_panel(self, frame: np.ndarray) -> None:
        """Sidebar panel showing cumulative emotion distribution."""
        if not any(self.emotion_counts.values()):
            return

        h, w       = frame.shape[:2]
        panel_w    = 185
        row_h      = 26
        panel_h    = len(EMOTIONS) * row_h + 44
        px, py     = w - panel_w - 10, 10

        overlay = frame.copy()
        cv2.rectangle(overlay, (px, py), (px + panel_w, py + panel_h), (18, 18, 18), -1)
        cv2.addWeighted(overlay, 0.78, frame, 0.22, 0, frame)
        cv2.rectangle(frame, (px, py), (px + panel_w, py + panel_h), (70, 70, 70), 1)

        cv2.putText(frame, "EMOTION STATS", (px + 8, py + 20),
                    _FONT, 0.48, (200, 200, 200), 1)

        total = max(sum(self.emotion_counts.values()), 1)
        sorted_emos = sorted(self.emotion_counts.items(), key=lambda kv: -kv[1])

        for i, (emo, cnt) in enumerate(sorted_emos):
            ey    = py + 36 + i * row_h
            pct   = cnt / total
            color = EMOTION_COLORS.get(emo, (150, 150, 150))
            fill  = int((panel_w - 18) * pct)

            cv2.rectangle(frame, (px + 9, ey), (px + 9 + fill, ey + 14), color, -1)
            cv2.rectangle(frame, (px + 9, ey), (px + panel_w - 9, ey + 14), (70, 70, 70), 1)
            cv2.putText(frame, f"{emo:<8} {pct:4.0%}",
                        (px + 11, ey + 11), _FONT, 0.38, (230, 230, 230), 1)

    def _draw_emotion_timeline(self, frame: np.ndarray) -> None:
        """Colored block strip at the bottom showing recent emotion sequence."""
        if not self.emotion_history:
            return

        h, w     = frame.shape[:2]
        strip_h  = 10
        strip_y  = h - 24
        block_w  = max(3, w // len(self.emotion_history))

        for i, emo in enumerate(self.emotion_history):
            bx    = i * block_w
            color = EMOTION_COLORS.get(emo, (120, 120, 120))
            cv2.rectangle(frame, (bx, strip_y),
                          (bx + block_w - 1, strip_y + strip_h), color, -1)

    def _draw_controls_hint(self, frame: np.ndarray) -> None:
        h = frame.shape[0]
        hint = "[Q] Quit  [S] Screenshot  [R] Reset  [P] Panel  [C] Chart"
        cv2.putText(frame, hint, (10, h - 10), _FONT, 0.42, (130, 130, 130), 1)
