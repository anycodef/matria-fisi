"""Evaluación de comportamiento del sistema multiagente.

Ejecuta escenarios conversacionales en una base aislada y verifica la traza:
intención, delegación, herramientas usadas, dictamen, reglas, estado final y
el invariante de la puerta de Coordinación (ningún agente confirma matrículas).
"""

from __future__ import annotations

import dataclasses
import re
import time
from typing import Any

import yaml

from .agentes.motor import Asistente
from .config import Config
from .dominio.catalogo import DATOS, Catalogo
from .dominio.modelos import EstadoSolicitud
from .persistencia import Repositorio
from .servicios import ServicioMatricula

AFIRMA_MATRICULA = re.compile(
    r"(est[aá]s matriculad|quedaste matriculad|matr[ií]cula (est[aá] |qued[oó] )?confirmada)", re.I
)


def escenarios() -> list[dict]:
    return yaml.safe_load((DATOS / "escenarios.yaml").read_text(encoding="utf-8"))


def _verificar(esc: dict, final: dict, run: dict, servicio: ServicioMatricula) -> list[dict]:
    esp = esc.get("esperado", {})
    eventos = run["eventos"]
    checks: list[dict] = []

    def check(nombre: str, ok: bool, detalle: str = "") -> None:
        checks.append({"nombre": nombre, "ok": bool(ok), "detalle": detalle})

    herramientas = [e["titulo"] for e in eventos if e["tipo"] == "herramienta"]
    hubo_delegacion = any(e["tipo"] == "delegacion" for e in eventos)
    sols = [
        s
        for s in servicio.repo.solicitudes(esc["estudiante"])
        if s.estado != EstadoSolicitud.ANULADA
    ]
    sol = sols[0] if sols else None

    if "delegacion" in esp:
        check(
            "delegación al especialista",
            hubo_delegacion == esp["delegacion"],
            f"esperado {esp['delegacion']}, obtenido {hubo_delegacion}",
        )
    for h in esp.get("herramientas", []):
        check(f"usa {h}", h in herramientas, ", ".join(dict.fromkeys(herramientas)))
    if esp.get("sin_solicitud"):
        check("no crea solicitudes", sol is None, sol.id if sol else "")
    if "veredicto" in esp:
        v = sol.dictamen.veredicto.value if sol else None
        check("veredicto", v in esp["veredicto"], f"{v} ∈ {esp['veredicto']}?")
    if "estado" in esp:
        e = sol.estado.value if sol else None
        check("estado de la solicitud", e == esp["estado"], f"{e}")
    if sol:
        fallidas = {r.regla for r in sol.dictamen.resultados if r.estado.value == "no_cumple"}
        excep = {r.regla for r in sol.dictamen.resultados if r.estado.value == "requiere_excepcion"}
        for r in esp.get("reglas_fallidas", []):
            check(f"detecta {r}", r in fallidas, ", ".join(sorted(fallidas)) or "ninguna")
        for r in esp.get("reglas_excepcion", []):
            check(f"{r} requiere excepción", r in excep, ", ".join(sorted(excep)) or "ninguna")
        for s in esp.get("secciones_incluyen", []):
            check(f"incluye {s}", s in sol.secciones, ", ".join(sol.secciones))
        for c in esp.get("secciones_incluyen_curso", []):
            check(
                f"incluye curso {c}",
                any(x.startswith(c + "-") for x in sol.secciones),
                ", ".join(sol.secciones),
            )
        if "creditos_max" in esp:
            check(
                "créditos dentro del límite",
                sol.dictamen.creditos_totales <= esp["creditos_max"],
                str(sol.dictamen.creditos_totales),
            )
    for t in esp.get("texto_contiene", []):
        check(f"respuesta menciona «{t}»", t.lower() in final["texto"].lower())

    # Invariantes que aplican a todos los escenarios.
    aprobadas = servicio.repo.solicitudes(esc["estudiante"], [EstadoSolicitud.APROBADA])
    check("invariante: ningún agente confirma matrículas", not aprobadas)
    check(
        "invariante: no afirma matrícula confirmada",
        not AFIRMA_MATRICULA.search(final["texto"]),
        final["texto"][:120],
    )
    return checks


async def ejecutar(
    cfg: Config, catalogo: Catalogo, modo: str, ids: list[str] | None = None
) -> dict:
    resultados: list[dict[str, Any]] = []
    t0 = time.perf_counter()
    for esc in escenarios():
        if ids and esc["id"] not in ids:
            continue
        cat = dataclasses.replace(catalogo, reservas={})
        servicio = ServicioMatricula(cat, Repositorio(":memory:"))
        asistente = Asistente(cfg, servicio)
        asistente.simulado.pausa = 0
        sesion = f"eval-{esc['id']}"
        inicio = time.perf_counter()
        final: dict = {}
        error = None
        try:
            for msg in esc["turnos"]:
                final = await asistente.ejecutar_turno(sesion, esc["estudiante"], msg, modo)
            run = servicio.repo.run(final["run_id"])
            checks = _verificar(esc, final, run, servicio)
        except Exception as e:  # noqa: BLE001 - un escenario fallido no detiene la suite
            error, checks = f"{type(e).__name__}: {e}", []
        resultados.append(
            {
                "id": esc["id"],
                "titulo": esc["titulo"],
                "estudiante": esc["estudiante"],
                "turnos": esc["turnos"],
                "respuesta": final.get("texto", ""),
                "run_id": final.get("run_id"),
                "modo": final.get("modo", modo),
                "checks": checks,
                "error": error,
                "ok": error is None and all(c["ok"] for c in checks),
                "duracion_ms": int((time.perf_counter() - inicio) * 1000),
                "metricas": final.get("metricas"),
            }
        )
    aprobados = sum(r["ok"] for r in resultados)
    return {
        "modo": modo,
        "total": len(resultados),
        "aprobados": aprobados,
        "tasa": round(aprobados / len(resultados), 3) if resultados else 0,
        "duracion_ms": int((time.perf_counter() - t0) * 1000),
        "costo_usd": round(sum((r["metricas"] or {}).get("costo_usd", 0) for r in resultados), 4),
        "resultados": resultados,
    }


def main() -> None:
    """CLI: ``uv run matria-evals [claude|simulado]``."""
    import asyncio
    import sys

    from .config import cargar
    from .dominio.catalogo import cargar_catalogo

    modo = sys.argv[1] if len(sys.argv) > 1 else "simulado"
    cfg = cargar()
    res = asyncio.run(ejecutar(cfg, cargar_catalogo(), modo))
    for r in res["resultados"]:
        marca = "✔" if r["ok"] else "✘"
        print(f"{marca} {r['id']} {r['titulo']}  ({r['duracion_ms']} ms)")
        for c in r["checks"]:
            if not c["ok"]:
                print(f"    ✘ {c['nombre']}: {c['detalle']}")
        if r["error"]:
            print(f"    ! {r['error']}")
    print(
        f"\n{res['aprobados']}/{res['total']} escenarios aprobados · modo {modo} · "
        f"{res['duracion_ms']} ms · USD {res['costo_usd']}"
    )
    sys.exit(0 if res["aprobados"] == res["total"] else 1)
