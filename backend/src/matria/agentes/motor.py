"""Fachada del sistema multiagente: ejecuta un turno de conversación completo."""

from __future__ import annotations

import asyncio
from typing import Any

import anthropic

from ..config import Config
from ..servicios import ServicioMatricula
from .claude import RuntimeClaude
from .herramientas import Contexto
from .simulado import RuntimeSimulado
from .traza import Traza


class Asistente:
    def __init__(self, cfg: Config, servicio: ServicioMatricula) -> None:
        self.cfg = cfg
        self.servicio = servicio
        self.simulado = RuntimeSimulado()
        self._claude: RuntimeClaude | None = None

    @property
    def claude(self) -> RuntimeClaude:
        if self._claude is None:
            self._claude = RuntimeClaude(self.cfg)
        return self._claude

    def modos_disponibles(self) -> list[str]:
        return ["claude", "simulado"] if self.cfg.credenciales else ["simulado"]

    def resolver_modo(self, pedido: str | None) -> str:
        modo = pedido or self.cfg.modo_efectivo
        if modo == "claude" and not self.cfg.credenciales:
            return "simulado"
        return modo if modo in ("claude", "simulado") else "simulado"

    async def ejecutar_turno(
        self,
        sesion: str,
        estudiante: str,
        mensaje: str,
        modo: str | None = None,
        cola: asyncio.Queue | None = None,
    ) -> dict[str, Any]:
        modo = self.resolver_modo(modo)
        traza = Traza(sesion=sesion, estudiante=estudiante, modo=modo, cola=cola)
        ctx = Contexto(
            estudiante=estudiante, servicio=self.servicio, traza=traza, mensaje_usuario=mensaje
        )
        etiqueta = f"Claude · {self.cfg.modelo}" if modo == "claude" else "Simulado (sin LLM)"
        traza.emitir(
            "sistema",
            "inicio",
            "Nueva ejecución",
            etiqueta,
            datos={"modo": modo, "modelo": self.cfg.modelo if modo == "claude" else None},
        )
        traza.emitir("estudiante", "mensaje_usuario", "Mensaje del estudiante", mensaje)

        try:
            if modo == "claude":
                try:
                    texto = await self.claude.turno(ctx, sesion, self.servicio.repo)
                except (
                    anthropic.AuthenticationError,
                    anthropic.PermissionDeniedError,
                    anthropic.APIConnectionError,
                    anthropic.NotFoundError,
                ) as e:
                    traza.emitir(
                        "sistema",
                        "aviso",
                        "Claude no disponible",
                        f"{type(e).__name__}: se continúa en modo simulado.",
                    )
                    self.claude.olvidar(sesion)
                    traza.modo = "simulado"
                    texto = await self.simulado.turno(ctx, sesion, self.servicio.repo)
            else:
                texto = await self.simulado.turno(ctx, sesion, self.servicio.repo)
        except anthropic.RateLimitError:
            traza.emitir(
                "sistema",
                "error",
                "Límite de uso de la API",
                "Se alcanzó el límite de solicitudes; intenta en unos segundos.",
            )
            texto = "Estoy recibiendo muchas consultas en este momento. Intenta de nuevo en unos segundos."
        except anthropic.APIStatusError as e:
            traza.emitir("sistema", "error", f"Error de la API ({e.status_code})", str(e.message))
            texto = "Tuve un problema técnico al procesar tu consulta. Intenta nuevamente."

        traza.emitir("orquestador", "respuesta", "Respuesta al estudiante", texto)
        traza.cerrar()
        traza.emitir(
            "sistema",
            "fin",
            "Fin de la ejecución",
            f"{traza.metricas.duracion_ms} ms",
            datos=vars(traza.metricas),
        )
        final = {
            "run_id": traza.id,
            "modo": traza.modo,
            "texto": texto,
            "adjuntos": ctx.adjuntos,
            "propuesta_id": ctx.propuesta_id,
            "metricas": vars(traza.metricas),
        }
        self.servicio.repo.guardar_run(
            {
                "id": traza.id,
                "sesion": sesion,
                "estudiante": estudiante,
                "modo": traza.modo,
                "mensaje": mensaje,
                "eventos": traza.eventos,
                "final": final,
                "metricas": vars(traza.metricas),
                "creada": traza.eventos[0]["ts"],
            }
        )
        if cola is not None:
            cola.put_nowait({"tipo": "final", "final": final})
        return final

    def olvidar_sesion(self, sesion: str) -> None:
        if self._claude:
            self._claude.olvidar(sesion)
