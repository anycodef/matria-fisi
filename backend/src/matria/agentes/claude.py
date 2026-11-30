"""Runtime con Claude: bucle agéntico manual (Messages API + tool use).

Se usa un bucle propio (y no el tool runner) porque cada paso debe emitirse a la
traza en vivo y la delegación al especialista es un sub-agente anidado con su
propia conversación, herramientas y nivel de esfuerzo.
"""

from __future__ import annotations

from typing import Any

import anthropic

from ..config import Config
from ..persistencia import Repositorio
from . import herramientas as H
from . import prompts
from .herramientas import Contexto, Herramienta

MAX_ITER_ORQUESTADOR = 8
MAX_ITER_ESPECIALISTA = 12


class RuntimeClaude:
    def __init__(self, cfg: Config, cliente: anthropic.AsyncAnthropic | None = None) -> None:
        self.cfg = cfg
        self.cliente = cliente or anthropic.AsyncAnthropic(max_retries=2)
        # Historial completo (incluye bloques de razonamiento y herramientas) por sesión.
        self.sesiones: dict[str, list[dict[str, Any]]] = {}

    # ------------------------------------------------------------- API pública
    async def turno(self, ctx: Contexto, sesion: str, repo: Repositorio) -> str:
        mensajes = self.sesiones.setdefault(sesion, [])
        contenido: list[dict] = []
        if not mensajes:
            exp = ctx.servicio.expediente(ctx.estudiante)
            contenido.append(
                {
                    "type": "text",
                    "text": (
                        f"[Contexto de sesión] Estudiante: {exp.nombre} (código {exp.codigo}), "
                        f"{exp.escuela}, ciclo {exp.ciclo_relativo}. Periodo de matrícula: "
                        f"{ctx.cat.periodo}."
                    ),
                }
            )
        contenido.append({"type": "text", "text": ctx.mensaje_usuario})
        mensajes.append({"role": "user", "content": contenido})
        return await self._bucle(
            "orquestador",
            prompts.ORQUESTADOR,
            H.ORQUESTADOR,
            mensajes,
            ctx,
            self.cfg.esfuerzo_orquestador,
            MAX_ITER_ORQUESTADOR,
        )

    def olvidar(self, sesion: str) -> None:
        self.sesiones.pop(sesion, None)

    # -------------------------------------------------------------- internals
    async def _llamar(
        self,
        agente: str,
        system: str,
        herramientas: dict[str, Herramienta],
        mensajes: list,
        ctx: Contexto,
        esfuerzo: str,
    ):
        kwargs: dict[str, Any] = dict(
            model=self.cfg.modelo,
            max_tokens=16000,
            system=[{"type": "text", "text": system}],
            tools=[h.definicion() for h in herramientas.values()],
            messages=mensajes,
            thinking={"type": "adaptive", "display": "summarized"},
            output_config={"effort": esfuerzo},
            cache_control={"type": "ephemeral"},
        )
        if self.cfg.fallbacks:
            kwargs.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        traza = ctx.traza
        with traza.cronometro() as t:
            resp = await self.cliente.beta.messages.create(**kwargs)
        u = resp.usage
        cache = u.cache_read_input_tokens or 0
        traza.metricas.sumar_uso(resp.model, u.input_tokens, u.output_tokens, cache)
        traza.emitir(
            agente,
            "llamada_llm",
            f"{resp.model} · {resp.stop_reason}",  # type: ignore[arg-type]
            f"{u.input_tokens} in / {u.output_tokens} out" + (f" / {cache} caché" if cache else ""),
            datos={
                "modelo": resp.model,
                "stop_reason": resp.stop_reason,
                "esfuerzo": esfuerzo,
                "tokens_entrada": u.input_tokens,
                "tokens_salida": u.output_tokens,
                "tokens_cache": cache,
                "request_id": getattr(resp, "_request_id", None),
            },
            duracion_ms=t["ms"],
        )
        for b in resp.content:
            if b.type == "thinking" and getattr(b, "thinking", ""):
                traza.emitir(agente, "razonamiento", "Razonamiento", b.thinking)  # type: ignore[arg-type]
            elif b.type == "fallback":
                traza.emitir(
                    "sistema", "aviso", "Fallback de modelo", f"{b.from_.model} → {b.to.model}"
                )
            elif b.type == "text" and resp.stop_reason == "tool_use" and b.text.strip():
                traza.emitir(agente, "razonamiento", "Nota", b.text)  # type: ignore[arg-type]
        return resp

    async def _bucle(
        self,
        agente: str,
        system: str,
        herramientas: dict[str, Herramienta],
        mensajes: list,
        ctx: Contexto,
        esfuerzo: str,
        max_iter: int,
    ) -> str:
        for _ in range(max_iter):
            resp = await self._llamar(agente, system, herramientas, mensajes, ctx, esfuerzo)
            mensajes.append({"role": "assistant", "content": resp.content})
            if resp.stop_reason == "refusal":
                ctx.traza.emitir(
                    "sistema",
                    "aviso",
                    "Solicitud declinada por el modelo",
                    str(getattr(resp, "stop_details", "") or ""),
                )
                return (
                    "No puedo ayudarte con eso. Si se trata de tu matrícula, cuéntame qué "
                    "cursos te interesan."
                )
            if resp.stop_reason == "pause_turn":
                continue
            usos = [b for b in resp.content if b.type == "tool_use"]
            if not usos:
                return "\n".join(b.text for b in resp.content if b.type == "text").strip()
            resultados = []
            for uso in usos:
                if agente == "orquestador" and uso.name == "consultar_especialista":
                    res, err = await self._delegar(ctx, dict(uso.input)), False
                else:
                    res, err = H.ejecutar(ctx, herramientas, uso.name, dict(uso.input), agente)
                resultados.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": uso.id,
                        "content": H.a_json(res),
                        "is_error": err,
                    }
                )
            mensajes.append({"role": "user", "content": resultados})
        ctx.traza.emitir(
            "sistema",
            "aviso",
            "Límite de iteraciones",
            f"El agente {agente} alcanzó {max_iter} iteraciones.",
        )
        return "Necesito un poco más de información para continuar. ¿Puedes precisar tu consulta?"

    async def _delegar(self, ctx: Contexto, args: dict) -> dict:
        traza = ctx.traza
        ev = traza.emitir(
            "orquestador",
            "delegacion",
            "Orquestador → Especialista",
            args.get("encargo", ""),
            datos=args,
        )
        ctx.propuesta_id = None
        encargo = (
            f"Encargo: {args.get('encargo', '')}\n"
            f"Cursos: {', '.join(args.get('cursos') or []) or '(no indicados)'}\n"
            f"Secciones preferidas: {', '.join(args.get('secciones_preferidas') or []) or '(ninguna)'}\n"
            f"Turno preferido: {args.get('turno', 'indiferente')}\n"
            f"Excepción de créditos solicitada: {args.get('excepcion_justificacion') or 'no'}"
        )
        with traza.tramo(ev):
            informe = await self._bucle(
                "especialista",
                prompts.ESPECIALISTA,
                H.ESPECIALISTA,
                [{"role": "user", "content": encargo}],
                ctx,
                self.cfg.esfuerzo_especialista,
                MAX_ITER_ESPECIALISTA,
            )
        sol = ctx.servicio.repo.solicitud(ctx.propuesta_id) if ctx.propuesta_id else None
        res = {
            "informe": informe,
            "propuesta_id": ctx.propuesta_id,
            "veredicto": sol.dictamen.veredicto.value if sol else None,
            "estado_propuesta": sol.estado.value if sol else None,
        }
        traza.emitir("especialista", "retorno", "Especialista → Orquestador", informe, datos=res)
        return res
