"""Cálculo determinista de la situación académica de un estudiante."""

from __future__ import annotations

from collections import defaultdict

from .catalogo import Catalogo
from .modelos import Condicion, Curso, Estudiante, Expediente


def construir_expediente(est: Estudiante, cat: Catalogo) -> Expediente:
    nota_min = cat.params["nota_aprobatoria"]
    p_cred = cat.params["creditos"]
    p_rend = cat.params["rendimiento"]

    aprobados: set[str] = set()
    desaprobaciones: dict[str, int] = defaultdict(int)
    suma_ponderada = 0.0
    suma_creditos = 0
    for reg in est.historial:
        curso = cat.curso(reg.curso)
        if curso is None:
            continue
        suma_ponderada += reg.nota * curso.creditos
        suma_creditos += curso.creditos
        if reg.nota >= nota_min:
            aprobados.add(curso.codigo)
        else:
            desaprobaciones[curso.codigo] += 1

    pendientes = {c: n for c, n in desaprobaciones.items() if c not in aprobados}
    creditos_aprobados = sum(cat.cursos[c].creditos for c in aprobados)
    promedio = round(suma_ponderada / suma_creditos, 2) if suma_creditos else 0.0

    if any(n >= p_rend["desaprobaciones_riesgo"] for n in pendientes.values()):
        condicion, limite = Condicion.RIESGO, p_cred["maximo_riesgo"]
    elif promedio >= p_rend["promedio_destacado"]:
        condicion, limite = Condicion.DESTACADO, p_cred["maximo_destacado"]
    else:
        condicion, limite = Condicion.REGULAR, p_cred["maximo_regular"]

    faltantes = cat.creditos_plan - creditos_aprobados
    ciclo = min(10, max((cat.cursos[c].ciclo for c in aprobados), default=0) + 1)
    return Expediente(
        codigo=est.codigo,
        nombre=est.nombre_completo,
        escuela=est.escuela,
        perfil=est.perfil,
        ciclo_relativo=ciclo,
        creditos_aprobados=creditos_aprobados,
        creditos_plan=cat.creditos_plan,
        creditos_faltantes=faltantes,
        promedio_ponderado=promedio,
        condicion=condicion,
        limite_creditos=limite,
        minimo_creditos=min(p_cred["minimo"], faltantes),
        aprobados=sorted(aprobados),
        desaprobados_pendientes=dict(pendientes),
        historial=est.historial,
    )


def prerrequisitos_faltantes(curso: Curso, exp: Expediente) -> list[str]:
    return [p for p in curso.prerrequisitos if p not in exp.aprobados]


def nota_de(exp: Expediente, codigo: str) -> tuple[int, str] | None:
    """Mejor nota aprobatoria registrada de un curso (nota, periodo)."""
    regs = [r for r in exp.historial if r.curso == codigo]
    if not regs:
        return None
    mejor = max(regs, key=lambda r: r.nota)
    return mejor.nota, mejor.periodo


def cursos_habilitados(exp: Expediente, cat: Catalogo) -> list[dict]:
    """Cursos del plan pendientes y ofertados, con su habilitación y prioridad."""
    filas = []
    for curso in cat.cursos.values():
        if curso.codigo in exp.aprobados or not cat.se_ofrece(curso.codigo):
            continue
        faltan = prerrequisitos_faltantes(curso, exp)
        creditos_ok = exp.creditos_aprobados >= curso.creditos_requeridos
        habilitado = not faltan and creditos_ok
        motivo = "Cumple requisitos"
        if faltan:
            motivo = "Falta aprobar " + ", ".join(f"{p} {cat.cursos[p].nombre}" for p in faltan)
        elif not creditos_ok:
            motivo = (
                f"Requiere {curso.creditos_requeridos} créditos aprobados "
                f"(tiene {exp.creditos_aprobados})"
            )
        veces = exp.desaprobados_pendientes.get(curso.codigo, 0)
        prioridad = (
            "obligatoria"
            if veces
            else ("plan" if curso.ciclo <= exp.ciclo_relativo else "adelanto")
        )
        filas.append(
            {
                "codigo": curso.codigo,
                "nombre": curso.nombre,
                "ciclo": curso.ciclo,
                "creditos": curso.creditos,
                "tipo": curso.tipo,
                "habilitado": habilitado,
                "motivo": motivo,
                "desaprobado_veces": veces,
                "prioridad": prioridad,
                "secciones": [s.id for s in cat.secciones_de(curso.codigo)],
            }
        )
    orden = {"obligatoria": 0, "plan": 1, "adelanto": 2}
    filas.sort(key=lambda f: (not f["habilitado"], orden[f["prioridad"]], f["ciclo"], f["codigo"]))
    return filas
