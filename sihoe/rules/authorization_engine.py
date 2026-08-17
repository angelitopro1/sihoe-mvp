"""Deterministic staged authorization rules."""

from __future__ import annotations

from dataclasses import dataclass

from sihoe.models.states import AuthorizationState, Protocol


@dataclass(frozen=True)
class AuthorizationStatus:
    protocol: Protocol
    person: bool
    helmet: bool
    boots: bool
    specific_resource: bool
    state: AuthorizationState
    message: str
    missing: tuple[str, ...]
    color: tuple[int, int, int]


class AuthorizationEngine:
    def evaluate(
        self,
        protocol: Protocol,
        visual: dict[str, bool],
        resources: dict[str, bool],
    ) -> AuthorizationStatus:
        person = visual.get("person", False)
        helmet = visual.get("helmet", False)
        boots = visual.get("boots", False)
        specific_resource = resources.get(protocol.resource_key, False)

        if not person:
            return AuthorizationStatus(
                protocol, False, helmet, boots, specific_resource,
                AuthorizationState.NO_IDENTIFICADO, "NO IDENTIFICADO", ("persona",), (0, 190, 255),
            )

        missing = []
        if not helmet:
            missing.append("casco")
        if not boots:
            missing.append("botas")
        if missing:
            return AuthorizationStatus(
                protocol, True, helmet, boots, specific_resource,
                AuthorizationState.EPP_INCOMPLETO, "EPP INCOMPLETO", tuple(missing), (30, 50, 230),
            )

        if not specific_resource:
            return AuthorizationStatus(
                protocol, True, True, True, False,
                AuthorizationState.RECURSOS_INCOMPLETOS, "RECURSOS INCOMPLETOS",
                (protocol.resource_label.lower(),), (0, 190, 255),
            )

        return AuthorizationStatus(
            protocol, True, True, True, True,
            AuthorizationState.AUTORIZADO, "OPERARIO HABILITADO", (), (40, 210, 70),
        )
