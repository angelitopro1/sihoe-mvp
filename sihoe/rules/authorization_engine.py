"""Phase-1 PPE rules. Resource authorization is intentionally deferred."""

from __future__ import annotations

from dataclasses import dataclass

from sihoe.models.states import AuthorizationState
from sihoe.vision.ppe_detector import Detection


@dataclass(frozen=True)
class PPEStatus:
    person: bool
    helmet: bool
    boots: bool | None
    state: AuthorizationState
    message: str
    missing: tuple[str, ...]
    color: tuple[int, int, int]


class AuthorizationEngine:
    def __init__(self, available_requirements: set[str]):
        self.available = available_requirements

    def evaluate_ppe(self, detections: list[Detection]) -> PPEStatus:
        labels = {item.label for item in detections}
        person = "person" in labels
        helmet = "helmet" in labels and "no_helmet" not in labels
        boots = None if "boots" not in self.available else "boots" in labels and "no_boots" not in labels

        if not person:
            return PPEStatus(False, helmet, boots, AuthorizationState.NO_IDENTIFICADO, "NO IDENTIFICADO", ("persona",), (70, 180, 255))

        missing = []
        if not helmet:
            missing.append("casco")
        if boots is False:
            missing.append("calzado")
        if missing:
            return PPEStatus(True, helmet, boots, AuthorizationState.EPP_INCOMPLETO, "EPP INCOMPLETO", tuple(missing), (60, 90, 245))
        return PPEStatus(True, helmet, boots, AuthorizationState.EPP_APROBADO, "EPP APROBADO", (), (80, 220, 100))

