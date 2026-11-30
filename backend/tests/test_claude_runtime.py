"""Prueba el bucle agéntico con Claude contra una API simulada (sin red ni credenciales)."""

import asyncio
import dataclasses
import json

import anthropic
import httpx2
from conftest import ANA

from matria.agentes.claude import RuntimeClaude
from matria.agentes.herramientas import Contexto
from matria.agentes.traza import Traza
from matria.config import cargar


def _msg(content, stop):
    return {
        "id": "msg_x",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": content,
        "stop_reason": stop,
        "stop_sequence": None,
        "usage": {
            "input_tokens": 1200,
            "output_tokens": 80,
            "cache_read_input_tokens": 0,
            "cache_creation_input_tokens": 0,
        },
    }


GUION = [
    _msg(
        [
            {"type": "thinking", "thinking": "Quiere validar cursos: delego.", "signature": "s"},
            {
                "type": "tool_use",
                "id": "tu_1",
                "name": "consultar_especialista",
                "input": {
                    "encargo": "Validar IS601 e IS603",
                    "cursos": ["IS601", "IS603"],
                    "secciones_preferidas": [],
                    "turno": "indiferente",
                    "excepcion_justificacion": "",
                },
            },
        ],
        "tool_use",
    ),
    _msg(
        [
            {
                "type": "tool_use",
                "id": "tu_2",
                "name": "validar_propuesta",
                "input": {"secciones": ["IS601-G1", "IS603-G1"], "excepcion_justificacion": ""},
            }
        ],
        "tool_use",
    ),
    _msg([{"type": "text", "text": "Veredicto APTO."}], "end_turn"),
    _msg(
        [{"type": "text", "text": "Tu propuesta es válida. ¿La envío a Coordinación?"}], "end_turn"
    ),
]


def test_bucle_con_delegacion_y_trazas(servicio):
    peticiones = []

    def handler(req: httpx2.Request) -> httpx2.Response:
        peticiones.append((req.headers, json.loads(req.content)))
        return httpx2.Response(200, json=GUION[len(peticiones) - 1])

    cliente = anthropic.AsyncAnthropic(
        api_key="test",
        max_retries=0,
        http_client=anthropic.DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handler)),
    )
    cfg = dataclasses.replace(cargar(), credenciales=True)
    rt = RuntimeClaude(cfg, cliente)
    traza = Traza("s", ANA, "claude")
    ctx = Contexto(ANA, servicio, traza, "Quiero IS601 e IS603")

    texto = asyncio.run(rt.turno(ctx, "s", servicio.repo))

    assert texto.startswith("Tu propuesta es válida")
    assert len(peticiones) == 4
    headers, cuerpo = peticiones[0]
    assert "server-side-fallback-2026-07-01" in headers["anthropic-beta"]
    assert cuerpo["fallbacks"] == "default"
    assert cuerpo["thinking"] == {"type": "adaptive", "display": "summarized"}
    assert cuerpo["output_config"]["effort"] == cfg.esfuerzo_orquestador
    assert all(t["strict"] for t in cuerpo["tools"])
    # El especialista corre en una conversación propia con sus herramientas.
    esp = peticiones[1][1]
    assert esp["output_config"]["effort"] == cfg.esfuerzo_especialista
    assert {t["name"] for t in esp["tools"]} >= {"validar_propuesta", "buscar_combinaciones"}
    assert "consultar_especialista" not in {t["name"] for t in esp["tools"]}
    # El resultado del sub-agente vuelve como tool_result al orquestador.
    ultimo = peticiones[3][1]["messages"][-1]["content"][0]
    assert ultimo["type"] == "tool_result" and "propuesta_id" in ultimo["content"]

    tipos = [e["tipo"] for e in traza.eventos]
    assert tipos.count("llamada_llm") == 4
    assert {"razonamiento", "delegacion", "regla", "dictamen", "retorno"} <= set(tipos)
    assert traza.metricas.tokens_entrada == 4800 and traza.metricas.costo_usd > 0
    assert ctx.propuesta_id and servicio.repo.solicitud(ctx.propuesta_id).estado.value == "BORRADOR"
