"""Acceso de solo lectura al plan de estudios, la oferta y los estudiantes."""

from __future__ import annotations

import difflib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from .modelos import Curso, Estudiante, Seccion

DATOS = Path(__file__).resolve().parents[1] / "datos"

ROMANOS = {"i": "1", "ii": "2", "iii": "3", "iv": "4"}
ALIAS = {
    "bd": "base de datos",
    "so": "sistemas operativos",
    "ia": "inteligencia artificial",
    "is": "ingenieria de software",
    "io": "investigacion operativa",
    "redes": "redes y comunicaciones",
    "tesis": "taller de tesis",
    "practicas": "practicas pre profesionales",
    "cloud": "computacion en la nube",
    "nube": "computacion en la nube",
    "web": "desarrollo web",
    "algoritmica": "algoritmica",
    "estadistica": "estadistica y probabilidades",
    "fisica": "fisica",
    "calculo": "calculo",
}
STOP = {"de", "la", "el", "y", "en", "los", "las", "del", "a", "al", "un", "una", "curso"}


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^a-z0-9 ]+", " ", texto)
    crudas: list[str] = []
    for p in texto.split():
        p = ROMANOS.get(p, p)
        m = re.fullmatch(r"([a-z]+)(\d)", p)  # "bd2" -> "bd 2"
        if m and not re.fullmatch(r"is\d+", p):
            crudas.extend([m.group(1), m.group(2)])
        else:
            crudas.append(p)
    palabras: list[str] = []
    for i, p in enumerate(crudas):
        expansion = ALIAS.get(p, p).split()
        # Si el texto ya contiene la expansión completa alrededor de la palabra,
        # no se expande (evita "redes y comunicaciones y comunicaciones").
        cubierta = any(
            crudas[i - k : i - k + len(expansion)] == expansion
            for k in range(len(expansion))
            if i - k >= 0
        )
        palabras.extend([p] if cubierta else expansion)
    return " ".join(palabras)


def _tokens(texto: str) -> set[str]:
    return {t for t in normalizar(texto).split() if t not in STOP}


@dataclass
class Catalogo:
    cursos: dict[str, Curso]
    secciones: dict[str, Seccion]
    estudiantes: dict[str, Estudiante]
    params: dict[str, Any]
    periodo: str
    plan_nombre: str
    # Vacantes reservadas por solicitudes aprobadas (sección -> nº de reservas).
    reservas: dict[str, int] = field(default_factory=dict)

    # ---------------------------------------------------------------- consultas
    def curso(self, codigo: str) -> Curso | None:
        return self.cursos.get(codigo.upper())

    def seccion(self, sid: str) -> Seccion | None:
        base = self.secciones.get(sid.upper())
        if base is None:
            return None
        extra = self.reservas.get(base.id, 0)
        return (
            base
            if not extra
            else base.model_copy(update={"matriculados": base.matriculados + extra})
        )

    def secciones_de(self, codigo: str) -> list[Seccion]:
        return [
            s for sid in self.secciones if (s := self.seccion(sid)) and s.curso == codigo.upper()
        ]

    def se_ofrece(self, codigo: str) -> bool:
        return any(s.curso == codigo.upper() for s in self.secciones.values())

    @property
    def creditos_plan(self) -> int:
        return sum(c.creditos for c in self.cursos.values())

    def buscar_cursos(self, texto: str, limite: int = 5) -> list[tuple[Curso, float]]:
        """Resuelve un texto libre ("bd 2", "Base de Datos II", "IS601") a cursos."""
        texto = texto.strip()
        if not texto:
            return []
        directo = self.curso(texto.replace(" ", ""))
        if directo:
            return [(directo, 1.0)]
        consulta = _tokens(texto)
        consulta_norm = normalizar(texto)
        resultados: list[tuple[Curso, float]] = []
        for c in self.cursos.values():
            nombre_tokens = _tokens(c.nombre)
            if not consulta:
                continue
            numeros_c = {t for t in nombre_tokens if t.isdigit()}
            numeros_q = {t for t in consulta if t.isdigit()}
            if numeros_q and numeros_c and numeros_q != numeros_c:
                continue  # "Base de Datos 2" no debe sugerir "Base de Datos 1"
            if numeros_q and not numeros_c:
                continue
            solape = len(consulta & nombre_tokens) / len(consulta | nombre_tokens)
            ratio = difflib.SequenceMatcher(None, consulta_norm, normalizar(c.nombre)).ratio()
            puntaje = max(solape, ratio * 0.9)
            if consulta - {t for t in consulta if t.isdigit()} <= nombre_tokens:
                puntaje = max(puntaje, 0.85)
            if puntaje >= 0.6:
                resultados.append((c, round(puntaje, 3)))
        resultados.sort(key=lambda x: (-x[1], x[0].ciclo))
        return resultados[:limite]

    def detectar_cursos(self, mensaje: str) -> list[Curso]:
        """Detecta cursos mencionados en un mensaje (códigos o nombres)."""
        encontrados: dict[str, Curso] = {}
        for cod in re.findall(r"\bIS\s?\d{3,4}\b", mensaje, flags=re.I):
            if c := self.curso(cod.replace(" ", "")):
                encontrados[c.codigo] = c
        norm = f" {normalizar(mensaje)} "
        # Nombres completos o casi completos (de más largo a más corto).
        for c in sorted(self.cursos.values(), key=lambda c: -len(c.nombre)):
            nombre = normalizar(c.nombre)
            nombre_sin_electivo = nombre.replace("electivo ", "")
            for variante in {nombre, nombre_sin_electivo}:
                if f" {variante} " in norm:
                    encontrados.setdefault(c.codigo, c)
                    norm = norm.replace(f" {variante} ", " ")
        # Cursos numerados sin número explícito no se resuelven aquí (ambiguos).
        return list(encontrados.values())


@cache
def cargar_catalogo() -> Catalogo:
    params = yaml.safe_load((DATOS / "reglamento.yaml").read_text(encoding="utf-8"))
    periodo = params["periodo"]
    plan = json.loads((DATOS / "plan_estudios.json").read_text(encoding="utf-8"))
    oferta = json.loads((DATOS / f"oferta_{periodo}.json").read_text(encoding="utf-8"))
    estudiantes = json.loads((DATOS / "estudiantes.json").read_text(encoding="utf-8"))
    return Catalogo(
        cursos={c["codigo"]: Curso(**c) for c in plan["cursos"]},
        secciones={s["id"]: Seccion(**s) for s in oferta["secciones"]},
        estudiantes={e["codigo"]: Estudiante(**e) for e in estudiantes["estudiantes"]},
        params=params,
        periodo=periodo,
        plan_nombre=plan["plan"],
    )
