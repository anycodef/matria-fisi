from conftest import ANA, BRUNO, CARLA, DIEGO, ELENA

from matria.dominio.modelos import Condicion, EstadoRegla, Excepcion, Veredicto
from matria.dominio.reglas import validar


def fallidas(d):
    return {r.regla for r in d.resultados if r.estado == EstadoRegla.NO_CUMPLE}


def test_expedientes_derivan_condicion(servicio):
    assert servicio.expediente(ANA).condicion == Condicion.DESTACADO
    assert servicio.expediente(BRUNO).condicion == Condicion.RIESGO
    assert servicio.expediente(BRUNO).limite_creditos == 16
    assert servicio.expediente(CARLA).condicion == Condicion.REGULAR
    assert servicio.expediente(ELENA).minimo_creditos == 7


def test_propuesta_valida(servicio, cat):
    d = validar(servicio.expediente(ANA), ["IS601-G1", "IS602-G2", "IS603-G1", "IS604-G1"], cat)
    assert d.veredicto == Veredicto.APTO
    assert d.creditos_totales == 16
    assert len(d.resultados) == 10


def test_cruce_de_horario(servicio, cat):
    d = validar(servicio.expediente(ANA), ["IS601-G1", "IS602-G1", "IS603-G1"], cat)
    assert d.veredicto == Veredicto.NO_APTO
    assert fallidas(d) == {"R06"}
    r06 = next(r for r in d.resultados if r.regla == "R06")
    assert set(r06.cursos) == {"IS601-G1", "IS602-G1"}


def test_prerrequisito_y_riesgo(servicio, cat):
    d = validar(servicio.expediente(BRUNO), ["IS401-G1", "IS403-G1", "IS404-G1"], cat)
    assert {"R04", "R10"} <= fallidas(d)


def test_creditos_acumulados(servicio, cat):
    d = validar(servicio.expediente(CARLA), ["IS903-G1"], cat)
    assert "R05" in fallidas(d)


def test_seccion_llena(servicio, cat):
    d = validar(servicio.expediente(ANA), ["IS703-G1", "IS601-G2", "IS705-G1"], cat)
    assert "R07" in fallidas(d)


def test_curso_aprobado_y_duplicado(servicio, cat):
    d = validar(servicio.expediente(ANA), ["IS501-G1", "IS601-G1", "IS601-G2"], cat)
    assert {"R02", "R03"} <= fallidas(d)


def test_seccion_inexistente(servicio, cat):
    d = validar(servicio.expediente(ANA), ["IS999-G9"], cat)
    assert "R01" in fallidas(d)


def test_limite_y_excepcion(servicio, cat):
    exp = servicio.expediente(DIEGO)
    propuesta = ["IS301-G1", "IS302-G1", "IS303-G2", "IS304-G1", "IS305-G1", "IS405-G1"]
    sin = validar(exp, propuesta, cat)
    assert sin.creditos_totales == 21 and "R08" in fallidas(sin)
    con = validar(exp, propuesta, cat, Excepcion(justificacion="trabajo"))
    assert con.veredicto == Veredicto.APTO_CON_OBSERVACIONES
    r08 = next(r for r in con.resultados if r.regla == "R08")
    assert r08.estado == EstadoRegla.EXCEPCION


def test_minimo_reducido_por_egreso(servicio, cat):
    d = validar(servicio.expediente(ELENA), ["IS1001-G1", "IS1003-G1"], cat)
    assert d.veredicto == Veredicto.APTO
