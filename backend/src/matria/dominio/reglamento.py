"""Recuperación ligera de artículos del reglamento (RAG por solapamiento léxico)."""

from __future__ import annotations

import re
from functools import cache

from .catalogo import DATOS, normalizar

STOP = set(
    "de la el y en los las del a al un una que se por para con su sus es o puedo como cual "
    "cuantos cuantas mi me lo si no hay".split()
)

SINONIMOS = {
    "cruce": ["cruces", "horario", "superpongan"],
    "cruzan": ["cruces", "horario"],
    "maximo": ["limite", "creditos"],
    "limite": ["creditos", "maximo"],
    "requisito": ["prerrequisitos"],
    "requisitos": ["prerrequisitos"],
    "jalado": ["desaprobados", "desaprobado"],
    "jale": ["desaprobados"],
    "repetir": ["desaprobados", "aprobado"],
    "coordinador": ["coordinacion"],
    "aprobar": ["coordinacion", "aprobacion"],
    "excepcion": ["excepciones"],
    "cupos": ["vacantes"],
    "cupo": ["vacantes"],
}


def _toks(texto: str) -> list[str]:
    base = [t for t in normalizar(texto).split() if t not in STOP and len(t) > 2]
    extra = [s for t in base for s in SINONIMOS.get(t, [])]
    return base + extra


@cache
def articulos() -> list[dict]:
    texto = (DATOS / "reglamento.md").read_text(encoding="utf-8")
    partes = re.split(r"^## ", texto, flags=re.M)[1:]
    salida = []
    for parte in partes:
        titulo, _, cuerpo = parte.partition("\n")
        m = re.match(r"(Art\. \d+) — (.+)", titulo.strip())
        if m:
            salida.append({"articulo": m.group(1), "titulo": m.group(2), "texto": cuerpo.strip()})
    return salida


def buscar(tema: str, k: int = 3) -> list[dict]:
    consulta = _toks(tema)
    puntuados = []
    for art in articulos():
        cuerpo = set(_toks(art["titulo"] + " " + art["texto"]))
        titulo = set(_toks(art["titulo"]))
        puntaje = sum(1 for t in consulta if t in cuerpo) + sum(2 for t in consulta if t in titulo)
        if puntaje:
            puntuados.append((puntaje, art))
    puntuados.sort(key=lambda x: -x[0])
    return [dict(a, relevancia=p) for p, a in puntuados[:k]]
