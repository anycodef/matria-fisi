"""Herramientas de los agentes: definición (JSON Schema) + ejecución determinista.

Las herramientas son la frontera de confianza del sistema: reciben la identidad
del estudiante desde la sesión (nunca desde el LLM), ejecutan lógica
determinista y devuelven datos verificables. Ninguna herramienta puede aprobar
una matrícula: esa operación solo existe en la API de Coordinación.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from ..dominio import reglamento
from ..dominio.expediente import cursos_habilitados, nota_de, prerrequisitos_faltantes
from ..dominio.modelos import NOMBRE_DIA, EstadoRegla, Excepcion
from ..dominio.optimizador import buscar_combinaciones
from ..dominio.reglas import cruces
from ..servicios import ErrorMatricula, ServicioMatricula
from .traza import Traza


@dataclass
class Contexto:
    estudiante: str
    servicio: ServicioMatricula
    traza: Traza
    mensaje_usuario: str
    adjuntos: list[dict] = field(default_factory=list)
    propuesta_id: str | None = None

    @property
    def cat(self):
        return self.servicio.cat


@dataclass
class Herramienta:
    nombre: str
    descripcion: str
    parametros: dict[str, Any]
    funcion: Callable[..., dict]
    resumir: Callable[[dict], str] = lambda r: ""

    def definicion(self) -> dict:
        return {
            "name": self.nombre,
            "description": self.descripcion,
            "input_schema": {
                "type": "object",
                "properties": self.parametros,
                "required": list(self.parametros),
                "additionalProperties": False,
            },
            "strict": True,
        }


# ------------------------------------------------------------------ utilidades
def detalle_secciones(ctx: Contexto, ids: list[str]) -> list[dict]:
    salida = []
    for sid in ids:
        s = ctx.cat.seccion(sid)
        if not s:
            continue
        c = ctx.cat.cursos[s.curso]
        salida.append(
            {
                "id": s.id,
                "curso": c.codigo,
                "nombre": c.nombre,
                "creditos": c.creditos,
                "ciclo": c.ciclo,
                "grupo": s.grupo,
                "docente": s.docente,
                "vacantes": s.vacantes,
                "capacidad": s.capacidad,
                "bloques": [b.model_dump() for b in s.bloques],
            }
        )
    return salida


def adjuntar(ctx: Contexto, tipo: str, datos: dict) -> None:
    ctx.adjuntos.append({"tipo": tipo, **datos})


AFIRMATIVO = re.compile(
    r"(^\s*si\b|\bsí\b|\b(confirmo|confirmar|env[ií]a(la|lo|r)?|adelante|dale|de acuerdo|ok|"
    r"okay|acepto|procede|hazlo|m[aá]ndala|mandar)\b)",
    re.I,
)
NEGATIVO = re.compile(
    r"\b(no (la |lo )?(env[ií]es|mandes|confirmes)|todav[ií]a no|a[uú]n no|espera|cancela)\b",
    re.I,
)


def consentimiento_explicito(mensaje: str) -> bool:
    """Verificación determinista de que el estudiante pidió enviar su solicitud.

    Una pregunta ("¿qué pasa si la envío?") nunca cuenta como consentimiento.
    """
    if "?" in mensaje or "¿" in mensaje:
        return False
    return bool(AFIRMATIVO.search(mensaje)) and not NEGATIVO.search(mensaje)


# ---------------------------------------------------------- herramientas comunes
def h_consultar_reglamento(ctx: Contexto, tema: str) -> dict:
    arts = reglamento.buscar(tema)
    if arts:
        adjuntar(ctx, "reglamento", {"tema": tema, "articulos": arts})
    return {
        "tema": tema,
        "articulos": arts or [],
        "nota": "" if arts else "No se encontraron artículos relacionados.",
    }


T_REGLAMENTO = Herramienta(
    "consultar_reglamento",
    "Busca artículos del reglamento de matrícula relacionados con un tema y devuelve su texto "
    "literal para citarlo. Úsala ante preguntas normativas (límites de créditos, riesgo "
    "académico, excepciones, cruces, etc.).",
    {"tema": {"type": "string", "description": "Tema o pregunta en lenguaje natural."}},
    h_consultar_reglamento,
    lambda r: ", ".join(a["articulo"] for a in r["articulos"]) or "sin coincidencias",
)


# ------------------------------------------------------ herramientas especialista
def h_consultar_expediente(ctx: Contexto) -> dict:
    exp = ctx.servicio.expediente(ctx.estudiante)
    datos = exp.model_dump(mode="json", exclude={"historial"})
    datos["desaprobados_pendientes"] = [
        {
            "curso": c,
            "nombre": ctx.cat.cursos[c].nombre,
            "veces": n,
            "ofertado": ctx.cat.se_ofrece(c),
        }
        for c, n in exp.desaprobados_pendientes.items()
    ]
    datos["matricula_confirmada"] = bool(ctx.servicio.matricula_confirmada(ctx.estudiante))
    return datos


def h_listar_habilitados(ctx: Contexto) -> dict:
    exp = ctx.servicio.expediente(ctx.estudiante)
    filas = cursos_habilitados(exp, ctx.cat)
    adjuntar(ctx, "habilitados", {"cursos": filas, "limite_creditos": exp.limite_creditos})
    return {"limite_creditos": exp.limite_creditos, "cursos": filas}


def h_consultar_oferta(ctx: Contexto, cursos: list[str]) -> dict:
    salida = {}
    for c in cursos:
        curso = ctx.cat.curso(c)
        if not curso:
            salida[c] = {"error": "Curso inexistente en el plan."}
            continue
        salida[curso.codigo] = {
            "nombre": curso.nombre,
            "creditos": curso.creditos,
            "secciones": [
                {
                    "id": s.id,
                    "docente": s.docente,
                    "vacantes": s.vacantes,
                    "horario": [
                        f"{NOMBRE_DIA[b.dia]} {b.inicio}-{b.fin} {b.tipo} ({b.aula})"
                        for b in s.bloques
                    ],
                }
                for s in ctx.cat.secciones_de(curso.codigo)
            ],
        }
    return {"periodo": ctx.cat.periodo, "oferta": salida}


def h_verificar_prerrequisitos(ctx: Contexto, cursos: list[str]) -> dict:
    exp = ctx.servicio.expediente(ctx.estudiante)
    salida = []
    for c in cursos:
        curso = ctx.cat.curso(c)
        if not curso:
            salida.append({"curso": c, "error": "Curso inexistente"})
            continue
        faltan = prerrequisitos_faltantes(curso, exp)
        cred_ok = exp.creditos_aprobados >= curso.creditos_requeridos
        salida.append(
            {
                "curso": curso.codigo,
                "nombre": curso.nombre,
                "ya_aprobado": curso.codigo in exp.aprobados,
                "prerrequisitos": [
                    {
                        "curso": p,
                        "nombre": ctx.cat.cursos[p].nombre,
                        "aprobado": p in exp.aprobados,
                        "nota": (nota_de(exp, p) or (None,))[0],
                    }
                    for p in curso.prerrequisitos
                ],
                "creditos_requeridos": curso.creditos_requeridos,
                "cumple_creditos": cred_ok,
                "habilitado": not faltan and cred_ok and curso.codigo not in exp.aprobados,
            }
        )
    return {"resultados": salida}


def h_verificar_cruces(ctx: Contexto, secciones: list[str]) -> dict:
    secs = [s for sid in secciones if (s := ctx.cat.seccion(sid))]
    hallados = cruces(secs)
    return {"secciones": [s.id for s in secs], "hay_cruces": bool(hallados), "cruces": hallados}


def h_buscar_combinaciones(
    ctx: Contexto, cursos: list[str], turno: str, secciones_fijas: list[str]
) -> dict:
    res = buscar_combinaciones(cursos, ctx.cat, turno=turno, fijas=secciones_fijas)  # type: ignore[arg-type]
    for combo in res["combinaciones"]:
        combo["detalle"] = detalle_secciones(ctx, combo["secciones"])
    adjuntar(ctx, "combinaciones", res)
    # Al LLM le basta un resumen compacto (los detalles van al front).
    return {
        **res,
        "combinaciones": [
            {k: v for k, v in c.items() if k != "detalle"} for c in res["combinaciones"]
        ],
    }


def h_validar_propuesta(ctx: Contexto, secciones: list[str], excepcion_justificacion: str) -> dict:
    exc = (
        Excepcion(justificacion=excepcion_justificacion.strip())
        if excepcion_justificacion.strip()
        else None
    )
    sol = ctx.servicio.registrar_propuesta(ctx.estudiante, secciones, exc, ctx.traza.id)
    ctx.propuesta_id = sol.id
    d = sol.dictamen
    for r in d.resultados:
        ctx.traza.emitir(
            "herramienta",
            "regla",
            f"{r.regla} · {r.nombre}",
            r.detalle,
            datos=r.model_dump(mode="json"),
            estado=r.estado.value,
        )
    ctx.traza.emitir(
        "especialista",
        "dictamen",
        f"Dictamen: {d.veredicto.value}",
        d.resumen,
        datos={
            "propuesta_id": sol.id,
            "veredicto": d.veredicto.value,
            "creditos": d.creditos_totales,
        },
    )
    for previo in ctx.adjuntos:
        if previo["tipo"] == "dictamen":
            previo["vigente"] = False
    adjuntar(
        ctx,
        "dictamen",
        {
            "propuesta_id": sol.id,
            "vigente": True,
            "estado": sol.estado.value,
            "dictamen": d.model_dump(mode="json"),
            "secciones": detalle_secciones(ctx, d.secciones),
        },
    )
    return {
        "propuesta_id": sol.id,
        "veredicto": d.veredicto.value,
        "creditos_totales": d.creditos_totales,
        "limite_creditos": d.limite_creditos,
        "resumen": d.resumen,
        "incumplimientos": [
            r.model_dump(mode="json") for r in d.resultados if r.estado != EstadoRegla.CUMPLE
        ],
        "nota": "La propuesta queda como BORRADOR. Solo el estudiante puede enviarla a "
        "Coordinación y solo Coordinación puede confirmar la matrícula.",
    }


ESPECIALISTA: dict[str, Herramienta] = {
    h.nombre: h
    for h in [
        Herramienta(
            "consultar_expediente",
            "Devuelve la situación académica del estudiante de la sesión: créditos aprobados, "
            "promedio ponderado, condición (regular/destacado/riesgo), límite y mínimo de créditos, "
            "cursos desaprobados pendientes.",
            {},
            h_consultar_expediente,
            lambda r: (
                f"{r['creditos_aprobados']} créditos · prom. {r['promedio_ponderado']} · "
                f"{r['condicion']} · límite {r['limite_creditos']}"
            ),
        ),
        Herramienta(
            "listar_cursos_habilitados",
            "Lista los cursos pendientes ofertados en el periodo con su habilitación (prerrequisitos "
            "y créditos), prioridad (obligatoria = desaprobado, plan, adelanto) y secciones.",
            {},
            h_listar_habilitados,
            lambda r: (
                f"{sum(c['habilitado'] for c in r['cursos'])} habilitados de "
                f"{len(r['cursos'])} pendientes"
            ),
        ),
        Herramienta(
            "consultar_oferta",
            "Devuelve las secciones, docentes, horarios y vacantes de los cursos indicados.",
            {
                "cursos": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Códigos de curso, p. ej. ['IS601'].",
                }
            },
            h_consultar_oferta,
            lambda r: f"{sum(len(v.get('secciones', [])) for v in r['oferta'].values())} secciones",
        ),
        Herramienta(
            "verificar_prerrequisitos",
            "Verifica, para cada curso, si el estudiante aprobó sus prerrequisitos y si cumple el "
            "requisito de créditos acumulados.",
            {"cursos": {"type": "array", "items": {"type": "string"}}},
            h_verificar_prerrequisitos,
            lambda r: ", ".join(
                f"{x['curso']} {'✓' if x.get('habilitado') else '✗'}" for x in r["resultados"]
            ),
        ),
        Herramienta(
            "verificar_cruces",
            "Detecta superposiciones de horario entre las secciones indicadas.",
            {
                "secciones": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "IDs de sección, p. ej. ['IS601-G1', 'IS602-G2'].",
                }
            },
            h_verificar_cruces,
            lambda r: f"{len(r['cruces'])} cruce(s)" if r["hay_cruces"] else "sin cruces",
        ),
        Herramienta(
            "buscar_combinaciones",
            "Busca combinaciones de secciones SIN cruces y con vacantes para un conjunto de cursos, "
            "ordenadas por calidad del horario (menos horas muertas y días). Si no hay combinación "
            "completa, diagnostica los cursos incompatibles y sugiere cuál descartar.",
            {
                "cursos": {"type": "array", "items": {"type": "string"}},
                "turno": {
                    "type": "string",
                    "enum": ["manana", "tarde", "noche", "indiferente"],
                    "description": "Preferencia de turno del estudiante.",
                },
                "secciones_fijas": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Secciones que deben mantenerse (puede ser []).",
                },
            },
            h_buscar_combinaciones,
            lambda r: (
                f"{r['total_encontradas']} combinación(es)"
                + ("" if r["completa"] else " · parcial")
            ),
        ),
        Herramienta(
            "validar_propuesta",
            "Ejecuta el motor de reglas completo (R01-R10) sobre una propuesta de secciones y la "
            "registra como BORRADOR. Devuelve el dictamen oficial (APTO / APTO_CON_OBSERVACIONES / "
            "NO_APTO). Es la única fuente válida de dictamen: llámala siempre antes de concluir.",
            {
                "secciones": {"type": "array", "items": {"type": "string"}},
                "excepcion_justificacion": {
                    "type": "string",
                    "description": "Justificación si el estudiante pidió excepción al límite de "
                    "créditos; cadena vacía si no la pidió.",
                },
            },
            h_validar_propuesta,
            lambda r: f"{r['veredicto']} · {r['creditos_totales']} créditos · {r['propuesta_id']}",
        ),
        T_REGLAMENTO,
    ]
}


# ------------------------------------------------------- herramientas orquestador
def h_resolver_cursos(ctx: Contexto, textos: list[str]) -> dict:
    salida = {}
    for t in textos:
        cands = ctx.cat.buscar_cursos(t, limite=3)
        salida[t] = [
            {
                "codigo": c.codigo,
                "nombre": c.nombre,
                "ciclo": c.ciclo,
                "creditos": c.creditos,
                "confianza": p,
            }
            for c, p in cands
        ]
    return {"resoluciones": salida}


def h_estado_matricula(ctx: Contexto) -> dict:
    est = ctx.servicio.estado_estudiante(ctx.estudiante)

    def resumen(s):
        if not s:
            return None
        return {
            "id": s.id,
            "estado": s.estado.value,
            "secciones": s.secciones,
            "creditos": s.dictamen.creditos_totales,
            "veredicto": s.dictamen.veredicto.value,
            "decision": s.decision.model_dump() if s.decision else None,
            "constancia": s.constancia,
            "actualizada": s.actualizada,
        }

    datos = {k: resumen(est[k]) for k in ("confirmada", "pendiente", "borrador")}
    datos["ultimas"] = [resumen(s) for s in est["historial"][:5]]
    adjuntar(ctx, "estado", datos)
    return datos


def h_enviar_a_coordinacion(
    ctx: Contexto, propuesta_id: str, mensaje_para_coordinacion: str
) -> dict:
    if not consentimiento_explicito(ctx.mensaje_usuario):
        ctx.traza.emitir(
            "sistema",
            "aviso",
            "Consentimiento no verificado",
            "El último mensaje del estudiante no confirma explícitamente el envío.",
        )
        return {
            "enviado": False,
            "motivo": "El estudiante no confirmó explícitamente el envío en su último "
            "mensaje. Pregúntale si desea enviar la propuesta a Coordinación.",
        }
    sol = ctx.servicio.enviar_a_coordinacion(
        propuesta_id, ctx.estudiante, mensaje_para_coordinacion, actor="orquestador"
    )
    ctx.traza.emitir(
        "coordinacion",
        "puerta",
        "En espera de Coordinación Académica",
        f"{sol.id} entra a la cola de aprobación. La matrícula NO está confirmada "
        "hasta que Coordinación la apruebe.",
        datos={"solicitud": sol.id},
    )
    adjuntar(
        ctx,
        "solicitud",
        {
            "id": sol.id,
            "estado": sol.estado.value,
            "secciones": detalle_secciones(ctx, sol.secciones),
            "creditos": sol.dictamen.creditos_totales,
        },
    )
    return {
        "enviado": True,
        "solicitud": sol.id,
        "estado": sol.estado.value,
        "nota": "Pendiente de aprobación de Coordinación. NO está confirmada.",
    }


ESQUEMA_ESPECIALISTA = {
    "encargo": {
        "type": "string",
        "description": "Qué debe resolver el especialista, en una o dos frases, con "
        "todo el contexto relevante de la conversación.",
    },
    "cursos": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Códigos de curso ya resueltos (puede ser []).",
    },
    "secciones_preferidas": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Secciones que pidió el estudiante (puede ser []).",
    },
    "turno": {"type": "string", "enum": ["manana", "tarde", "noche", "indiferente"]},
    "excepcion_justificacion": {
        "type": "string",
        "description": "Justificación de excepción de créditos si el "
        "estudiante la pidió; cadena vacía si no.",
    },
}

ORQUESTADOR: dict[str, Herramienta] = {
    h.nombre: h
    for h in [
        Herramienta(
            "resolver_cursos",
            "Convierte menciones libres de cursos ('bd 2', 'redes 1', 'IA') en códigos del plan "
            "con un nivel de confianza.",
            {"textos": {"type": "array", "items": {"type": "string"}}},
            h_resolver_cursos,
            lambda r: "; ".join(
                f"{k}→{v[0]['codigo'] if v else '?'}" for k, v in r["resoluciones"].items()
            ),
        ),
        Herramienta(
            "consultar_especialista",
            "Delega en el Especialista Académico toda validación: prerrequisitos, cruces de "
            "horario, créditos, vacantes, armado de horario y dictamen. Devuelve su informe y, si "
            "corresponde, el ID de la propuesta validada.",
            ESQUEMA_ESPECIALISTA,
            lambda ctx, **_: {},  # la ejecuta el runtime (sub-agente)
            lambda r: r.get("veredicto") or "informe recibido",
        ),
        Herramienta(
            "estado_matricula",
            "Consulta el estado de las solicitudes del estudiante (borrador, pendiente de "
            "Coordinación, aprobada con constancia, observada o rechazada).",
            {},
            h_estado_matricula,
            lambda r: (
                f"confirmada {r['confirmada']['id']}"
                if r["confirmada"]
                else f"pendiente {r['pendiente']['id']}"
                if r["pendiente"]
                else f"borrador {r['borrador']['id']}"
                if r["borrador"]
                else "sin solicitudes"
            ),
        ),
        Herramienta(
            "enviar_a_coordinacion",
            "Envía una propuesta validada (BORRADOR) a la cola de Coordinación Académica. Úsala "
            "SOLO si el estudiante lo pidió explícitamente en su último mensaje. No confirma la "
            "matrícula: queda pendiente de aprobación humana.",
            {
                "propuesta_id": {"type": "string"},
                "mensaje_para_coordinacion": {
                    "type": "string",
                    "description": "Nota breve del estudiante para Coordinación (puede ser vacía).",
                },
            },
            h_enviar_a_coordinacion,
            lambda r: f"{r.get('solicitud', '')} {r.get('estado', r.get('motivo', ''))}".strip(),
        ),
        T_REGLAMENTO,
    ]
}


# --------------------------------------------------------------------- ejecución
def ejecutar(
    ctx: Contexto, catalogo: dict[str, Herramienta], nombre: str, args: dict, agente: str
) -> tuple[dict, bool]:
    """Ejecuta una herramienta emitiendo eventos de traza. Devuelve (resultado, es_error)."""
    h = catalogo.get(nombre)
    ev = ctx.traza.emitir(agente, "herramienta", nombre, "", datos={"entrada": args})  # type: ignore[arg-type]
    if h is None:
        res = {"error": f"Herramienta desconocida: {nombre}"}
        ctx.traza.emitir("herramienta", "error", nombre, res["error"], padre_evento=ev["id"])
        return res, True
    with ctx.traza.cronometro() as t:
        try:
            res, err = h.funcion(ctx, **args), False
        except ErrorMatricula as e:
            res, err = {"error": e.mensaje, "codigo": e.codigo, **e.datos}, True
        except TypeError as e:  # argumentos inválidos generados por el modelo
            res, err = {"error": f"Argumentos inválidos: {e}"}, True
    resumen = res.get("error") if err else h.resumir(res)
    ctx.traza.emitir(
        "herramienta",
        "error" if err else "resultado",
        nombre,
        resumen or "",
        datos={"salida": res},
        duracion_ms=t["ms"],
        padre_evento=ev["id"],
    )
    return res, err


def a_json(res: dict) -> str:
    return json.dumps(res, ensure_ascii=False, default=str)
