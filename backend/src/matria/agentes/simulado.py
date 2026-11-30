"""Runtime simulado: los mismos dos agentes, sin LLM.

Reproduce el flujo Orquestador → Especialista → herramientas con reglas
deterministas (clasificación por patrones y planificación fija). Usa exactamente
las mismas herramientas y emite la misma traza que el runtime con Claude, por lo
que permite probar el sistema completo sin credenciales y sirve como línea base
para las evaluaciones.
"""

from __future__ import annotations

import asyncio
import os
import re

from ..dominio.catalogo import normalizar
from ..dominio.modelos import Condicion, EstadoSolicitud
from . import herramientas as H
from .herramientas import Contexto, consentimiento_explicito

RE_SECCION = re.compile(r"\bIS\d{3,4}-G\d\b", re.I)
RE_ESTADO = re.compile(
    r"\b(estado|mi solicitud|aprobad[oa]|observad[oa]|rechazad[oa]|constancia|"
    r"ya estoy matriculad|qu[eé] pas[oó]|respondi[oó] coordinaci[oó]n)",
    re.I,
)
RE_ENVIO = re.compile(
    r"\b(env[ií]a|enviar|env[ií]ala|env[ií]alo|m[aá]ndala|confirmo|"
    r"s[ií],? (env|confirm|proced|dale|por favor)|s[ií]$|dale|procede)",
    re.I,
)
RE_RECOMENDAR = re.compile(
    r"(qu[eé] (cursos|puedo|me toca|llevo)|recomi|arm[aá]|sugi|propon|"
    r"horario|matric|habilitad|qu[eé] llevo|ayuda.*cursos)",
    re.I,
)
RE_NORMA = re.compile(
    r"(\?|reglamento|cu[aá]nt[oa]s|qu[eé] pasa|se puede|requisito|l[ií]mite|"
    r"m[ií]nimo|m[aá]ximo|riesgo|excepci[oó]n|art[ií]culo|norma)",
    re.I,
)
RE_AGREGAR = re.compile(
    r"\b(agrega|agregar|añade|añadir|incluye|incluir|suma|sumar|tambi[eé]n)\b", re.I
)
RE_QUITAR = re.compile(r"\b(quita|quitar|retira|retirar|elimina|eliminar|saca|sacar|sin)\b", re.I)
RE_EXCEPCION = re.compile(r"excepci[oó]n", re.I)
RE_PREGUNTA = re.compile(r"^\s*¿?\s*(qu[eé]|c[oó]mo|cu[aá]ndo|cu[aá]nt|puedo pedir|se puede)", re.I)
RE_JUSTIF = re.compile(r"(porque|ya que|debido a|pues|justific\w*:?)\s+(.+)", re.I)


def _turno(msg: str) -> str:
    m = normalizar(msg)
    if "noche" in m:
        return "noche"
    if "tarde" in m:
        return "tarde"
    if "manana" in m or "temprano" in m:
        return "manana"
    return "indiferente"


class RuntimeSimulado:
    def __init__(self) -> None:
        self.pausa = float(os.getenv("MATRIA_SIM_PAUSA", "0.25"))
        # Memoria de corto plazo por sesión (equivalente al historial del LLM).
        self.memoria: dict[str, dict] = {}

    async def _p(self, factor: float = 1.0) -> None:
        if self.pausa:
            await asyncio.sleep(self.pausa * factor)

    def olvidar(self, sesion: str) -> None:
        self.memoria.pop(sesion, None)

    # ===================================================================== ORQUESTADOR
    async def turno(self, ctx: Contexto, sesion: str, repo) -> str:
        t = ctx.traza
        msg = ctx.mensaje_usuario
        borrador = ctx.servicio.estado_estudiante(ctx.estudiante)["borrador"]
        cursos = [c.codigo for c in ctx.cat.detectar_cursos(msg)]
        secciones = [s.upper() for s in RE_SECCION.findall(msg)]
        # "Base de Datos II G1" / "SO sección 2": grupo asociado al curso del fragmento.
        for frag in re.split(r",|;|\by\b|\be\b", msg):
            g = re.search(r"\b(?:G|grupo\s*|secci[oó]n\s*)(\d)\b", frag, re.I)
            encontrados = ctx.cat.detectar_cursos(frag)
            if g and len(encontrados) == 1:
                sid = f"{encontrados[0].codigo}-G{g.group(1)}"
                if ctx.cat.seccion(sid) and sid not in secciones:
                    secciones.append(sid)
        cursos += [s.split("-")[0] for s in secciones if s.split("-")[0] not in cursos]
        intencion, explicacion = self._clasificar(msg, cursos, borrador)
        await self._p()
        t.emitir(
            "orquestador",
            "intencion",
            f"Intención: {intencion}",
            explicacion,
            datos={
                "intencion": intencion,
                "cursos": cursos,
                "secciones": secciones,
                "turno": _turno(msg),
            },
        )

        if intencion == "enviar":
            return await self._enviar(ctx, borrador)
        if intencion == "estado":
            return await self._estado(ctx)
        if intencion == "reglamento":
            return await self._reglamento(ctx, msg)
        if intencion == "conversacion":
            return self._ayuda(ctx)

        # Intenciones que requieren al especialista
        if cursos:
            res, _ = H.ejecutar(
                ctx, H.ORQUESTADOR, "resolver_cursos", {"textos": cursos}, "orquestador"
            )
            await self._p(0.5)
        base = borrador.secciones if borrador else []
        base_cursos = [s.split("-")[0] for s in base]
        excepcion = ""
        if intencion == "modificar" and borrador:
            if RE_QUITAR.search(msg) and not RE_AGREGAR.search(msg):
                cursos_final = [c for c in base_cursos if c not in cursos]
                fijas = [s for s in base if s.split("-")[0] in cursos_final]
                encargo = f"Retirar {', '.join(cursos)} de la propuesta {borrador.id} y revalidar."
            else:
                cursos_final = list(dict.fromkeys(base_cursos + cursos))
                fijas = [s for s in base] + secciones
                encargo = f"Agregar {', '.join(cursos)} a la propuesta {borrador.id} y revalidar."
        elif intencion == "excepcion":
            previos = self.memoria.get(sesion, {}).get("cursos") or base_cursos
            cursos_final = list(dict.fromkeys((previos if not cursos else []) + cursos))
            fijas = secciones
            m = RE_JUSTIF.search(msg)
            excepcion = (m.group(2) if m else msg).strip().rstrip(".")
            encargo = (
                "Validar la propuesta con solicitud de excepción al límite de créditos. "
                f"Justificación del estudiante: {excepcion}"
            )
        elif intencion == "validar":
            cursos_final, fijas = cursos, secciones
            encargo = (
                "Validar la matrícula en "
                + ", ".join(cursos)
                + (f" con las secciones {', '.join(secciones)}" if secciones else "")
                + ". Si hay cruces o falta de vacantes, proponer la mejor alternativa."
            )
        else:  # recomendar
            cursos_final, fijas = [], []
            encargo = (
                "Recomendar y armar la mejor matrícula posible para el estudiante según "
                "su avance, prioridades y límite de créditos."
            )
        turno = _turno(msg)
        if cursos_final:
            self.memoria.setdefault(sesion, {})["cursos"] = cursos_final
        t.emitir(
            "orquestador",
            "razonamiento",
            "Plan del orquestador",
            "No me corresponde validar requisitos: delego en el Especialista Académico "
            "con un encargo autocontenido y luego traduzco su dictamen para el estudiante.",
        )
        informe = await self._delegar(
            ctx,
            {
                "encargo": encargo,
                "cursos": cursos_final,
                "secciones_preferidas": fijas,
                "turno": turno,
                "excepcion_justificacion": excepcion,
            },
        )
        await self._p()
        return self._redactar(ctx, informe)

    def _clasificar(self, msg: str, cursos: list[str], borrador) -> tuple[str, str]:
        if borrador and not cursos and RE_ENVIO.search(msg) and consentimiento_explicito(msg):
            return "enviar", (
                f"El estudiante confirma explícitamente el envío del borrador {borrador.id}."
            )
        if RE_ESTADO.search(msg) and not cursos:
            return "estado", "Pregunta por el estado de su solicitud de matrícula."
        es_pregunta = "?" in msg or RE_PREGUNTA.match(msg)
        if RE_EXCEPCION.search(msg) and (cursos or borrador) and not es_pregunta:
            return "excepcion", "Solicita una excepción al límite de créditos."
        if cursos and borrador and (RE_AGREGAR.search(msg) or RE_QUITAR.search(msg)):
            return "modificar", f"Quiere modificar su borrador {borrador.id}."
        if cursos:
            return "validar", f"Menciona {len(cursos)} curso(s): {', '.join(cursos)}."
        if RE_RECOMENDAR.search(msg):
            return "recomendar", "Pide una recomendación de cursos u horario."
        if RE_NORMA.search(msg):
            return "reglamento", "Consulta normativa sobre el reglamento de matrícula."
        return "conversacion", "Saludo o consulta general."

    async def _delegar(self, ctx: Contexto, args: dict) -> dict:
        t = ctx.traza
        ev = t.emitir(
            "orquestador", "delegacion", "Orquestador → Especialista", args["encargo"], datos=args
        )
        ctx.propuesta_id = None
        await self._p()
        with t.tramo(ev):
            informe = await self._especialista(ctx, args)
        t.emitir(
            "especialista",
            "retorno",
            "Especialista → Orquestador",
            informe["texto"],
            datos={k: v for k, v in informe.items() if k != "texto"},
        )
        return informe

    async def _enviar(self, ctx: Contexto, borrador) -> str:
        res, err = H.ejecutar(
            ctx,
            H.ORQUESTADOR,
            "enviar_a_coordinacion",
            {"propuesta_id": borrador.id, "mensaje_para_coordinacion": ""},
            "orquestador",
        )
        await self._p()
        if err:
            return f"No pude enviar tu solicitud: {res['error']}"
        if not res.get("enviado"):
            return "Antes de enviarla necesito tu confirmación explícita. ¿Deseas enviarla a Coordinación?"
        return (
            f"Listo, envié tu solicitud **{res['solicitud']}** a la Coordinación Académica. "
            "Queda **pendiente de aprobación**: tu matrícula no está confirmada hasta que "
            "Coordinación la apruebe. Te avisaré aquí cuando haya una decisión."
        )

    async def _estado(self, ctx: Contexto) -> str:
        res, _ = H.ejecutar(ctx, H.ORQUESTADOR, "estado_matricula", {}, "orquestador")
        await self._p()
        if c := res["confirmada"]:
            return (
                f"Tu matrícula está **confirmada** ✅ (constancia {c['constancia']}): "
                f"{c['creditos']} créditos en {len(c['secciones'])} secciones."
            )
        if p := res["pendiente"]:
            return (
                f"Tu solicitud **{p['id']}** está **pendiente** de aprobación de "
                "Coordinación Académica. Te avisaré cuando la revisen."
            )
        ult = next((s for s in res["ultimas"] if s["estado"] in ("OBSERVADA", "RECHAZADA")), None)
        if ult:
            com = (ult.get("decision") or {}).get("comentario", "")
            return (
                f"Coordinación **{ult['estado'].lower()}** tu solicitud {ult['id']}"
                + (f": «{com}»" if com else "")
                + ". Puedo ayudarte a ajustar la propuesta."
            )
        if b := res["borrador"]:
            return (
                f"Tienes un borrador validado ({b['id']}, {b['creditos']} créditos, "
                f"{b['veredicto']}). Aún no lo envías a Coordinación. ¿Deseas enviarlo?"
            )
        return "Aún no tienes solicitudes. ¿Te ayudo a armar tu matrícula?"

    async def _reglamento(self, ctx: Contexto, msg: str) -> str:
        res, _ = H.ejecutar(
            ctx, H.ORQUESTADOR, "consultar_reglamento", {"tema": msg}, "orquestador"
        )
        await self._p()
        arts = res["articulos"]
        if not arts:
            return (
                "No encontré un artículo del reglamento sobre eso. Puedo ayudarte con "
                "créditos, prerrequisitos, cruces, vacantes, riesgo académico o excepciones."
            )
        a = arts[0]
        extra = (
            f" Ver también {', '.join(x['articulo'] for x in arts[1:])}." if len(arts) > 1 else ""
        )
        return f"Según el **{a['articulo']} — {a['titulo']}**: {a['texto']}{extra}"

    def _ayuda(self, ctx: Contexto) -> str:
        exp = ctx.servicio.expediente(ctx.estudiante)
        return (
            f"Hola, {exp.nombre.split()[0]} 👋 Soy MatrIA, tu asistente de matrícula "
            f"{ctx.cat.periodo}. Puedo recomendarte cursos, armar un horario sin cruces, "
            "validar requisitos y créditos, y enviar tu solicitud a Coordinación. Prueba: "
            "*«¿Qué cursos me recomiendas?»* o *«Quiero llevar Base de Datos II y Sistemas "
            "Operativos en la tarde»*."
        )

    def _redactar(self, ctx: Contexto, inf: dict) -> str:
        v = inf["veredicto"]
        partes = []
        if inf["excluidos"]:
            partes.append(
                "No pude incluir "
                + "; ".join(f"**{e['curso']}** ({e['motivo']})" for e in inf["excluidos"])
                + "."
            )
        if inf["cambios"]:
            partes.append(" ".join(inf["cambios"]))
        if v == "APTO":
            partes.insert(
                0,
                f"✅ Tu propuesta **{inf['propuesta_id']}** es válida: "
                f"{inf['creditos']} créditos en {len(inf['secciones'])} secciones, "
                "sin cruces ni requisitos pendientes.",
            )
        elif v == "APTO_CON_OBSERVACIONES":
            partes.insert(
                0,
                f"🟡 Tu propuesta **{inf['propuesta_id']}** es válida con "
                f"observaciones ({inf['creditos']} créditos).",
            )
            partes.append(
                "Observaciones para Coordinación: " + "; ".join(inf["observaciones"]) + "."
            )
        else:
            partes.insert(0, "⛔ Tal como está, la propuesta **no es válida**.")
            partes.append("Motivo: " + "; ".join(inf["bloqueantes"]) + ".")
            if inf["sugerencias"]:
                partes.append("Cursos que sí puedes llevar: " + ", ".join(inf["sugerencias"]) + ".")
            return " ".join(partes)
        if inf["sugerencias"] and inf["creditos"] < inf["limite"] - 2:
            partes.append(
                "Aún tienes margen de créditos; podrías sumar: "
                + ", ".join(inf["sugerencias"][:3])
                + "."
            )
        partes.append(
            "¿Deseas que la **envíe a Coordinación Académica**? Recuerda que la "
            "matrícula solo se confirma cuando Coordinación la aprueba."
        )
        return " ".join(partes)

    # ===================================================================== ESPECIALISTA
    async def _especialista(self, ctx: Contexto, enc: dict) -> dict:
        t = ctx.traza

        def ej(nombre: str, args: dict) -> dict:
            return H.ejecutar(ctx, H.ESPECIALISTA, nombre, args, "especialista")[0]

        exp = ej("consultar_expediente", {})
        await self._p()
        cond = exp["condicion"]
        limite = exp["limite_creditos"]
        t.emitir(
            "especialista",
            "razonamiento",
            "Lectura del expediente",
            f"Condición {cond.replace('_', ' ')}, {exp['creditos_aprobados']} créditos "
            f"aprobados, promedio {exp['promedio_ponderado']}. Límite: {limite} créditos.",
        )
        desaprobados = [d["curso"] for d in exp["desaprobados_pendientes"] if d["ofertado"]]
        cambios: list[str] = []
        excluidos: list[dict] = []
        cursos = [c.upper() for c in enc["cursos"]]
        fijas = [s.upper() for s in enc["secciones_preferidas"]]

        hab = ej("listar_cursos_habilitados", {})
        await self._p()

        if not cursos:
            total = 0
            for c in hab["cursos"]:
                if (
                    c["habilitado"]
                    and c["prioridad"] in ("obligatoria", "plan")
                    and total + c["creditos"] <= limite
                ):
                    cursos.append(c["codigo"])
                    total += c["creditos"]
            if total < exp["minimo_creditos"]:
                for c in hab["cursos"]:
                    if (
                        c["habilitado"]
                        and c["codigo"] not in cursos
                        and total + c["creditos"] <= limite
                    ):
                        cursos.append(c["codigo"])
                        total += c["creditos"]
            t.emitir(
                "especialista",
                "razonamiento",
                "Selección por prioridad",
                "Priorizo desaprobados, luego cursos de su ciclo y adelantos sin exceder "
                f"el límite: {', '.join(cursos)} ({total} créditos).",
            )
        else:
            pre = ej("verificar_prerrequisitos", {"cursos": cursos})
            await self._p()
            for r in pre["resultados"]:
                if r.get("error"):
                    excluidos.append({"curso": r["curso"], "motivo": "no existe en el plan"})
                elif r["ya_aprobado"]:
                    excluidos.append({"curso": r["curso"], "motivo": "ya lo aprobaste"})
                elif not r["habilitado"]:
                    faltan = [p["curso"] for p in r["prerrequisitos"] if not p["aprobado"]]
                    motivo = (
                        f"requiere aprobar {', '.join(faltan)}"
                        if faltan
                        else f"requiere {r['creditos_requeridos']} créditos aprobados"
                    )
                    excluidos.append({"curso": r["curso"], "motivo": motivo})
            if excluidos:
                t.emitir(
                    "especialista",
                    "razonamiento",
                    "Cursos no habilitados",
                    "Excluyo de la propuesta: "
                    + "; ".join(f"{e['curso']} ({e['motivo']})" for e in excluidos),
                )
            solicitados = cursos
            cursos = [c for c in cursos if c not in {e["curso"] for e in excluidos}]
            fijas = [f for f in fijas if f.split("-")[0] in cursos]
            if not cursos:
                # Nada habilitado: se valida lo pedido para dejar evidencia del motivo.
                ids = [f"{c}-G1" for c in solicitados if ctx.cat.seccion(f"{c}-G1")]
                val = ej("validar_propuesta", {"secciones": ids, "excepcion_justificacion": ""})
                return self._informe(ctx, val, hab, [], excluidos, cambios, limite)

        if cond == Condicion.RIESGO.value:
            faltan = [d for d in desaprobados if d not in cursos]
            if faltan:
                cursos = faltan + cursos
                cambios.append(
                    f"Agregué {', '.join(faltan)} porque en riesgo académico es "
                    "obligatorio matricularse en los cursos desaprobados (Art. 9)."
                )
                t.emitir(
                    "especialista",
                    "razonamiento",
                    "Autocorrección (Art. 9)",
                    f"Riesgo académico: incorporo {', '.join(faltan)}.",
                )

        if not enc.get("excepcion_justificacion"):
            cursos = self._ajustar_creditos(ctx, cursos, limite, desaprobados, cambios)

        if len(fijas) >= 2:
            cr = ej("verificar_cruces", {"secciones": fijas})
            await self._p()
            if cr["hay_cruces"]:
                desc = cr["cruces"][0]["descripcion"]
                t.emitir(
                    "especialista",
                    "razonamiento",
                    "Cruce entre secciones elegidas",
                    f"{desc}. Libero la elección de secciones y busco una combinación válida.",
                )
                cambios.append(
                    f"Las secciones que elegiste se cruzan ({desc}); te propongo otra combinación."
                )
                fijas = []

        val = None
        considerados = list(cursos)
        for intento in range(1, 4):
            if fijas and all(any(f.startswith(c + "-") for f in fijas) for c in cursos):
                seleccion = fijas
                cr = ej("verificar_cruces", {"secciones": seleccion})
                await self._p()
                if cr["hay_cruces"]:
                    t.emitir(
                        "especialista",
                        "razonamiento",
                        "Cruce detectado",
                        cr["cruces"][0]["descripcion"] + ". Busco otra combinación.",
                    )
                    cambios.append(
                        "Las secciones que elegiste se cruzan ("
                        + cr["cruces"][0]["descripcion"]
                        + "); te propongo otras."
                    )
                    fijas = []
                    continue
            else:
                comb = ej(
                    "buscar_combinaciones",
                    {"cursos": cursos, "turno": enc["turno"], "secciones_fijas": fijas},
                )
                await self._p()
                if not comb["combinaciones"]:
                    break
                for lib in comb["diagnostico"]["fijas_liberadas"]:
                    cambios.append(
                        f"La sección {lib} no tiene vacantes; elegí otra del mismo curso."
                    )
                    t.emitir(
                        "especialista",
                        "razonamiento",
                        "Sección sin vacantes",
                        f"{lib} está llena: considero las demás secciones del curso.",
                    )
                mejor = comb["combinaciones"][0]
                seleccion = mejor["secciones"]
                elegidos = {s.split("-")[0] for s in seleccion}
                descartados = [c for c in cursos if c not in elegidos]
                if descartados:
                    cambios.append(
                        f"No existe horario sin cruces o con vacantes que incluya "
                        f"{', '.join(descartados)}; lo dejé fuera."
                    )
                    cursos = [c for c in cursos if c in elegidos]
                t.emitir(
                    "especialista",
                    "razonamiento",
                    f"Mejor combinación (intento {intento})",
                    f"{', '.join(seleccion)} · {mejor['horas_muertas']} h muertas · "
                    f"{len(mejor['dias_con_clase'])} días · puntaje {mejor['puntaje']}.",
                )
            val = ej(
                "validar_propuesta",
                {
                    "secciones": seleccion,
                    "excepcion_justificacion": enc.get("excepcion_justificacion", ""),
                },
            )
            await self._p()
            fallidas = {r["regla"] for r in val["incumplimientos"] if r["estado"] == "no_cumple"}
            if val["veredicto"] != "NO_APTO" or not fallidas & {"R06", "R07"}:
                break
            fijas = []
            t.emitir(
                "especialista",
                "razonamiento",
                "Reintento",
                f"El dictamen falla en {', '.join(sorted(fallidas))}; recalculo secciones.",
            )
        if val is None:
            val = ej("validar_propuesta", {"secciones": [], "excepcion_justificacion": ""})
        return self._informe(ctx, val, hab, considerados, excluidos, cambios, limite)

    def _ajustar_creditos(
        self,
        ctx: Contexto,
        cursos: list[str],
        limite: int,
        desaprobados: list[str],
        cambios: list[str],
    ) -> list[str]:
        total = sum(ctx.cat.cursos[c].creditos for c in cursos)
        if total <= limite:
            return cursos
        quitados = []
        orden = sorted(
            [c for c in cursos if c not in desaprobados], key=lambda c: -ctx.cat.cursos[c].ciclo
        )
        for c in orden:
            if total <= limite:
                break
            cursos = [x for x in cursos if x != c]
            total -= ctx.cat.cursos[c].creditos
            quitados.append(c)
        if quitados:
            cambios.append(
                f"Para no superar tu límite de {limite} créditos retiré "
                f"{', '.join(quitados)} (puedes pedir una excepción justificada, Art. 11)."
            )
            ctx.traza.emitir(
                "especialista",
                "razonamiento",
                "Ajuste por límite de créditos",
                f"Retiro {', '.join(quitados)} para quedar en {total} créditos.",
            )
        return cursos

    def _informe(
        self,
        ctx: Contexto,
        val: dict,
        hab: dict,
        cursos: list[str],
        excluidos: list[dict],
        cambios: list[str],
        limite: int,
    ) -> dict:
        inc = val["incumplimientos"]
        bloq = [
            f"{r['regla']}: {r['detalle'].rstrip('.')}"
            for r in inc
            if r["estado"] == "no_cumple" and r["severidad"] == "bloqueante"
        ]
        obs = [
            f"{r['regla']}: {r['detalle'].rstrip('.')}"
            for r in inc
            if r["estado"] != "no_cumple" or r["severidad"] != "bloqueante"
        ]
        en_propuesta = (
            {s.split("-")[0] for s in ctx.servicio.repo.solicitud(val["propuesta_id"]).secciones}
            if val.get("propuesta_id")
            else set()
        )
        descartados = set(cursos) - en_propuesta
        sugerencias = [
            f"{c['codigo']} {c['nombre']}"
            for c in hab["cursos"]
            if c["habilitado"]
            and c["codigo"] not in en_propuesta
            and c["codigo"] not in descartados
        ][:4]
        sol = ctx.servicio.repo.solicitud(val["propuesta_id"])
        texto = (
            f"Veredicto {val['veredicto']} · {val['propuesta_id']} · "
            f"{', '.join(sol.secciones) or 'sin secciones'} · {val['creditos_totales']} créditos."
            + (f" Bloqueos: {'; '.join(bloq)}." if bloq else "")
            + (f" Observaciones: {'; '.join(obs)}." if obs else "")
            + (f" Cambios: {' '.join(cambios)}" if cambios else "")
        )
        return {
            "texto": texto,
            "veredicto": val["veredicto"],
            "propuesta_id": val["propuesta_id"],
            "secciones": sol.secciones,
            "creditos": val["creditos_totales"],
            "limite": limite,
            "bloqueantes": bloq,
            "observaciones": obs,
            "excluidos": excluidos,
            "cambios": cambios,
            "sugerencias": sugerencias,
            "estado_propuesta": EstadoSolicitud.BORRADOR.value,
        }
