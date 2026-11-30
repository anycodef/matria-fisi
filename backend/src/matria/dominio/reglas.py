"""Motor de reglas de matrícula.

Es la única fuente de verdad sobre si una propuesta es válida. Los agentes lo
invocan como herramienta y explican sus resultados, pero nunca lo sustituyen:
un LLM puede equivocarse redactando, no decidiendo.
"""

from __future__ import annotations

from itertools import combinations

from .catalogo import Catalogo
from .expediente import nota_de, prerrequisitos_faltantes
from .modelos import (
    Bloque,
    Dictamen,
    EstadoRegla,
    Excepcion,
    Expediente,
    ResultadoRegla,
    Seccion,
    Severidad,
    Veredicto,
)

CATALOGO_REGLAS = {
    "R01": ("Oferta vigente", "Art. 2"),
    "R02": ("Una sección por curso", "Art. 2"),
    "R03": ("Curso no aprobado previamente", "Art. 12"),
    "R04": ("Prerrequisitos aprobados", "Art. 3"),
    "R05": ("Créditos acumulados requeridos", "Art. 4"),
    "R06": ("Sin cruces de horario", "Art. 5"),
    "R07": ("Vacantes disponibles", "Art. 6"),
    "R08": ("Límite máximo de créditos", "Art. 7 / Art. 11"),
    "R09": ("Mínimo de créditos", "Art. 8"),
    "R10": ("Cursos desaprobados prioritarios", "Art. 9 / Art. 10"),
}


def _r(
    regla: str,
    estado: EstadoRegla,
    severidad: Severidad,
    detalle: str,
    cursos: list[str] | None = None,
) -> ResultadoRegla:
    nombre, art = CATALOGO_REGLAS[regla]
    return ResultadoRegla(
        regla=regla,
        nombre=nombre,
        articulo=art,
        estado=estado,
        severidad=severidad,
        detalle=detalle,
        cursos=cursos or [],
    )


def bloques_se_cruzan(a: Bloque, b: Bloque, tolerancia: int = 0) -> bool:
    if a.dia != b.dia:
        return False
    (a0, a1), (b0, b1) = a.minutos, b.minutos
    return min(a1, b1) - max(a0, b0) > tolerancia


def cruces(secciones: list[Seccion], tolerancia: int = 0) -> list[dict]:
    """Pares de secciones con bloques superpuestos."""
    hallados = []
    for s1, s2 in combinations(secciones, 2):
        for b1 in s1.bloques:
            for b2 in s2.bloques:
                if bloques_se_cruzan(b1, b2, tolerancia):
                    hallados.append(
                        {
                            "seccion_a": s1.id,
                            "seccion_b": s2.id,
                            "dia": b1.dia,
                            "bloque_a": f"{b1.inicio}-{b1.fin} ({b1.tipo})",
                            "bloque_b": f"{b2.inicio}-{b2.fin} ({b2.tipo})",
                            "descripcion": f"{s1.id} ({b1.etiqueta()}) se cruza con "
                            f"{s2.id} ({b2.etiqueta()})",
                        }
                    )
    return hallados


def horas_semanales(secciones: list[Seccion]) -> float:
    return round(sum((b.minutos[1] - b.minutos[0]) / 60 for s in secciones for b in s.bloques), 1)


def validar(
    exp: Expediente, seccion_ids: list[str], cat: Catalogo, excepcion: Excepcion | None = None
) -> Dictamen:
    params = cat.params
    resultados: list[ResultadoRegla] = []
    ok, no, adv = EstadoRegla.CUMPLE, EstadoRegla.NO_CUMPLE, EstadoRegla.ADVERTENCIA
    B, O, I = Severidad.BLOQUEANTE, Severidad.OBSERVACION, Severidad.INFO

    ids = [s.strip().upper() for s in seccion_ids if s.strip()]

    # R01 - las secciones existen en la oferta del periodo
    secciones: list[Seccion] = []
    inexistentes = []
    for sid in ids:
        sec = cat.seccion(sid)
        (secciones.append(sec) if sec else inexistentes.append(sid))
    if inexistentes:
        resultados.append(
            _r(
                "R01",
                no,
                B,
                "No existen en la oferta " + cat.periodo + ": " + ", ".join(inexistentes),
                inexistentes,
            )
        )
    elif not ids:
        resultados.append(_r("R01", no, B, "La propuesta no contiene secciones."))
    else:
        resultados.append(
            _r("R01", ok, I, f"Las {len(ids)} secciones pertenecen a la oferta {cat.periodo}.")
        )

    # R02 - una sola sección por curso
    por_curso: dict[str, list[str]] = {}
    for s in secciones:
        por_curso.setdefault(s.curso, []).append(s.id)
    duplicados = {c: v for c, v in por_curso.items() if len(v) > 1}
    if duplicados:
        resultados.append(
            _r(
                "R02",
                no,
                B,
                "Más de una sección del mismo curso: "
                + "; ".join(f"{c}: {', '.join(v)}" for c, v in duplicados.items()),
                list(duplicados),
            )
        )
    else:
        resultados.append(_r("R02", ok, I, "Cada curso aparece en una única sección."))

    cursos = [cat.cursos[c] for c in por_curso]

    # R03 - no repetir cursos aprobados
    repetidos = [c.codigo for c in cursos if c.codigo in exp.aprobados]
    if repetidos:
        det = ", ".join(
            f"{c} (aprobado con {nota_de(exp, c)[0]} en {nota_de(exp, c)[1]})" for c in repetidos
        )
        resultados.append(_r("R03", no, B, "Cursos ya aprobados: " + det, repetidos))
    else:
        resultados.append(_r("R03", ok, I, "Ningún curso de la propuesta está aprobado."))

    # R04 - prerrequisitos
    faltas = {c.codigo: prerrequisitos_faltantes(c, exp) for c in cursos}
    faltas = {k: v for k, v in faltas.items() if v}
    if faltas:
        det = "; ".join(
            f"{c} requiere {', '.join(f'{p} {cat.cursos[p].nombre}' for p in v)}"
            for c, v in faltas.items()
        )
        resultados.append(_r("R04", no, B, det, list(faltas)))
    else:
        evid = []
        for c in cursos:
            for p in c.prerrequisitos:
                n = nota_de(exp, p)
                evid.append(f"{p}→{c.codigo} (nota {n[0]}, {n[1]})" if n else f"{p}→{c.codigo}")
        resultados.append(
            _r(
                "R04",
                ok,
                I,
                "Prerrequisitos aprobados"
                + (": " + ", ".join(evid) if evid else " (ningún curso los exige)."),
            )
        )

    # R05 - créditos acumulados
    faltan_cred = [c for c in cursos if exp.creditos_aprobados < c.creditos_requeridos]
    if faltan_cred:
        det = "; ".join(
            f"{c.codigo} {c.nombre} exige {c.creditos_requeridos} créditos "
            f"aprobados (tiene {exp.creditos_aprobados})"
            for c in faltan_cred
        )
        resultados.append(_r("R05", no, B, det, [c.codigo for c in faltan_cred]))
    else:
        resultados.append(_r("R05", ok, I, f"Créditos aprobados: {exp.creditos_aprobados}."))

    # R06 - cruces de horario
    choques = cruces(secciones, params["horario"]["tolerancia_minutos"])
    if choques:
        afectados = sorted({c["seccion_a"] for c in choques} | {c["seccion_b"] for c in choques})
        resultados.append(_r("R06", no, B, "; ".join(c["descripcion"] for c in choques), afectados))
    else:
        resultados.append(_r("R06", ok, I, "Ningún bloque de horario se superpone."))

    # R07 - vacantes
    llenas = [s for s in secciones if s.vacantes <= 0]
    if llenas:
        resultados.append(
            _r(
                "R07",
                no,
                B,
                "Sin vacantes: "
                + ", ".join(f"{s.id} ({s.matriculados}/{s.capacidad})" for s in llenas),
                [s.id for s in llenas],
            )
        )
    else:
        resultados.append(
            _r(
                "R07",
                ok,
                I,
                "Vacantes disponibles: " + ", ".join(f"{s.id} {s.vacantes}" for s in secciones)
                if secciones
                else "Sin secciones.",
            )
        )

    # R08 - límite máximo de créditos
    total = sum(c.creditos for c in cursos)
    tope = max(params["creditos"]["maximo_con_excepcion"], exp.limite_creditos)
    if total <= exp.limite_creditos:
        resultados.append(
            _r(
                "R08",
                ok,
                I,
                f"{total} de {exp.limite_creditos} créditos "
                f"permitidos ({exp.condicion.value.replace('_', ' ')}).",
            )
        )
    elif excepcion and total <= tope:
        resultados.append(
            _r(
                "R08",
                EstadoRegla.EXCEPCION,
                O,
                f"{total} créditos superan el límite de {exp.limite_creditos}. "
                f"Se solicita excepción: «{excepcion.justificacion}». "
                "Requiere aprobación expresa de Coordinación.",
            )
        )
    else:
        extra = (
            f" La excepción no procede: el tope absoluto es {tope}."
            if excepcion
            else " Puede reducir cursos o solicitar una excepción justificada (Art. 11)."
        )
        resultados.append(
            _r(
                "R08",
                no,
                B,
                f"{total} créditos superan el límite de "
                f"{exp.limite_creditos} ({exp.condicion.value.replace('_', ' ')})." + extra,
            )
        )

    # R09 - mínimo de créditos
    if total >= exp.minimo_creditos:
        nota = (
            " (mínimo reducido: está por egresar)"
            if exp.minimo_creditos < params["creditos"]["minimo"]
            else ""
        )
        resultados.append(
            _r("R09", ok, I, f"{total} créditos ≥ mínimo de {exp.minimo_creditos}{nota}.")
        )
    else:
        resultados.append(
            _r(
                "R09",
                adv,
                O,
                f"{total} créditos por debajo del mínimo de "
                f"{exp.minimo_creditos}. Coordinación evaluará la carga.",
            )
        )

    # R10 - cursos desaprobados prioritarios
    omitidos = [c for c in exp.desaprobados_pendientes if cat.se_ofrece(c) and c not in por_curso]
    if not omitidos:
        incl = [c for c in exp.desaprobados_pendientes if c in por_curso]
        resultados.append(
            _r(
                "R10",
                ok,
                I,
                "Incluye los cursos desaprobados: " + ", ".join(incl)
                if incl
                else "No tiene cursos desaprobados pendientes.",
                incl,
            )
        )
    else:

        def veces(n: int) -> str:
            return "1 vez" if n == 1 else f"{n} veces"

        det = ", ".join(
            f"{c} {cat.cursos[c].nombre} (desaprobado {veces(exp.desaprobados_pendientes[c])})"
            for c in omitidos
        )
        if exp.condicion.value == "riesgo_academico":
            resultados.append(
                _r("R10", no, B, "En riesgo académico debe matricularse en: " + det, omitidos)
            )
        else:
            resultados.append(_r("R10", adv, O, "Se recomienda priorizar: " + det, omitidos))

    hay_bloqueo = any(r.estado == no and r.severidad == B for r in resultados)
    hay_obs = any(r.estado in (adv, EstadoRegla.EXCEPCION) for r in resultados)
    veredicto = (
        Veredicto.NO_APTO
        if hay_bloqueo
        else Veredicto.APTO_CON_OBSERVACIONES
        if hay_obs
        else Veredicto.APTO
    )
    fallidas = [r.regla for r in resultados if r.estado != ok]
    resumen = {
        Veredicto.APTO: f"Propuesta válida: {total} créditos, sin cruces ni requisitos pendientes.",
        Veredicto.APTO_CON_OBSERVACIONES: f"Propuesta válida con observaciones ({', '.join(fallidas)}).",
        Veredicto.NO_APTO: f"Propuesta no válida: incumple {', '.join(fallidas)}.",
    }[veredicto]
    return Dictamen(
        veredicto=veredicto,
        secciones=[s.id for s in secciones] + inexistentes,
        creditos_totales=total,
        limite_creditos=exp.limite_creditos,
        horas_semanales=horas_semanales(secciones),
        resultados=resultados,
        excepcion=excepcion,
        resumen=resumen,
    )
