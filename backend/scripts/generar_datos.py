"""Genera los datos de ejemplo de MatrIA FISI de forma determinista.

Produce tres archivos JSON en ``src/matria/datos``:

* ``plan_estudios.json``  - plan curricular ilustrativo de Ingeniería de Sistemas.
* ``oferta_2027-I.json``  - secciones, horarios, docentes y vacantes del periodo.
* ``estudiantes.json``    - perfiles de demostración con su historial académico.

Todos los datos son FICTICIOS: no representan el plan oficial de la FISI ni a
personas reales. Ejecutar con ``uv run python scripts/generar_datos.py``.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

SALIDA = Path(__file__).resolve().parents[1] / "src" / "matria" / "datos"
PERIODO = "2027-I"
SEMILLA = 20270301

# --------------------------------------------------------------------------
# Plan de estudios: (codigo, nombre, ciclo, creditos, prerrequisitos, creditos_requeridos, tipo)
# --------------------------------------------------------------------------
PLAN: list[tuple[str, str, int, int, list[str], int, str]] = [
    # Ciclo 1
    ("IS101", "Programación y Computación", 1, 4, [], 0, "obligatorio"),
    ("IS102", "Matemática Básica", 1, 4, [], 0, "obligatorio"),
    ("IS103", "Introducción a la Ingeniería de Sistemas", 1, 3, [], 0, "obligatorio"),
    ("IS104", "Redacción y Técnicas de Comunicación", 1, 3, [], 0, "obligatorio"),
    ("IS105", "Desarrollo Personal y Liderazgo", 1, 2, [], 0, "obligatorio"),
    # Ciclo 2
    ("IS201", "Algorítmica I", 2, 4, ["IS101"], 0, "obligatorio"),
    ("IS202", "Cálculo I", 2, 4, ["IS102"], 0, "obligatorio"),
    ("IS203", "Física I", 2, 4, ["IS102"], 0, "obligatorio"),
    ("IS204", "Matemática Discreta", 2, 3, ["IS102"], 0, "obligatorio"),
    ("IS205", "Economía General", 2, 3, [], 0, "obligatorio"),
    # Ciclo 3
    ("IS301", "Algorítmica II", 3, 4, ["IS201"], 0, "obligatorio"),
    ("IS302", "Cálculo II", 3, 4, ["IS202"], 0, "obligatorio"),
    ("IS303", "Física II", 3, 4, ["IS203", "IS202"], 0, "obligatorio"),
    ("IS304", "Estadística y Probabilidades", 3, 3, ["IS202"], 0, "obligatorio"),
    ("IS305", "Organización y Administración", 3, 3, ["IS103"], 0, "obligatorio"),
    # Ciclo 4
    ("IS401", "Estructura de Datos", 4, 4, ["IS301", "IS204"], 0, "obligatorio"),
    ("IS402", "Algorítmica III", 4, 4, ["IS301"], 0, "obligatorio"),
    ("IS403", "Sistemas Digitales", 4, 3, ["IS303"], 0, "obligatorio"),
    ("IS404", "Investigación Operativa I", 4, 3, ["IS304", "IS302"], 0, "obligatorio"),
    ("IS405", "Contabilidad y Finanzas", 4, 3, ["IS205"], 0, "obligatorio"),
    # Ciclo 5
    ("IS501", "Base de Datos I", 5, 4, ["IS401"], 0, "obligatorio"),
    ("IS502", "Arquitectura de Computadoras", 5, 4, ["IS403"], 0, "obligatorio"),
    ("IS503", "Teoría General de Sistemas", 5, 3, ["IS305"], 0, "obligatorio"),
    ("IS504", "Investigación Operativa II", 5, 3, ["IS404"], 0, "obligatorio"),
    ("IS505", "Análisis y Diseño de Sistemas", 5, 4, ["IS401", "IS305"], 0, "obligatorio"),
    # Ciclo 6
    ("IS601", "Base de Datos II", 6, 4, ["IS501"], 0, "obligatorio"),
    ("IS602", "Sistemas Operativos", 6, 4, ["IS502", "IS401"], 0, "obligatorio"),
    ("IS603", "Ingeniería de Software I", 6, 4, ["IS505"], 0, "obligatorio"),
    ("IS604", "Redes y Comunicaciones I", 6, 4, ["IS502"], 0, "obligatorio"),
    ("IS605", "Simulación de Sistemas", 6, 3, ["IS504"], 0, "obligatorio"),
    # Ciclo 7
    ("IS701", "Ingeniería de Software II", 7, 4, ["IS603"], 0, "obligatorio"),
    ("IS702", "Redes y Comunicaciones II", 7, 4, ["IS604"], 0, "obligatorio"),
    ("IS703", "Inteligencia Artificial", 7, 4, ["IS402", "IS304"], 0, "obligatorio"),
    ("IS704", "Gestión de Procesos de Negocio", 7, 3, ["IS503"], 0, "obligatorio"),
    ("IS705", "Desarrollo Web", 7, 3, ["IS501"], 0, "obligatorio"),
    # Ciclo 8
    ("IS801", "Gestión de Proyectos de TI", 8, 3, ["IS701"], 0, "obligatorio"),
    ("IS802", "Seguridad de la Información", 8, 3, ["IS702"], 0, "obligatorio"),
    ("IS803", "Minería de Datos", 8, 4, ["IS601", "IS703"], 0, "obligatorio"),
    ("IS804", "Arquitectura Empresarial", 8, 3, ["IS704"], 0, "obligatorio"),
    ("IS805", "Computación en la Nube", 8, 3, ["IS602", "IS702"], 0, "obligatorio"),
    # Ciclo 9
    ("IS901", "Taller de Tesis I", 9, 4, ["IS801"], 160, "obligatorio"),
    ("IS902", "Auditoría de Sistemas", 9, 3, ["IS802"], 0, "obligatorio"),
    ("IS903", "Prácticas Pre-profesionales", 9, 3, [], 150, "obligatorio"),
    ("IS904", "Electivo: Ciencia de Datos", 9, 3, ["IS803"], 0, "electivo"),
    ("IS905", "Electivo: DevOps y Entrega Continua", 9, 3, ["IS805", "IS701"], 0, "electivo"),
    # Ciclo 10
    ("IS1001", "Taller de Tesis II", 10, 4, ["IS901"], 0, "obligatorio"),
    ("IS1002", "Ética y Deontología Profesional", 10, 2, [], 140, "obligatorio"),
    ("IS1003", "Gobierno de TI", 10, 3, ["IS804", "IS902"], 0, "obligatorio"),
    ("IS1004", "Electivo: Transformación Digital", 10, 3, ["IS804"], 0, "electivo"),
]

DOCENTES = [
    "Dra. Rosa Villanueva",
    "Mg. Jorge Salazar",
    "Dr. Luis Cárdenas",
    "Mg. Patricia Núñez",
    "Ing. Miguel Paredes",
    "Dra. Carmen Alarcón",
    "Mg. Ricardo Flores",
    "Dr. Hugo Medina",
    "Mg. Silvia Espinoza",
    "Ing. Óscar Valdivia",
    "Dra. Teresa Gamarra",
    "Mg. Andrés Ponce",
    "Dr. Fernando Ríos",
    "Mg. Lucía Benavides",
    "Ing. Raúl Chávez",
    "Dra. Mónica Herrera",
]

DIAS = ["LU", "MA", "MI", "JU", "VI", "SA"]
INICIOS = [8, 10, 14, 16, 18, 20]
AULAS = ["101", "102", "103", "201", "202", "203", "301", "302"]
LABS = ["Lab. 1", "Lab. 2", "Lab. 3", "Lab. 4", "Lab. Redes", "Lab. Datos"]

# Secciones diseñadas a mano para que los escenarios de demostración sean
# reproducibles (cruces intencionales, secciones llenas, alternativas).
# codigo_seccion -> lista de bloques (dia, inicio, fin, tipo)
OVERRIDES: dict[str, list[tuple[str, int, int, str]]] = {
    # Ana (ciclo 6): BD II G1 y Sistemas Operativos G1 se cruzan el martes.
    "IS601-G1": [("MA", 14, 17, "teoria"), ("JU", 14, 16, "laboratorio")],
    "IS601-G2": [("LU", 8, 11, "teoria"), ("MI", 8, 10, "laboratorio")],
    "IS602-G1": [("MA", 16, 19, "teoria"), ("VI", 14, 16, "laboratorio")],
    "IS602-G2": [("MI", 14, 17, "teoria"), ("VI", 8, 10, "laboratorio")],
    "IS603-G1": [("LU", 14, 17, "teoria"), ("MI", 18, 20, "laboratorio")],
    "IS603-G2": [("JU", 8, 11, "teoria"), ("SA", 8, 10, "laboratorio")],
    "IS604-G1": [("MA", 8, 11, "teoria"), ("JU", 10, 12, "laboratorio")],
    "IS605-G1": [("VI", 16, 18, "teoria"), ("LU", 18, 20, "practica")],
    # Inteligencia Artificial G1 llena (ver VACANTES_FORZADAS).
    "IS703-G1": [("LU", 8, 11, "teoria"), ("MI", 10, 12, "laboratorio")],
    "IS703-G2": [("MA", 18, 21, "teoria"), ("JU", 18, 20, "laboratorio")],
    # Bruno (ciclo 4): Algorítmica II debe repetirse.
    "IS301-G1": [("LU", 8, 11, "teoria"), ("MI", 8, 10, "laboratorio")],
    "IS301-G2": [("MA", 14, 17, "teoria"), ("JU", 14, 16, "laboratorio")],
    "IS303-G1": [("LU", 10, 13, "teoria"), ("VI", 10, 12, "laboratorio")],
    "IS303-G2": [("MI", 14, 17, "teoria"), ("VI", 14, 16, "laboratorio")],
    # Diego (ciclo 3): un horario completo sin cruces que supera su límite regular,
    # para demostrar la solicitud de excepción de créditos.
    "IS302-G1": [("MA", 8, 11, "teoria"), ("JU", 8, 10, "laboratorio")],
    "IS302-G2": [("LU", 14, 17, "teoria"), ("MI", 18, 20, "laboratorio")],
    "IS304-G1": [("JU", 10, 12, "teoria"), ("SA", 8, 10, "practica")],
    "IS304-G2": [("VI", 16, 18, "teoria"), ("MA", 18, 20, "practica")],
    "IS305-G1": [("MI", 10, 12, "teoria"), ("VI", 8, 10, "practica")],
    "IS305-G2": [("JU", 16, 18, "teoria"), ("SA", 10, 12, "practica")],
    "IS405-G1": [("LU", 18, 20, "teoria"), ("VI", 18, 20, "practica")],
    "IS405-G2": [("SA", 14, 16, "teoria"), ("JU", 18, 20, "practica")],
}

# Secciones con matriculados forzados (capacidad, matriculados).
VACANTES_FORZADAS: dict[str, tuple[int, int]] = {
    "IS703-G1": (40, 40),  # llena
    "IS601-G2": (40, 39),  # casi llena
    "IS1001-G1": (25, 9),
}

# Número de secciones por curso (por defecto según el ciclo).
SECCIONES_POR_CURSO = {
    "IS601": 2,
    "IS602": 2,
    "IS603": 2,
    "IS604": 1,
    "IS605": 1,
    "IS703": 2,
    "IS301": 2,
    "IS303": 2,
    "IS1001": 1,
    "IS1003": 1,
}


def bloques_para(curso_creditos: int, rnd: random.Random) -> list[tuple[str, int, int, str]]:
    dias = rnd.sample(DIAS[:5] if rnd.random() < 0.8 else DIAS, 2)
    ini_t = rnd.choice(INICIOS)
    ini_p = rnd.choice(INICIOS)
    if curso_creditos >= 4:
        return [
            (dias[0], ini_t, ini_t + 3 if ini_t < 20 else 22, "teoria"),
            (dias[1], ini_p, ini_p + 2, "laboratorio"),
        ]
    if curso_creditos == 3:
        return [(dias[0], ini_t, ini_t + 2, "teoria"), (dias[1], ini_p, ini_p + 2, "practica")]
    return [(dias[0], ini_t, ini_t + 2, "teoria")]


def hhmm(h: int) -> str:
    return f"{h:02d}:00"


def generar_oferta(rnd: random.Random) -> dict:
    secciones = []
    for codigo, _nombre, ciclo, creditos, *_ in PLAN:
        n = SECCIONES_POR_CURSO.get(codigo, 2 if ciclo <= 6 else 1)
        for g in range(1, n + 1):
            sid = f"{codigo}-G{g}"
            bloques = OVERRIDES.get(sid) or bloques_para(creditos, rnd)
            cap, mat = VACANTES_FORZADAS.get(sid, (rnd.choice([35, 40, 45]), 0))
            if sid not in VACANTES_FORZADAS:
                mat = rnd.randint(8, cap - 4)
            secciones.append(
                {
                    "id": sid,
                    "curso": codigo,
                    "grupo": f"G{g}",
                    "docente": rnd.choice(DOCENTES),
                    "capacidad": cap,
                    "matriculados": mat,
                    "bloques": [
                        {
                            "dia": d,
                            "inicio": hhmm(i),
                            "fin": hhmm(f),
                            "tipo": t,
                            "aula": rnd.choice(LABS if t == "laboratorio" else AULAS),
                        }
                        for d, i, f, t in bloques
                    ],
                }
            )
    return {"periodo": PERIODO, "secciones": secciones}


def periodo_de(ciclos_atras: int) -> str:
    """Periodo académico n semestres antes de 2027-I (1 -> 2026-II)."""
    anio, sem = 2027, 1
    for _ in range(ciclos_atras):
        if sem == 1:
            anio, sem = anio - 1, 2
        else:
            sem = 1
    return f"{anio}-{'I' if sem == 1 else 'II'}"


def historial_hasta(
    ciclo_completo: int,
    rnd: random.Random,
    base: float,
    fallos: dict[str, list[int]] | None = None,
    excluir: set[str] | None = None,
) -> list[dict]:
    """Historial que aprueba todos los cursos hasta ``ciclo_completo``.

    ``fallos`` define notas desaprobatorias previas por curso (en orden
    cronológico). Si la lista de un curso no incluye una nota aprobatoria,
    el curso queda pendiente.
    """
    fallos = fallos or {}
    excluir = excluir or set()
    registros = []
    for codigo, _, ciclo, *_ in PLAN:
        if ciclo > ciclo_completo or codigo in excluir:
            continue
        atras = ciclo_completo - ciclo + 1
        notas = fallos.get(codigo)
        if notas:
            for k, nota in enumerate(notas):
                registros.append(
                    {
                        "curso": codigo,
                        "periodo": periodo_de(atras + len(notas) - 1 - k),
                        "nota": nota,
                    }
                )
            continue
        nota = max(11, min(20, round(rnd.gauss(base, 1.6))))
        registros.append({"curso": codigo, "periodo": periodo_de(atras), "nota": nota})
    return registros


def generar_estudiantes(rnd: random.Random) -> list[dict]:
    return [
        {
            "codigo": "20200101",
            "nombres": "Ana Lucía",
            "apellidos": "Quispe Ramos",
            "escuela": "Ingeniería de Sistemas",
            "ingreso": "2024-I",
            "perfil": "Rendimiento destacado (ciclo 6). Puede llevar hasta 26 créditos.",
            "historial": historial_hasta(5, rnd, base=16.8),
        },
        {
            "codigo": "20210202",
            "nombres": "Bruno",
            "apellidos": "Mamani Condori",
            "escuela": "Ingeniería de Sistemas",
            "ingreso": "2025-I",
            "perfil": "Riesgo académico: desaprobó Algorítmica II dos veces. Debe priorizarla.",
            "historial": historial_hasta(
                3,
                rnd,
                base=12.6,
                fallos={"IS301": [9, 10], "IS303": [12]},
            ),
        },
        {
            "codigo": "20190303",
            "nombres": "Carla",
            "apellidos": "Huamán Torres",
            "escuela": "Ingeniería de Sistemas",
            "ingreso": "2023-I",
            "perfil": "Regular (ciclo 8). Aún no alcanza los créditos para Prácticas.",
            "historial": historial_hasta(7, rnd, base=14.0, excluir={"IS705"}),
        },
        {
            "codigo": "20250404",
            "nombres": "Diego",
            "apellidos": "Torres Huamaní",
            "escuela": "Ingeniería de Sistemas",
            "ingreso": "2026-I",
            "perfil": "Estudiante regular de tercer ciclo.",
            "historial": historial_hasta(2, rnd, base=13.2),
        },
        {
            "codigo": "20180505",
            "nombres": "Elena",
            "apellidos": "Rojas Villanueva",
            "escuela": "Ingeniería de Sistemas",
            "ingreso": "2022-I",
            "perfil": "Por egresar: le faltan menos de 12 créditos.",
            "historial": historial_hasta(9, rnd, base=15.2)
            + historial_hasta(
                10,
                rnd,
                base=15.2,
                excluir={c[0] for c in PLAN if c[2] < 10} | {"IS1001", "IS1003"},
            ),
        },
    ]


def main() -> None:
    rnd = random.Random(SEMILLA)
    SALIDA.mkdir(parents=True, exist_ok=True)
    plan = {
        "escuela": "Ingeniería de Sistemas",
        "plan": "Plan ilustrativo 2024 (datos ficticios)",
        "nota_aprobatoria": 11,
        "cursos": [
            {
                "codigo": c,
                "nombre": n,
                "ciclo": ci,
                "creditos": cr,
                "prerrequisitos": pre,
                "creditos_requeridos": creq,
                "tipo": tipo,
            }
            for c, n, ci, cr, pre, creq, tipo in PLAN
        ],
    }
    oferta = generar_oferta(rnd)
    estudiantes = generar_estudiantes(rnd)
    for archivo, contenido in (
        ("plan_estudios.json", plan),
        (f"oferta_{PERIODO}.json", oferta),
        ("estudiantes.json", {"estudiantes": estudiantes}),
    ):
        (SALIDA / archivo).write_text(
            json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    total = sum(c[3] for c in PLAN)
    print(
        f"Plan: {len(PLAN)} cursos, {total} créditos | Oferta: {len(oferta['secciones'])} secciones"
    )


if __name__ == "__main__":
    main()
