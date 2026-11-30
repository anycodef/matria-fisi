"""API HTTP de MatrIA FISI (FastAPI).

Superficies:

* Estudiante: expediente, oferta, chat con los agentes (SSE) y envío explícito.
* Coordinación: cola de solicitudes y decisión (única vía de confirmación).
* Observabilidad: trazas de ejecución, auditoría, métricas, arquitectura y evals.
"""

from __future__ import annotations

import asyncio
import json
from collections import Counter
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__, evals
from .agentes import herramientas as H
from .agentes.motor import Asistente
from .agentes.prompts import ESPECIALISTA, ORQUESTADOR
from .config import cargar
from .dominio.catalogo import cargar_catalogo
from .dominio.expediente import cursos_habilitados
from .dominio.modelos import Decision, EstadoSolicitud, Solicitud
from .dominio.reglas import CATALOGO_REGLAS
from .persistencia import Repositorio
from .servicios import ErrorMatricula, ServicioMatricula

cfg = cargar()
catalogo = cargar_catalogo()
repo = Repositorio(cfg.db)
servicio = ServicioMatricula(catalogo, repo)
asistente = Asistente(cfg, servicio)
_candados: dict[str, asyncio.Lock] = {}

app = FastAPI(title="MatrIA FISI API", version=__version__)
app.add_middleware(CORSMiddleware, allow_origins=cfg.cors, allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(ErrorMatricula)
async def _error_negocio(_, exc: ErrorMatricula):
    estado = 404 if exc.codigo == "no_encontrado" else 409
    return JSONResponse(
        status_code=estado, content={"error": exc.mensaje, "codigo": exc.codigo, **exc.datos}
    )


# ------------------------------------------------------------------- esquemas
class ChatIn(BaseModel):
    sesion: str = Field(min_length=1, max_length=80)
    estudiante: str
    mensaje: str = Field(min_length=1, max_length=2000)
    modo: Literal["claude", "simulado"] | None = None


class EnvioIn(BaseModel):
    estudiante: str
    mensaje: str = ""


class EvalIn(BaseModel):
    modo: Literal["claude", "simulado"] = "simulado"
    ids: list[str] | None = None


# ------------------------------------------------------------------ utilidades
def _sol_json(sol: Solicitud, detalle: bool = False) -> dict:
    datos = sol.model_dump(mode="json")
    est = catalogo.estudiantes.get(sol.estudiante)
    datos["estudiante_nombre"] = est.nombre_completo if est else sol.estudiante
    if detalle:
        ctx = H.Contexto(sol.estudiante, servicio, None, "")  # type: ignore[arg-type]
        datos["secciones_detalle"] = H.detalle_secciones(ctx, sol.secciones)
        datos["expediente"] = servicio.expediente(sol.estudiante).model_dump(
            mode="json", exclude={"historial"}
        )
        datos["auditoria"] = [a for a in repo.auditoria(sol.estudiante) if a["solicitud"] == sol.id]
    return datos


def _sesion_lock(sesion: str) -> asyncio.Lock:
    return _candados.setdefault(sesion, asyncio.Lock())


# ---------------------------------------------------------------------- sistema
@app.get("/api/salud")
def salud():
    return {
        "version": __version__,
        "periodo": catalogo.periodo,
        "plan": catalogo.plan_nombre,
        "modo_defecto": asistente.resolver_modo(None),
        "modos": asistente.modos_disponibles(),
        "modelo": cfg.modelo,
        "esfuerzo": {
            "orquestador": cfg.esfuerzo_orquestador,
            "especialista": cfg.esfuerzo_especialista,
        },
        "fallbacks": cfg.fallbacks,
    }


@app.get("/api/arquitectura")
def arquitectura():
    """Definiciones reales de agentes y herramientas (no documentación aparte)."""

    def tools(cat):
        return [
            {"nombre": h.nombre, "descripcion": h.descripcion, "parametros": list(h.parametros)}
            for h in cat.values()
        ]

    return {
        "agentes": [
            {
                "id": "orquestador",
                "nombre": "Orquestador",
                "rol": "Entiende la consulta, resuelve entidades, delega y redacta la respuesta.",
                "esfuerzo": cfg.esfuerzo_orquestador,
                "prompt": ORQUESTADOR,
                "herramientas": tools(H.ORQUESTADOR),
            },
            {
                "id": "especialista",
                "nombre": "Especialista Académico",
                "rol": "Valida requisitos, cruces y créditos; arma horarios y emite el dictamen.",
                "esfuerzo": cfg.esfuerzo_especialista,
                "prompt": ESPECIALISTA,
                "herramientas": tools(H.ESPECIALISTA),
            },
        ],
        "reglas": [{"id": k, "nombre": v[0], "articulo": v[1]} for k, v in CATALOGO_REGLAS.items()],
        "puerta": {
            "descripcion": "Solo POST /api/solicitudes/{id}/decision (rol Coordinación) puede "
            "confirmar una matrícula. Ninguna herramienta de agente lo permite.",
            "herramientas_con_poder_de_aprobar": [
                h for h in [*H.ORQUESTADOR, *H.ESPECIALISTA] if "aprob" in h or "decid" in h
            ],
        },
    }


@app.post("/api/demo/reiniciar")
def reiniciar():
    servicio.reiniciar()
    for sesion in list(_candados):
        asistente.olvidar_sesion(sesion)
    asistente.simulado.memoria.clear()
    return {"ok": True}


# ---------------------------------------------------------------- estudiantes
@app.get("/api/estudiantes")
def estudiantes():
    salida = []
    for e in catalogo.estudiantes.values():
        exp = servicio.expediente(e.codigo)
        salida.append(
            {
                "codigo": e.codigo,
                "nombre": e.nombre_completo,
                "perfil": e.perfil,
                "ciclo": exp.ciclo_relativo,
                "condicion": exp.condicion.value,
                "creditos_aprobados": exp.creditos_aprobados,
            }
        )
    return salida


@app.get("/api/estudiantes/{codigo}")
def estudiante(codigo: str):
    exp = servicio.expediente(codigo)
    historial = [
        {
            **r.model_dump(),
            "nombre": catalogo.cursos[r.curso].nombre,
            "creditos": catalogo.cursos[r.curso].creditos,
            "ciclo": catalogo.cursos[r.curso].ciclo,
        }
        for r in exp.historial
    ]
    est = servicio.estado_estudiante(codigo)
    return {
        **exp.model_dump(mode="json", exclude={"historial"}),
        "historial": sorted(historial, key=lambda r: (r["periodo"], r["curso"]), reverse=True),
        "estado": {
            k: (_sol_json(est[k]) if est[k] else None)
            for k in ("confirmada", "pendiente", "borrador")
        },
    }


@app.get("/api/estudiantes/{codigo}/habilitados")
def habilitados(codigo: str):
    return cursos_habilitados(servicio.expediente(codigo), catalogo)


@app.get("/api/estudiantes/{codigo}/solicitudes")
def solicitudes_estudiante(codigo: str):
    return [
        _sol_json(s, detalle=True)
        for s in repo.solicitudes(codigo)
        if s.estado != EstadoSolicitud.ANULADA
    ]


@app.get("/api/estudiantes/{codigo}/notificaciones")
def notificaciones(codigo: str):
    return [
        a
        for a in repo.auditoria(codigo, 50)
        if a["accion"].startswith("solicitud_") and a["actor"] not in ("estudiante", "orquestador")
    ]


# ---------------------------------------------------------------------- oferta
@app.get("/api/oferta")
def oferta(curso: str | None = None):
    ctx = H.Contexto("", servicio, None, "")  # type: ignore[arg-type]
    ids = [s.id for s in catalogo.secciones.values() if not curso or s.curso == curso.upper()]
    return {"periodo": catalogo.periodo, "secciones": H.detalle_secciones(ctx, ids)}


@app.get("/api/plan")
def plan():
    return {
        "plan": catalogo.plan_nombre,
        "cursos": [c.model_dump() for c in catalogo.cursos.values()],
    }


# ------------------------------------------------------------------------ chat
@app.post("/api/chat")
async def chat(entrada: ChatIn):
    servicio.expediente(entrada.estudiante)
    async with _sesion_lock(entrada.sesion):
        return await asistente.ejecutar_turno(
            entrada.sesion, entrada.estudiante, entrada.mensaje, entrada.modo
        )


@app.post("/api/chat/stream")
async def chat_stream(entrada: ChatIn):
    """Ejecuta un turno y transmite la traza en vivo (Server-Sent Events)."""
    servicio.expediente(entrada.estudiante)
    cola: asyncio.Queue = asyncio.Queue()

    async def trabajo():
        async with _sesion_lock(entrada.sesion):
            try:
                await asistente.ejecutar_turno(
                    entrada.sesion, entrada.estudiante, entrada.mensaje, entrada.modo, cola
                )
            except Exception as e:  # noqa: BLE001 - se informa al cliente por el stream
                cola.put_nowait({"tipo": "error", "error": f"{type(e).__name__}: {e}"})

    tarea = asyncio.create_task(trabajo())

    async def eventos():
        try:
            while True:
                try:
                    item = await asyncio.wait_for(cola.get(), timeout=15)
                except TimeoutError:
                    yield ": keep-alive\n\n"
                    continue
                yield f"event: {item['tipo']}\ndata: {json.dumps(item, ensure_ascii=False, default=str)}\n\n"
                if item["tipo"] in ("final", "error"):
                    break
        finally:
            if not tarea.done():
                await tarea

    return StreamingResponse(
        eventos(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/sesiones/{sesion}/reiniciar")
def reiniciar_sesion(sesion: str):
    asistente.olvidar_sesion(sesion)
    asistente.simulado.olvidar(sesion)
    return {"ok": True}


# ------------------------------------------------------------------ solicitudes
@app.get("/api/solicitudes")
def solicitudes(estado: EstadoSolicitud | None = None):
    sols = repo.solicitudes(estados=[estado] if estado else None)
    return [
        _sol_json(s)
        for s in sols
        if s.estado not in (EstadoSolicitud.ANULADA, EstadoSolicitud.BORRADOR)
    ]


@app.get("/api/solicitudes/{sid}")
def solicitud(sid: str):
    sol = repo.solicitud(sid)
    if not sol:
        raise HTTPException(404, "Solicitud no encontrada")
    return _sol_json(sol, detalle=True)


@app.post("/api/solicitudes/{sid}/enviar")
def enviar(sid: str, entrada: EnvioIn):
    """Consentimiento explícito del estudiante desde la interfaz (botón)."""
    return _sol_json(servicio.enviar_a_coordinacion(sid, entrada.estudiante, entrada.mensaje))


@app.post("/api/solicitudes/{sid}/decision")
def decidir(sid: str, decision: Decision):
    """Puerta de Coordinación: único punto que puede confirmar una matrícula."""
    return _sol_json(servicio.decidir(sid, decision), detalle=True)


# -------------------------------------------------------------- observabilidad
@app.get("/api/runs")
def runs(estudiante: str | None = None):
    return repo.runs(estudiante)


@app.get("/api/runs/{rid}")
def run(rid: str):
    r = repo.run(rid)
    if not r:
        raise HTTPException(404, "Ejecución no encontrada")
    return r


@app.get("/api/auditoria")
def auditoria(estudiante: str | None = None):
    return repo.auditoria(estudiante)


@app.get("/api/metricas")
def metricas():
    todas = repo.solicitudes()
    estados = Counter(s.estado.value for s in todas)
    veredictos = Counter(s.dictamen.veredicto.value for s in todas)
    reglas = Counter(
        r.regla for s in todas for r in s.dictamen.resultados if r.estado.value != "cumple"
    )
    corridas = repo.runs(limite=500)
    mets = [r["metricas"] for r in corridas if r["metricas"]]

    def prom(k):
        return round(sum(m[k] for m in mets) / len(mets), 1) if mets else 0

    return {
        "solicitudes": dict(estados),
        "veredictos": dict(veredictos),
        "reglas_incumplidas": dict(reglas.most_common()),
        "ejecuciones": len(corridas),
        "promedios": {
            "duracion_ms": prom("duracion_ms"),
            "herramientas": prom("llamadas_herramientas"),
            "llamadas_llm": prom("llamadas_llm"),
        },
        "costo_total_usd": round(sum(m["costo_usd"] for m in mets), 4),
    }


@app.get("/api/evals/escenarios")
def escenarios():
    return evals.escenarios()


@app.post("/api/evals/ejecutar")
async def ejecutar_evals(entrada: EvalIn):
    modo = asistente.resolver_modo(entrada.modo)
    return await evals.ejecutar(cfg, catalogo, modo, entrada.ids)


# ------------------------------------------------------------- front compilado
_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"
if _DIST.exists():
    app.mount("/assets", StaticFiles(directory=_DIST / "assets"), name="assets")

    @app.get("/{ruta:path}", include_in_schema=False)
    def spa(ruta: str):
        archivo = _DIST / ruta
        return FileResponse(archivo if ruta and archivo.is_file() else _DIST / "index.html")
