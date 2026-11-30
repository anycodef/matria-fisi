from matria.dominio.optimizador import buscar_combinaciones
from matria.dominio.reglas import cruces


def test_encuentra_combinacion_sin_cruces(cat):
    res = buscar_combinaciones(["IS601", "IS602", "IS603", "IS604", "IS605"], cat)
    assert res["completa"]
    for combo in res["combinaciones"]:
        assert not cruces([cat.seccion(s) for s in combo["secciones"]])


def test_respeta_secciones_fijas(cat):
    res = buscar_combinaciones(["IS601", "IS602"], cat, fijas=["IS601-G1"])
    assert all("IS601-G1" in c["secciones"] for c in res["combinaciones"])


def test_libera_seccion_fija_sin_vacantes(cat):
    res = buscar_combinaciones(["IS703"], cat, fijas=["IS703-G1"])
    assert res["diagnostico"]["fijas_liberadas"] == ["IS703-G1"]
    assert res["combinaciones"][0]["secciones"] == ["IS703-G2"]


def test_preferencia_de_turno(cat):
    noche = buscar_combinaciones(["IS703"], cat, turno="noche")["combinaciones"][0]
    assert noche["bloques_fuera_de_turno"] == 0
