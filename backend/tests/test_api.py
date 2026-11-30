import json

from conftest import ANA
from fastapi.testclient import TestClient

from matria.api import app

cliente = TestClient(app)


def setup_function():
    cliente.post("/api/demo/reiniciar")


def _stream(mensaje, sesion="t1"):
    with cliente.stream(
        "POST", "/api/chat/stream", json={"sesion": sesion, "estudiante": ANA, "mensaje": mensaje}
    ) as r:
        assert r.status_code == 200
        eventos, final = [], None
        for linea in r.iter_lines():
            if linea.startswith("data: "):
                item = json.loads(linea[6:])
                if item["tipo"] == "evento":
                    eventos.append(item["evento"])
                elif item["tipo"] == "final":
                    final = item["final"]
    return eventos, final


def test_salud_y_arquitectura():
    assert cliente.get("/api/salud").json()["modo_defecto"] == "simulado"
    arq = cliente.get("/api/arquitectura").json()
    assert len(arq["agentes"]) == 2
    assert arq["puerta"]["herramientas_con_poder_de_aprobar"] == []


def test_flujo_extremo_a_extremo():
    eventos, final = _stream("Quiero llevar Base de Datos II, Sistemas Operativos e IS603")
    tipos = {e["tipo"] for e in eventos}
    assert {
        "inicio",
        "intencion",
        "delegacion",
        "herramienta",
        "regla",
        "dictamen",
        "retorno",
        "respuesta",
        "fin",
    } <= tipos
    assert any(e["nivel"] == 1 for e in eventos)  # eventos anidados bajo la delegación
    pid = final["propuesta_id"]
    assert any(a["tipo"] == "dictamen" for a in final["adjuntos"])

    # El estudiante envía con el botón (consentimiento explícito) ...
    r = cliente.post(f"/api/solicitudes/{pid}/enviar", json={"estudiante": ANA})
    assert r.json()["estado"] == "PENDIENTE_COORDINACION"
    cola = cliente.get("/api/solicitudes?estado=PENDIENTE_COORDINACION").json()
    assert [s["id"] for s in cola] == [pid]

    # ... y solo Coordinación confirma.
    r = cliente.post(f"/api/solicitudes/{pid}/decision", json={"decision": "aprobar"})
    assert r.status_code == 200 and r.json()["estado"] == "APROBADA"
    notif = cliente.get(f"/api/estudiantes/{ANA}/notificaciones").json()
    assert notif[0]["accion"] == "solicitud_aprobada"
    run = cliente.get(f"/api/runs/{final['run_id']}").json()
    assert run["eventos"][0]["tipo"] == "inicio"


def test_errores_de_negocio_son_409():
    _, final = _stream("Quiero llevar Base de Datos II y Sistemas Operativos")
    pid = final["propuesta_id"]
    r = cliente.post(f"/api/solicitudes/{pid}/decision", json={"decision": "aprobar"})
    assert r.status_code == 409 and r.json()["codigo"] == "estado_invalido"
