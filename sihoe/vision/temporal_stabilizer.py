"""Small consecutive-frame filter for visual requirements."""

from __future__ import annotations


class ConsecutiveFrameStabilizer:
    """Marks a label present only after N consecutive positive frames."""

    def __init__(self, required_frames: int = 3, labels=("person", "helmet", "boots")):
        if required_frames < 1:
            raise ValueError("required_frames debe ser al menos 1")
        self.required_frames = required_frames
        self.labels = tuple(labels)
        self._counts = {label: 0 for label in self.labels}

    def update(self, detected_labels: set[str]) -> dict[str, bool]:
        values = {}
        for label in self.labels:
            negative_label = f"no_{label}"
            positive = label in detected_labels and negative_label not in detected_labels
            self._counts[label] = min(self.required_frames, self._counts[label] + 1) if positive else 0
            values[label] = self._counts[label] >= self.required_frames
        return values

    def reset(self) -> None:
        for label in self.labels:
            self._counts[label] = 0

