"""Modelos del dominio académico (plan, oferta, expediente, dictamen, solicitud)."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field

Dia = Literal["LU", "MA", "MI", "JU", "VI", "SA"]
DIAS_ORDEN: list[str] = ["LU", "MA", "MI", "JU", "VI", "SA"]
NOMBRE_DIA = {
    "LU": "lunes",
    "MA": "martes",
    "MI": "miércoles",
    "JU": "jueves",
    "VI": "viernes",
    "SA": "sábado",
}


class Curso(BaseModel):
    codigo: str
    nombre: str
    ciclo: int
    creditos: int
    prerrequisitos: list[str] = Field(default_factory=list)
    creditos_requeridos: int = 0
    tipo: Literal["obligatorio", "electivo"] = "obligatorio"


class Bloque(BaseModel):
    dia: Dia
    inicio: str  # HH:MM
    fin: str  # HH:MM
    tipo: Literal["teoria", "practica", "laboratorio"]
    aula: str

    @property
    def minutos(self) -> tuple[int, int]:
        def a_min(t: str) -> int:
            h, m = t.split(":")
            return int(h) * 60 + int(m)

        return a_min(self.inicio), a_min(self.fin)

    def etiqueta(self) -> str:
        return f"{NOMBRE_DIA[self.dia]} {self.inicio}-{self.fin}"


class Seccion(BaseModel):
    id: str
    curso: str
    grupo: str
    docente: str
    capacidad: int
    matriculados: int
    bloques: list[Bloque]

    @property
    def vacantes(self) -> int:
        return max(0, self.capacidad - self.matriculados)


class RegistroNota(BaseModel):
    curso: str
    periodo: str
    nota: int


class Estudiante(BaseModel):
    codigo: str
    nombres: str
    apellidos: str
    escuela: str
    ingreso: str
    perfil: str
    historial: list[RegistroNota]

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}"


class Condicion(StrEnum):
    REGULAR = "regular"
    DESTACADO = "destacado"
    RIESGO = "riesgo_academico"


class Expediente(BaseModel):
    """Situación académica derivada del historial (calculada, nunca inventada)."""

    codigo: str
    nombre: str
    escuela: str
    perfil: str
    ciclo_relativo: int
    creditos_aprobados: int
    creditos_plan: int
    creditos_faltantes: int
    promedio_ponderado: float
    condicion: Condicion
    limite_creditos: int
    minimo_creditos: int
    aprobados: list[str]
    desaprobados_pendientes: dict[str, int]  # curso -> nº de desaprobaciones
    historial: list[RegistroNota]


class Severidad(StrEnum):
    BLOQUEANTE = "bloqueante"
    OBSERVACION = "observacion"
    INFO = "info"


class EstadoRegla(StrEnum):
    CUMPLE = "cumple"
    NO_CUMPLE = "no_cumple"
    ADVERTENCIA = "advertencia"
    EXCEPCION = "requiere_excepcion"


class ResultadoRegla(BaseModel):
    regla: str  # R01..R10
    nombre: str
    articulo: str  # referencia al reglamento
    estado: EstadoRegla
    severidad: Severidad
    detalle: str
    cursos: list[str] = Field(default_factory=list)


class Veredicto(StrEnum):
    APTO = "APTO"
    APTO_CON_OBSERVACIONES = "APTO_CON_OBSERVACIONES"
    NO_APTO = "NO_APTO"


class Excepcion(BaseModel):
    tipo: Literal["limite_creditos"] = "limite_creditos"
    justificacion: str


class Dictamen(BaseModel):
    """Resultado determinista de validar una propuesta de matrícula."""

    veredicto: Veredicto
    secciones: list[str]
    creditos_totales: int
    limite_creditos: int
    horas_semanales: float
    resultados: list[ResultadoRegla]
    excepcion: Excepcion | None = None
    resumen: str

    @property
    def bloqueantes(self) -> list[ResultadoRegla]:
        return [
            r
            for r in self.resultados
            if r.estado == EstadoRegla.NO_CUMPLE and r.severidad == Severidad.BLOQUEANTE
        ]


class EstadoSolicitud(StrEnum):
    BORRADOR = "BORRADOR"  # propuesta validada, sin enviar
    PENDIENTE_COORDINACION = "PENDIENTE_COORDINACION"
    APROBADA = "APROBADA"  # matrícula confirmada
    OBSERVADA = "OBSERVADA"
    RECHAZADA = "RECHAZADA"
    ANULADA = "ANULADA"  # reemplazada por otra propuesta


class Decision(BaseModel):
    decision: Literal["aprobar", "observar", "rechazar"]
    comentario: str = ""
    coordinador: str = "Coordinación Académica"
    aprobar_excepcion: bool = False


class Solicitud(BaseModel):
    id: str
    estudiante: str
    periodo: str
    secciones: list[str]
    dictamen: Dictamen
    estado: EstadoSolicitud
    mensaje_estudiante: str = ""
    decision: Decision | None = None
    revalidacion: Dictamen | None = None
    constancia: str | None = None
    run_id: str | None = None
    creada: str
    actualizada: str
