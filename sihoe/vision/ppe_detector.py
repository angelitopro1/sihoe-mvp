"""Thin, CPU-only adapter around the pretrained PPE detector."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
from ultralytics import YOLO


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    box: tuple[int, int, int, int]


class PPEDetector:
    LABEL_ALIASES = {
        "person": "person",
        "helmet": "helmet",
        "hardhat": "helmet",
        "boots": "boots",
        "boot": "boots",
        "no_helmet": "no_helmet",
        "no-helmet": "no_helmet",
        "no_boots": "no_boots",
        "no-boots": "no_boots",
    }

    def __init__(self, model_path: Path, confidence: float = 0.42, image_size: int = 640):
        self.model = YOLO(str(model_path))
        self.confidence = confidence
        self.image_size = image_size
        self.class_names = {int(k): str(v) for k, v in self.model.names.items()}
        normalized = {self.normalize_label(name) for name in self.class_names.values()}
        self.available_requirements = {item for item in ("person", "helmet", "boots") if item in normalized}

    @classmethod
    def normalize_label(cls, label: str) -> str:
        key = label.strip().lower().replace(" ", "_")
        return cls.LABEL_ALIASES.get(key, key)

    def detect(self, frame) -> list[Detection]:
        result = self.model.predict(
            source=frame,
            conf=self.confidence,
            imgsz=self.image_size,
            device="cpu",
            verbose=False,
        )[0]
        detections: list[Detection] = []
        if result.boxes is None:
            return detections
        for box in result.boxes:
            class_id = int(box.cls.item())
            coords = tuple(int(value) for value in box.xyxy[0].tolist())
            detections.append(Detection(self.normalize_label(result.names[class_id]), float(box.conf.item()), coords))
        return detections

    @staticmethod
    def draw(frame, detections: list[Detection]) -> None:
        colors = {"person": (255, 190, 60), "helmet": (70, 220, 80), "boots": (80, 210, 230)}
        for detection in detections:
            x1, y1, x2, y2 = detection.box
            color = colors.get(detection.label, (190, 160, 90))
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            caption = f"{detection.label} {detection.confidence:.0%}"
            cv2.putText(frame, caption, (x1, max(20, y1 - 7)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

