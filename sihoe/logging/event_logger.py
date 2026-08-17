"""CSV logger that writes only on transitions into AUTORIZADO."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path

from sihoe.models.states import AuthorizationState
from sihoe.rules.authorization_engine import AuthorizationStatus


FIELDS = (
    "timestamp",
    "protocol",
    "state",
    "person",
    "helmet",
    "boots",
    "specific_resource",
    "verification_mode",
)


class AuthorizationEventLogger:
    def __init__(self, path: Path):
        self.path = path
        self._previous_states: dict[str, AuthorizationState | None] = {}

    def observe(self, status: AuthorizationStatus, verification_mode: str) -> bool:
        previous_state = self._previous_states.get(status.protocol.value)
        transitioned = (
            status.state is AuthorizationState.AUTORIZADO
            and previous_state is not AuthorizationState.AUTORIZADO
        )
        self._previous_states[status.protocol.value] = status.state
        if not transitioned:
            return False

        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not self.path.exists() or self.path.stat().st_size == 0
        with self.path.open("a", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            if write_header:
                writer.writeheader()
            writer.writerow(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "protocol": status.protocol.value,
                    "state": status.state.value,
                    "person": status.person,
                    "helmet": status.helmet,
                    "boots": status.boots,
                    "specific_resource": status.specific_resource,
                    "verification_mode": verification_mode,
                }
            )
        return True
