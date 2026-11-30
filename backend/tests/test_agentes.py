import dataclasses

import pytest

from matria import evals
from matria.agentes import herramientas as H
from matria.agentes.herramientas import consentimiento_explicito
from matria.config import cargar


def test_ninguna_herramienta_de_agente_puede_aprobar():
    nombres = set(H.ORQUESTADOR) | set(H.ESPECIALISTA)
    assert not {n for n in nombres if "aprob" in n or "decid" in n or "confirm" in n}
    fuente = " ".join(
        h.funcion.__code__.co_names.__repr__()
        for h in [*H.ORQUESTADOR.values(), *H.ESPECIALISTA.values()]
    )
    assert "decidir" not in fuente


def test_herramientas_tienen_esquema_estricto():
    for h in [*H.ORQUESTADOR.values(), *H.ESPECIALISTA.values()]:
        d = h.definicion()
        assert d["strict"] is True
        assert d["input_schema"]["additionalProperties"] is False
        assert set(d["input_schema"]["required"]) == set(d["input_schema"]["properties"])


@pytest.mark.parametrize(
    "msg,esperado",
    [
        ("sí, envíala", True),
        ("confirmo", True),
        ("dale, mándala", True),
        ("no la envíes todavía", False),
        ("¿qué pasa si la envío después?", False),
        ("quiero ver otras opciones", False),
    ],
)
def test_consentimiento(msg, esperado):
    assert consentimiento_explicito(msg) is esperado


async def _suite():
    cfg = dataclasses.replace(cargar(), credenciales=False)
    from matria.dominio.catalogo import cargar_catalogo

    return await evals.ejecutar(cfg, cargar_catalogo(), "simulado")


def test_suite_de_escenarios_simulada():
    import asyncio

    res = asyncio.run(_suite())
    fallos = [
        (r["id"], [c for c in r["checks"] if not c["ok"]], r["error"])
        for r in res["resultados"]
        if not r["ok"]
    ]
    assert not fallos, fallos
