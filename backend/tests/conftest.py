import dataclasses
import os

import pytest

os.environ.setdefault("MATRIA_DB", ":memory:")
os.environ.setdefault("MATRIA_MODO", "simulado")
os.environ.setdefault("MATRIA_SIM_PAUSA", "0")

from matria.dominio.catalogo import cargar_catalogo  # noqa: E402
from matria.persistencia import Repositorio  # noqa: E402
from matria.servicios import ServicioMatricula  # noqa: E402

ANA, BRUNO, CARLA, DIEGO, ELENA = "20200101", "20210202", "20190303", "20250404", "20180505"


@pytest.fixture
def cat():
    return dataclasses.replace(cargar_catalogo(), reservas={})


@pytest.fixture
def servicio(cat):
    return ServicioMatricula(cat, Repositorio(":memory:"))
