"""Traza observable de una ejecución multiagente.

Cada paso de los agentes (razonamiento, delegación, llamada a herramienta,
regla evaluada, puerta de coordinación...) se emite como un evento. Los eventos
se transmiten en vivo al front por SSE y se guardan para auditar la ejecución.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

Agente = Literal[
    "estudiante", "orquestador", "especialista", "herramienta", "sistema", "coordinacion"
]
TipoEvento = Literal[
    "inicio",
    "mensaje_usuario",
    "intencion",
    "razonamiento",
    "llamada_llm",
    "herramienta",
    "resultado",
    "delegacion",
    "retorno",
    "regla",
    "dictamen",
    "puerta",
    "respuesta",
    "aviso",
    "error",
    "fin",
]

# Precio por millón de tokens (entrada, salida) para estimar el costo de una ejecución.
PRECIOS = {
    "claude-opus-5-5": (4.0, 20.0),
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-2": (8.0, 40.0),
}


@dataclass
class Metricas:
    llamadas_llm: int = 0
    llamadas_herramientas: int = 0
    tokens_entrada: int = 0
    tokens_salida: int = 0
    tokens_cache: int = 0
    costo_usd: float = 0.0
    delegaciones: int = 0
    reglas_evaluadas: int = 0
    duracion_ms: int = 0

    def sumar_uso(self, modelo: str, entrada: int, salida: int, cache: int) -> None:
        self.llamadas_llm += 1
        self.tokens_entrada += entrada
        self.tokens_salida += salida
        self.tokens_cache += cache
        pin, pout = PRECIOS.get(modelo, (4.0, 20.0))
        self.costo_usd = round(
            self.costo_usd + (entrada * pin + cache * pin * 0.05 + salida * pout) / 1_000_000, 5
        )


@dataclass
class Traza:
    sesion: str
    estudiante: str
    modo: str
    id: str = field(default_factory=lambda: "run_" + uuid.uuid4().hex[:10])
    eventos: list[dict[str, Any]] = field(default_factory=list)
    metricas: Metricas = field(default_factory=Metricas)
    cola: asyncio.Queue | None = None
    _t0: float = field(default_factory=time.perf_counter)
    _pila: list[int] = field(default_factory=list)

    def emitir(
        self,
        agente: Agente,
        tipo: TipoEvento,
        titulo: str,
        detalle: str = "",
        datos: Any = None,
        duracion_ms: int | None = None,
        **extra: Any,
    ) -> dict:
        evento = {
            "id": len(self.eventos) + 1,
            "run_id": self.id,
            "t_ms": int((time.perf_counter() - self._t0) * 1000),
            "ts": datetime.now(UTC).isoformat(timespec="milliseconds"),
            "agente": agente,
            "tipo": tipo,
            "titulo": titulo,
            "detalle": detalle,
            "datos": datos,
            "duracion_ms": duracion_ms,
            "padre": self._pila[-1] if self._pila else None,
            "nivel": len(self._pila),
            **extra,
        }
        self.eventos.append(evento)
        if tipo == "herramienta":
            self.metricas.llamadas_herramientas += 1
        elif tipo == "delegacion":
            self.metricas.delegaciones += 1
        elif tipo == "regla":
            self.metricas.reglas_evaluadas += 1
        if self.cola is not None:
            self.cola.put_nowait({"tipo": "evento", "evento": evento})
        return evento

    @contextmanager
    def tramo(self, evento: dict) -> Iterator[None]:
        """Anida los eventos siguientes bajo ``evento`` (p. ej. una delegación)."""
        self._pila.append(evento["id"])
        try:
            yield
        finally:
            self._pila.pop()

    @contextmanager
    def cronometro(self) -> Iterator[dict]:
        marca: dict[str, int] = {}
        t = time.perf_counter()
        try:
            yield marca
        finally:
            marca["ms"] = int((time.perf_counter() - t) * 1000)

    def cerrar(self) -> None:
        self.metricas.duracion_ms = int((time.perf_counter() - self._t0) * 1000)
