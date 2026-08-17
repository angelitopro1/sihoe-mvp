"""Authorization states planned for the complete SIHOE flow."""

from enum import Enum


class AuthorizationState(str, Enum):
    NO_IDENTIFICADO = "NO_IDENTIFICADO"
    EPP_INCOMPLETO = "EPP_INCOMPLETO"
    EPP_APROBADO = "EPP_APROBADO"
    RECURSOS_INCOMPLETOS = "RECURSOS_INCOMPLETOS"
    AUTORIZADO = "AUTORIZADO"

