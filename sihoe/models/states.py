"""Domain states and protocols for SIHOE authorization."""

from enum import Enum


class AuthorizationState(str, Enum):
    NO_IDENTIFICADO = "NO_IDENTIFICADO"
    EPP_INCOMPLETO = "EPP_INCOMPLETO"
    EPP_APROBADO = "EPP_APROBADO"
    RECURSOS_INCOMPLETOS = "RECURSOS_INCOMPLETOS"
    AUTORIZADO = "AUTORIZADO"


class Protocol(str, Enum):
    MANTENIMIENTO = "MANTENIMIENTO"
    SOLDADURA = "SOLDADURA"

    @property
    def resource_key(self) -> str:
        return "toolbox" if self is Protocol.MANTENIMIENTO else "welding_helmet"

    @property
    def resource_label(self) -> str:
        return "Caja de herramientas" if self is Protocol.MANTENIMIENTO else "Mascara de soldar"

    @property
    def toggle_key(self) -> str:
        return "T" if self is Protocol.MANTENIMIENTO else "W"

