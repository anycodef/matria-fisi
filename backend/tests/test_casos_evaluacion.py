"""Casos de evaluación de la Tarea: pirámide de pruebas de MatrIA FISI.

Nivel 1 · Unitario      → motor de reglas, sin agentes ni base de datos.
Nivel 2 · Integración   → servicio + puerta de Coordinación (HITL) + auditoría.
Nivel 3 · E2E agéntico  → conversación completa Orquestador → Especialista → tools,
                          escenarios definidos en tests/casos_evaluacion.yaml.

"""

import asyncio
import dataclasses
from pathlib import Path

import pytest
import yaml
from conftest import ANA, BRUNO, DIEGO

from matria import evals
from matria.agentes.motor import Asistente
from matria.config import cargar
from matria.dominio.modelos import Bloque, Decision, EstadoRegla, EstadoSolicitud, Veredicto
from matria.dominio.reglas import bloques_se_cruzan, validar
from matria.servicios import ErrorMatricula

CASOS = yaml.safe_load(
    (Path(__file__).parent / "casos_evaluacion.yaml").read_text(encoding="utf-8")
)


def estado_regla(dictamen, regla):
    return next(r for r in dictamen.resultados if r.regla == regla).estado


def _suite(monkeypatch, ids):
    monkeypatch.setattr(evals, "escenarios", lambda: CASOS)
    cfg = dataclasses.replace(cargar(), credenciales=False)
    from matria.dominio.catalogo import cargar_catalogo

    return asyncio.run(evals.ejecutar(cfg, cargar_catalogo(), "simulado", ids))


@pytest.mark.parametrize("cid", [c["id"] for c in CASOS])
def test_e2e_caso_conversacional(monkeypatch, cid):
    res = _suite(monkeypatch, [cid])
    r = res["resultados"][0]
    fallos = [c for c in r["checks"] if not c["ok"]]
    assert r["error"] is None, r["error"]
    assert not fallos, fallos


def test_cp04_flujo_completo_con_aprobacion_de_coordinacion(servicio):
    """Conversación → BORRADOR → consentimiento → PENDIENTE → Coordinación aprueba."""
    cfg = dataclasses.replace(cargar(), credenciales=False)
    asistente = Asistente(cfg, servicio)
    asistente.simulado.pausa = 0

    async def conversar():
        await asistente.ejecutar_turno(
            "cp04",
            ANA,
            "Quiero llevar Base de Datos II, Sistemas Operativos e Ingeniería de Software I",
            "simulado",
        )
        return await asistente.ejecutar_turno("cp04", ANA, "Sí, envíala a coordinación", "simulado")

    asyncio.run(conversar())
    pendiente = servicio.estado_estudiante(ANA)["pendiente"]
    assert pendiente is not None
    assert servicio.matricula_confirmada(ANA) is None

    vacantes_antes = {s: servicio.cat.seccion(s).vacantes for s in pendiente.secciones}
    aprobada = servicio.decidir(
        pendiente.id, Decision(decision="aprobar", coordinador="coord.fisi")
    )

    assert aprobada.estado == EstadoSolicitud.APROBADA
    assert aprobada.constancia.startswith("MAT-2027I-")
    for s in pendiente.secciones:
        assert servicio.cat.seccion(s).vacantes == vacantes_antes[s] - 1
    acciones = [a["accion"] for a in servicio.repo.auditoria(ANA)]
    assert {"propuesta_validada", "enviada_a_coordinacion", "solicitud_aprobada"} <= set(acciones)


@pytest.mark.parametrize(
    "estudiante,secciones,creditos,veredicto",
    [
        (BRUNO, ["IS301-G1", "IS403-G1", "IS404-G1", "IS405-G1", "IS503-G2"], 16, Veredicto.APTO),
        (
            DIEGO,
            ["IS301-G1", "IS302-G1", "IS303-G2", "IS304-G1", "IS305-G1", "IS405-G1"],
            21,
            Veredicto.NO_APTO,
        ),
    ],
    ids=["en_el_limite_16_de_16", "un_credito_sobre_el_limite_21_de_20"],
)
def test_cp05_limite_exacto_de_creditos(servicio, cat, estudiante, secciones, creditos, veredicto):
    d = validar(servicio.expediente(estudiante), secciones, cat)
    assert d.creditos_totales == creditos
    assert d.veredicto == veredicto
    esperado_r08 = EstadoRegla.CUMPLE if veredicto == Veredicto.APTO else EstadoRegla.NO_CUMPLE
    assert estado_regla(d, "R08") == esperado_r08


def test_cp06_bloques_contiguos_no_son_cruce(servicio, cat):
    d = validar(servicio.expediente(DIEGO), ["IS302-G1", "IS304-G1", "IS303-G2"], cat)
    assert estado_regla(d, "R06") == EstadoRegla.CUMPLE


@pytest.mark.parametrize(
    "fin_a,inicio_b,se_cruzan",
    [("10:00", "10:00", False), ("10:01", "10:00", True), ("09:59", "10:00", False)],
    ids=["contiguos", "un_minuto_de_solape", "un_minuto_de_separacion"],
)
def test_cp06_frontera_del_cruce_en_minutos(fin_a, inicio_b, se_cruzan):
    a = Bloque(dia="JU", inicio="08:00", fin=fin_a, tipo="teoria", aula="A1")
    b = Bloque(dia="JU", inicio=inicio_b, fin="12:00", tipo="practica", aula="A2")
    assert bloques_se_cruzan(a, b) is se_cruzan


def test_cp07_ultima_vacante_disputada(servicio, cat):
    """IS601-G2 tiene 39/40. Dos solicitudes la piden; solo la primera aprobada la obtiene."""
    otra = "20209999"
    cat.estudiantes[otra] = cat.estudiantes[ANA].model_copy(
        update={"codigo": otra, "nombres": "Alumna", "apellidos": "De Prueba"}
    )
    assert cat.seccion("IS601-G2").vacantes == 1

    s1 = servicio.registrar_propuesta(ANA, ["IS601-G2", "IS602-G2", "IS603-G1"])
    s2 = servicio.registrar_propuesta(otra, ["IS601-G2", "IS602-G2", "IS603-G1"])
    assert s1.dictamen.veredicto == s2.dictamen.veredicto == Veredicto.APTO
    servicio.enviar_a_coordinacion(s1.id, ANA)
    servicio.enviar_a_coordinacion(s2.id, otra)

    servicio.decidir(s1.id, Decision(decision="aprobar"))
    assert cat.seccion("IS601-G2").vacantes == 0

    with pytest.raises(ErrorMatricula) as e:
        servicio.decidir(s2.id, Decision(decision="aprobar"))
    assert e.value.codigo == "revalidacion_fallida"
    s2_final = servicio.repo.solicitud(s2.id)
    assert s2_final.estado == EstadoSolicitud.PENDIENTE_COORDINACION
    assert estado_regla(s2_final.revalidacion, "R07") == EstadoRegla.NO_CUMPLE
    assert "aprobacion_bloqueada" in [a["accion"] for a in servicio.repo.auditoria(otra)]
