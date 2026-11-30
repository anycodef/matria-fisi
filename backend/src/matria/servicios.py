"""Casos de uso de matrícula y la puerta de aprobación de Coordinación.

Invariantes que este módulo garantiza en código (no en prompts):

1. Una solicitud solo nace de una validación determinista del motor de reglas.
2. Solo se envía a Coordinación una propuesta sin reglas bloqueantes y con el
   consentimiento explícito del estudiante.
3. Solo Coordinación puede confirmar (APROBADA) una matrícula; ningún agente
   tiene acceso a :meth:`ServicioMatricula.decidir`.
4. Al aprobar se revalida todo (vacantes, cruces, créditos) con datos actuales.
5. Cada transición queda registrada en la auditoría.
"""

from __future__ import annotations

from .dominio.catalogo import Catalogo
from .dominio.expediente import construir_expediente
from .dominio.modelos import (
    Decision,
    EstadoRegla,
    EstadoSolicitud,
    Excepcion,
    Expediente,
    Solicitud,
    Veredicto,
)
from .dominio.reglas import validar
from .persistencia import Repositorio, ahora


class ErrorMatricula(Exception):
    """Operación rechazada por una regla de negocio (se informa al usuario)."""

    def __init__(self, mensaje: str, codigo: str = "regla_negocio", datos: dict | None = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.codigo = codigo
        self.datos = datos or {}


class ServicioMatricula:
    def __init__(self, cat: Catalogo, repo: Repositorio) -> None:
        self.cat = cat
        self.repo = repo
        self._recalcular_reservas()

    # ---------------------------------------------------------------- lectura
    def expediente(self, codigo: str) -> Expediente:
        est = self.cat.estudiantes.get(codigo)
        if est is None:
            raise ErrorMatricula(f"No existe el estudiante {codigo}.", "no_encontrado")
        return construir_expediente(est, self.cat)

    def _recalcular_reservas(self) -> None:
        self.cat.reservas.clear()
        for sol in self.repo.solicitudes(estados=[EstadoSolicitud.APROBADA]):
            for sid in sol.secciones:
                self.cat.reservas[sid] = self.cat.reservas.get(sid, 0) + 1

    def matricula_confirmada(self, estudiante: str) -> Solicitud | None:
        aprobadas = self.repo.solicitudes(estudiante, [EstadoSolicitud.APROBADA])
        return aprobadas[0] if aprobadas else None

    # -------------------------------------------------------------- propuesta
    def registrar_propuesta(
        self,
        estudiante: str,
        secciones: list[str],
        excepcion: Excepcion | None = None,
        run_id: str | None = None,
        actor: str = "especialista",
    ) -> Solicitud:
        """Valida una propuesta y la guarda como BORRADOR (sin efecto académico)."""
        exp = self.expediente(estudiante)
        dictamen = validar(exp, secciones, self.cat, excepcion)
        for previa in self.repo.solicitudes(estudiante, [EstadoSolicitud.BORRADOR]):
            previa.estado = EstadoSolicitud.ANULADA
            previa.actualizada = ahora()
            self.repo.guardar_solicitud(previa)
        n = self.repo.siguiente("solicitud")
        marca = ahora()
        sol = Solicitud(
            id=f"SOL-{self.cat.periodo.replace('-', '')}-{n:04d}",
            estudiante=estudiante,
            periodo=self.cat.periodo,
            secciones=dictamen.secciones,
            dictamen=dictamen,
            estado=EstadoSolicitud.BORRADOR,
            run_id=run_id,
            creada=marca,
            actualizada=marca,
        )
        self.repo.guardar_solicitud(sol)
        self.repo.auditar(
            actor,
            "propuesta_validada",
            {
                "veredicto": dictamen.veredicto.value,
                "secciones": dictamen.secciones,
                "creditos": dictamen.creditos_totales,
                "run_id": run_id,
            },
            estudiante,
            sol.id,
        )
        return sol

    def enviar_a_coordinacion(
        self, sid: str, estudiante: str, mensaje: str = "", actor: str = "estudiante"
    ) -> Solicitud:
        """Consentimiento del estudiante: la propuesta pasa a la cola de Coordinación."""
        sol = self._propia(sid, estudiante)
        if sol.estado != EstadoSolicitud.BORRADOR:
            raise ErrorMatricula(
                f"La solicitud {sid} está en estado {sol.estado.value} y no puede enviarse.",
                "estado_invalido",
            )
        if self.matricula_confirmada(estudiante):
            raise ErrorMatricula(
                "Ya tiene una matrícula confirmada en este periodo.", "ya_matriculado"
            )
        # Revalidación determinista: la oferta pudo cambiar desde la propuesta.
        exp = self.expediente(estudiante)
        actual = validar(exp, sol.secciones, self.cat, sol.dictamen.excepcion)
        if actual.veredicto == Veredicto.NO_APTO:
            sol.dictamen = actual
            sol.actualizada = ahora()
            self.repo.guardar_solicitud(sol)
            raise ErrorMatricula(
                "La propuesta ya no es válida y no puede enviarse a "
                "Coordinación: " + actual.resumen,
                "no_apto",
                {"dictamen": actual.model_dump(mode="json")},
            )
        for pendiente in self.repo.solicitudes(
            estudiante, [EstadoSolicitud.PENDIENTE_COORDINACION]
        ):
            pendiente.estado = EstadoSolicitud.ANULADA
            pendiente.actualizada = ahora()
            self.repo.guardar_solicitud(pendiente)
            self.repo.auditar(
                actor, "solicitud_reemplazada", {"por": sid}, estudiante, pendiente.id
            )
        sol.dictamen = actual
        sol.estado = EstadoSolicitud.PENDIENTE_COORDINACION
        sol.mensaje_estudiante = mensaje.strip()
        sol.actualizada = ahora()
        self.repo.guardar_solicitud(sol)
        self.repo.auditar(
            actor,
            "enviada_a_coordinacion",
            {
                "veredicto": actual.veredicto.value,
                "mensaje": sol.mensaje_estudiante,
            },
            estudiante,
            sid,
        )
        return sol

    # ----------------------------------------------------- puerta de coordinación
    def decidir(self, sid: str, decision: Decision) -> Solicitud:
        """Único punto del sistema que puede confirmar una matrícula."""
        sol = self.repo.solicitud(sid)
        if sol is None:
            raise ErrorMatricula(f"No existe la solicitud {sid}.", "no_encontrado")
        if sol.estado != EstadoSolicitud.PENDIENTE_COORDINACION:
            raise ErrorMatricula(
                f"La solicitud está en estado {sol.estado.value}; solo se "
                "deciden solicitudes pendientes.",
                "estado_invalido",
            )
        if decision.decision in ("observar", "rechazar") and not decision.comentario.strip():
            raise ErrorMatricula(
                "Debe indicar un comentario para observar o rechazar.", "comentario_requerido"
            )

        if decision.decision == "aprobar":
            exp = self.expediente(sol.estudiante)
            revalidacion = validar(exp, sol.secciones, self.cat, sol.dictamen.excepcion)
            sol.revalidacion = revalidacion
            if revalidacion.veredicto == Veredicto.NO_APTO:
                sol.actualizada = ahora()
                self.repo.guardar_solicitud(sol)
                self.repo.auditar(
                    decision.coordinador,
                    "aprobacion_bloqueada",
                    {"motivo": revalidacion.resumen},
                    sol.estudiante,
                    sid,
                )
                raise ErrorMatricula(
                    "La revalidación final falló: "
                    + revalidacion.resumen
                    + " Observe la solicitud para que el estudiante la corrija.",
                    "revalidacion_fallida",
                    {"dictamen": revalidacion.model_dump(mode="json")},
                )
            requiere_exc = any(r.estado == EstadoRegla.EXCEPCION for r in revalidacion.resultados)
            if requiere_exc and not decision.aprobar_excepcion:
                raise ErrorMatricula(
                    "La solicitud incluye una excepción de créditos: debe aprobarla expresamente.",
                    "excepcion_no_aprobada",
                )
            for s in sol.secciones:
                self.cat.reservas[s] = self.cat.reservas.get(s, 0) + 1
            n = self.repo.siguiente("constancia")
            sol.constancia = f"MAT-{self.cat.periodo.replace('-', '')}-{n:05d}"
            sol.estado = EstadoSolicitud.APROBADA
        elif decision.decision == "observar":
            sol.estado = EstadoSolicitud.OBSERVADA
        else:
            sol.estado = EstadoSolicitud.RECHAZADA

        sol.decision = decision
        sol.actualizada = ahora()
        self.repo.guardar_solicitud(sol)
        self.repo.auditar(
            decision.coordinador,
            f"solicitud_{sol.estado.value.lower()}",
            {
                "comentario": decision.comentario,
                "constancia": sol.constancia,
                "excepcion_aprobada": decision.aprobar_excepcion,
            },
            sol.estudiante,
            sid,
        )
        return sol

    # -------------------------------------------------------------- auxiliares
    def _propia(self, sid: str, estudiante: str) -> Solicitud:
        sol = self.repo.solicitud(sid)
        if sol is None or sol.estudiante != estudiante:
            # No se revela si la solicitud existe para otro estudiante.
            raise ErrorMatricula(
                f"No existe la solicitud {sid} para este estudiante.", "no_encontrado"
            )
        return sol

    def estado_estudiante(self, estudiante: str) -> dict:
        sols = [s for s in self.repo.solicitudes(estudiante) if s.estado != EstadoSolicitud.ANULADA]
        return {
            "confirmada": next((s for s in sols if s.estado == EstadoSolicitud.APROBADA), None),
            "pendiente": next(
                (s for s in sols if s.estado == EstadoSolicitud.PENDIENTE_COORDINACION), None
            ),
            "borrador": next((s for s in sols if s.estado == EstadoSolicitud.BORRADOR), None),
            "historial": sols,
        }

    def reiniciar(self) -> None:
        self.repo.reiniciar()
        self._recalcular_reservas()
