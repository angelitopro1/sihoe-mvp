"""Explicit manual MVP adapter for task-specific resources."""

from sihoe.models.states import Protocol


class ManualResourceVerifier:
    verification_mode = "MANUAL_MVP"

    def __init__(self):
        self._confirmed = {protocol: False for protocol in Protocol}

    def toggle(self, protocol: Protocol) -> bool:
        self._confirmed[protocol] = not self._confirmed[protocol]
        return self._confirmed[protocol]

    def is_confirmed(self, protocol: Protocol) -> bool:
        return self._confirmed[protocol]

    def confirmations(self) -> dict[str, bool]:
        return {protocol.resource_key: value for protocol, value in self._confirmed.items()}
