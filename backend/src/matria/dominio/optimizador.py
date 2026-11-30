"""Búsqueda de combinaciones de secciones sin cruces (backtracking con poda)."""

from __future__ import annotations

from itertools import combinations
from typing import Literal

from .catalogo import Catalogo
from .modelos import DIAS_ORDEN, Seccion
from .reglas import bloques_se_cruzan

Turno = Literal["manana", "tarde", "noche", "indiferente"]
RANGO_TURNO = {
    "manana": (8 * 60, 13 * 60),
    "tarde": (13 * 60, 18 * 60),
    "noche": (18 * 60, 23 * 60),
}


def _compatibles(a: Seccion, b: Seccion) -> bool:
    return not any(bloques_se_cruzan(x, y) for x in a.bloques for y in b.bloques)


def _metricas(combo: list[Seccion], turno: Turno) -> dict:
    por_dia: dict[str, list[tuple[int, int]]] = {}
    fuera_turno = 0
    for s in combo:
        for b in s.bloques:
            por_dia.setdefault(b.dia, []).append(b.minutos)
            if turno in RANGO_TURNO:
                lo, hi = RANGO_TURNO[turno]
                ini, fin = b.minutos
                if ini < lo or fin > hi:
                    fuera_turno += 1
    huecos = 0
    for intervalos in por_dia.values():
        intervalos.sort()
        for (_, f1), (i2, _) in zip(intervalos, intervalos[1:], strict=False):
            huecos += max(0, i2 - f1)
    dias = len(por_dia)
    puntaje = 100 - huecos / 30 - dias * 2 - fuera_turno * 6
    return {
        "dias_con_clase": sorted(por_dia, key=DIAS_ORDEN.index),
        "horas_muertas": round(huecos / 60, 1),
        "bloques_fuera_de_turno": fuera_turno,
        "puntaje": round(puntaje, 1),
    }


def buscar_combinaciones(
    cursos: list[str],
    cat: Catalogo,
    turno: Turno = "indiferente",
    fijas: list[str] | None = None,
    max_resultados: int = 3,
) -> dict:
    """Devuelve las mejores combinaciones sin cruces y con vacantes.

    ``fijas`` son secciones que el estudiante quiere mantener sí o sí.
    Si no existe combinación completa, diagnostica qué cursos chocan siempre y
    propone el subconjunto factible más grande.
    """
    cursos = list(dict.fromkeys(c.upper() for c in cursos))
    fijas = [f.upper() for f in (fijas or [])]
    candidatos: dict[str, list[Seccion]] = {}
    sin_vacantes: list[str] = []
    liberadas: list[str] = []
    for c in cursos:
        opciones = [s for s in cat.secciones_de(c) if s.vacantes > 0]
        fija = next((f for f in fijas if f.startswith(c + "-")), None)
        if fija:
            con_fija = [s for s in opciones if s.id == fija]
            if con_fija:
                opciones = con_fija
            else:  # la sección pedida no tiene vacantes: se liberan las demás del curso
                liberadas.append(fija)
        if not opciones:
            sin_vacantes.append(c)
        candidatos[c] = opciones

    def resolver(lista: list[str]) -> list[list[Seccion]]:
        orden = sorted(lista, key=lambda c: len(candidatos[c]))
        soluciones: list[list[Seccion]] = []

        def bt(i: int, actual: list[Seccion]) -> None:
            if len(soluciones) >= 500:
                return
            if i == len(orden):
                soluciones.append(list(actual))
                return
            for s in candidatos[orden[i]]:
                if all(_compatibles(s, o) for o in actual):
                    actual.append(s)
                    bt(i + 1, actual)
                    actual.pop()

        bt(0, [])
        return soluciones

    viables = [c for c in cursos if candidatos[c]]
    soluciones = resolver(viables) if viables else []
    completas = bool(soluciones) and not sin_vacantes

    diagnostico = {
        "fijas_liberadas": liberadas,
        "sin_vacantes": sin_vacantes,
        "pares_incompatibles": [],
        "descartar_sugerido": [],
    }
    if not soluciones and viables:
        for a, b in combinations(viables, 2):
            if not any(_compatibles(x, y) for x in candidatos[a] for y in candidatos[b]):
                diagnostico["pares_incompatibles"].append([a, b])
        # Subconjunto factible más grande quitando un curso.
        for quitar in viables:
            resto = [c for c in viables if c != quitar]
            sol = resolver(resto) if resto else []
            if sol:
                diagnostico["descartar_sugerido"].append(quitar)
                soluciones.extend(sol)
        if not soluciones:
            # Greedy en el orden de prioridad recibido: conservar cada curso que aún
            # admite una combinación válida con los ya elegidos.
            conservados: list[str] = []
            for c in viables:
                if resolver(conservados + [c]):
                    conservados.append(c)
            diagnostico["descartar_sugerido"] = [c for c in viables if c not in conservados]
            soluciones = resolver(conservados) if conservados else []
        # Mantener las soluciones parciales de mayor tamaño.
        if soluciones:
            maximo = max(len(s) for s in soluciones)
            soluciones = [s for s in soluciones if len(s) == maximo]

    ranking = []
    vistos = set()
    for combo in soluciones:
        clave = tuple(sorted(s.id for s in combo))
        if clave in vistos:
            continue
        vistos.add(clave)
        met = _metricas(combo, turno)
        ranking.append(
            {
                "secciones": sorted(clave),
                "creditos": sum(cat.cursos[s.curso].creditos for s in combo),
                **met,
            }
        )
    ranking.sort(key=lambda r: -r["puntaje"])
    return {
        "cursos": cursos,
        "turno": turno,
        "completa": completas,
        "combinaciones": ranking[:max_resultados],
        "total_encontradas": len(ranking),
        "diagnostico": diagnostico,
    }
