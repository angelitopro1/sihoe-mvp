"""Visual-only face presence scanner using OpenCV's bundled Haar cascade."""

from __future__ import annotations

import math

import cv2


class FaceScanner:
    """Detects face regions; it does not identify people or create biometrics."""

    def __init__(self):
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self._cascade = cv2.CascadeClassifier(cascade_path)
        if self._cascade.empty():
            raise RuntimeError("No se pudo cargar el Haar Cascade facial de OpenCV")

    def detect(self, frame) -> list[tuple[int, int, int, int]]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        boxes = self._cascade.detectMultiScale(
            gray,
            scaleFactor=1.12,
            minNeighbors=5,
            minSize=(70, 70),
        )
        return [tuple(int(value) for value in box) for box in boxes]

    @staticmethod
    def draw(frame, faces: list[tuple[int, int, int, int]], tick: int) -> None:
        """Draw a decorative scanner overlay without claiming recognition."""
        for x, y, width, height in faces:
            color = (255, 220, 40)
            corner = max(16, width // 6)
            # Bracket corners leave the video visible and read well on stage.
            for x1, y1, x2, y2 in (
                (x, y, x + corner, y), (x, y, x, y + corner),
                (x + width, y, x + width - corner, y), (x + width, y, x + width, y + corner),
                (x, y + height, x + corner, y + height), (x, y + height, x, y + height - corner),
                (x + width, y + height, x + width - corner, y + height),
                (x + width, y + height, x + width, y + height - corner),
            ):
                cv2.line(frame, (x1, y1), (x2, y2), color, 2)

            scan_y = y + (tick * 5) % max(1, height)
            cv2.line(frame, (x + 5, scan_y), (x + width - 5, scan_y), (80, 255, 170), 1)
            for row in range(1, 4):
                for column in range(1, 4):
                    px = x + column * width // 4
                    py = y + row * height // 4
                    radius = 2 + int(abs(math.sin((tick + row + column) * 0.15)) * 2)
                    cv2.circle(frame, (px, py), radius, color, -1)

            cv2.putText(frame, "ROSTRO DETECTADO", (x, max(22, y - 12)), cv2.FONT_HERSHEY_SIMPLEX, 0.52, color, 2)
            cv2.putText(frame, "ANALISIS VISUAL MVP", (x, y + height + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.43, color, 1)
