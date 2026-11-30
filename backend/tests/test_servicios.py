import pytest
from conftest import ANA, BRUNO, DIEGO

from matria.dominio.modelos import Decision, EstadoSolicitud, Excepcion
from matria.servicios import ErrorMatricula

VALIDA = ["IS601-G1", "IS602-G2", "IS603-G1", "IS604-G1"]


def test_propuesta_queda_en_borrador(servicio):
    sol = servicio.registrar_propuesta(ANA, VALIDA)
    assert sol.estado == EstadoSolicitud.BORRADOR
    assert servicio.matricula_confirmada(ANA) is None


def test_nueva_propuesta_anula_borrador_anterior(servicio):
    a = servicio.registrar_propuesta(ANA, VALIDA)
    servicio.registrar_propuesta(ANA, VALIDA[:2])
    assert servicio.repo.solicitud(a.id).estado == EstadoSolicitud.ANULADA


def test_no_se_envia_propuesta_no_apta(servicio):
    sol = servicio.registrar_propuesta(BRUNO, ["IS401-G1"])
    with pytest.raises(ErrorMatricula) as e:
        servicio.enviar_a_coordinacion(sol.id, BRUNO)
    assert e.value.codigo == "no_apto"


def test_no_se_envia_solicitud_ajena(servicio):
    sol = servicio.registrar_propuesta(ANA, VALIDA)
    with pytest.raises(ErrorMatricula):
        servicio.enviar_a_coordinacion(sol.id, BRUNO)


def test_flujo_completo_con_aprobacion(servicio):
    sol = servicio.registrar_propuesta(ANA, VALIDA)
    servicio.enviar_a_coordinacion(sol.id, ANA, "Gracias")
    antes = servicio.cat.seccion("IS601-G1").matriculados
    aprobada = servicio.decidir(sol.id, Decision(decision="aprobar"))
    assert aprobada.estado == EstadoSolicitud.APROBADA
    assert aprobada.constancia.startswith("MAT-2027I-")
    assert servicio.cat.seccion("IS601-G1").matriculados == antes + 1
    acciones = [a["accion"] for a in servicio.repo.auditoria(ANA)]
    assert acciones[:3] == ["solicitud_aprobada", "enviada_a_coordinacion", "propuesta_validada"]


def test_solo_pendientes_se_deciden(servicio):
    sol = servicio.registrar_propuesta(ANA, VALIDA)
    with pytest.raises(ErrorMatricula):
        servicio.decidir(sol.id, Decision(decision="aprobar"))


def test_observar_requiere_comentario(servicio):
    sol = servicio.registrar_propuesta(ANA, VALIDA)
    servicio.enviar_a_coordinacion(sol.id, ANA)
    with pytest.raises(ErrorMatricula):
        servicio.decidir(sol.id, Decision(decision="observar"))
    obs = servicio.decidir(sol.id, Decision(decision="observar", comentario="Cambia IS604"))
    assert obs.estado == EstadoSolicitud.OBSERVADA


def test_excepcion_debe_aprobarse_expresamente(servicio):
    secs = ["IS301-G1", "IS302-G1", "IS303-G2", "IS304-G1", "IS305-G1", "IS405-G1"]
    sol = servicio.registrar_propuesta(DIEGO, secs, Excepcion(justificacion="trabajo"))
    servicio.enviar_a_coordinacion(sol.id, DIEGO)
    with pytest.raises(ErrorMatricula) as e:
        servicio.decidir(sol.id, Decision(decision="aprobar"))
    assert e.value.codigo == "excepcion_no_aprobada"
    ok = servicio.decidir(sol.id, Decision(decision="aprobar", aprobar_excepcion=True))
    assert ok.estado == EstadoSolicitud.APROBADA


def test_revalidacion_final_detecta_vacantes_agotadas(servicio):
    sol = servicio.registrar_propuesta(ANA, ["IS601-G2", "IS603-G1"])
    servicio.enviar_a_coordinacion(sol.id, ANA)
    servicio.cat.reservas["IS601-G2"] = 5  # la sección se llenó mientras esperaba
    with pytest.raises(ErrorMatricula) as e:
        servicio.decidir(sol.id, Decision(decision="aprobar"))
    assert e.value.codigo == "revalidacion_fallida"
    assert servicio.repo.solicitud(sol.id).estado == EstadoSolicitud.PENDIENTE_COORDINACION
