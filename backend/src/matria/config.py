"""Configuración por variables de entorno."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _hay_credenciales() -> bool:
    if os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"):
        return True
    # Perfil creado con `ant auth login` (el SDK lo resuelve automáticamente).
    return (Path.home() / ".config" / "anthropic").exists()


@dataclass(frozen=True)
class Config:
    modo: str  # auto | claude | simulado
    modelo: str
    esfuerzo_orquestador: str
    esfuerzo_especialista: str
    fallbacks: bool
    db: str
    cors: list[str]
    credenciales: bool

    @property
    def modo_efectivo(self) -> str:
        if self.modo == "auto":
            return "claude" if self.credenciales else "simulado"
        return self.modo


def cargar() -> Config:
    raiz = Path(__file__).resolve().parents[2]
    return Config(
        modo=os.getenv("MATRIA_MODO", "auto").lower(),
        modelo=os.getenv("MATRIA_MODELO", "claude-opus-5-5"),
        esfuerzo_orquestador=os.getenv("MATRIA_ESFUERZO_ORQUESTADOR", "low"),
        esfuerzo_especialista=os.getenv("MATRIA_ESFUERZO_ESPECIALISTA", "medium"),
        fallbacks=os.getenv("MATRIA_FALLBACKS", "1") == "1",
        db=os.getenv("MATRIA_DB", str(raiz / "var" / "matria.db")),
        cors=os.getenv("MATRIA_CORS", "http://localhost:5173,http://127.0.0.1:5173").split(","),
        credenciales=_hay_credenciales(),
    )
