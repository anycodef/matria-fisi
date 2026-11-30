"""Persistencia en SQLite: solicitudes, auditoría y trazas de ejecución de agentes."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .dominio.modelos import EstadoSolicitud, Solicitud

ESQUEMA = """
CREATE TABLE IF NOT EXISTS solicitudes (
    id TEXT PRIMARY KEY,
    estudiante TEXT NOT NULL,
    periodo TEXT NOT NULL,
    estado TEXT NOT NULL,
    datos TEXT NOT NULL,
    creada TEXT NOT NULL,
    actualizada TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_sol_est ON solicitudes(estudiante, estado);
CREATE TABLE IF NOT EXISTS auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    accion TEXT NOT NULL,
    estudiante TEXT,
    solicitud TEXT,
    detalle TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    sesion TEXT NOT NULL,
    estudiante TEXT NOT NULL,
    modo TEXT NOT NULL,
    mensaje TEXT NOT NULL,
    eventos TEXT NOT NULL,
    final TEXT,
    metricas TEXT,
    creada TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS contador (clave TEXT PRIMARY KEY, valor INTEGER NOT NULL);
"""


def ahora() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Repositorio:
    def __init__(self, ruta: Path | str = ":memory:") -> None:
        if ruta != ":memory:":
            Path(ruta).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(ruta), check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._lock:
            self._db.executescript(ESQUEMA)

    # ------------------------------------------------------------- utilidades
    def siguiente(self, clave: str) -> int:
        with self._lock, self._db:
            self._db.execute(
                "INSERT INTO contador(clave, valor) VALUES (?, 1) "
                "ON CONFLICT(clave) DO UPDATE SET valor = valor + 1",
                (clave,),
            )
            return self._db.execute(
                "SELECT valor FROM contador WHERE clave=?", (clave,)
            ).fetchone()[0]

    def reiniciar(self) -> None:
        with self._lock, self._db:
            for t in ("solicitudes", "auditoria", "runs", "contador"):
                self._db.execute(f"DELETE FROM {t}")

    # ------------------------------------------------------------ solicitudes
    def guardar_solicitud(self, sol: Solicitud) -> Solicitud:
        with self._lock, self._db:
            self._db.execute(
                "INSERT INTO solicitudes(id, estudiante, periodo, estado, datos, creada, actualizada)"
                " VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET estado=excluded.estado,"
                " datos=excluded.datos, actualizada=excluded.actualizada",
                (
                    sol.id,
                    sol.estudiante,
                    sol.periodo,
                    sol.estado.value,
                    sol.model_dump_json(),
                    sol.creada,
                    sol.actualizada,
                ),
            )
        return sol

    def solicitud(self, sid: str) -> Solicitud | None:
        with self._lock:
            fila = self._db.execute("SELECT datos FROM solicitudes WHERE id=?", (sid,)).fetchone()
        return Solicitud.model_validate_json(fila["datos"]) if fila else None

    def solicitudes(
        self, estudiante: str | None = None, estados: list[EstadoSolicitud] | None = None
    ) -> list[Solicitud]:
        sql, args = "SELECT datos FROM solicitudes WHERE 1=1", []
        if estudiante:
            sql += " AND estudiante=?"
            args.append(estudiante)
        if estados:
            sql += f" AND estado IN ({','.join('?' * len(estados))})"
            args.extend(e.value for e in estados)
        sql += " ORDER BY creada DESC, id DESC"
        with self._lock:
            filas = self._db.execute(sql, args).fetchall()
        return [Solicitud.model_validate_json(f["datos"]) for f in filas]

    # -------------------------------------------------------------- auditoría
    def auditar(
        self,
        actor: str,
        accion: str,
        detalle: dict[str, Any],
        estudiante: str | None = None,
        solicitud: str | None = None,
    ) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT INTO auditoria(ts, actor, accion, estudiante, solicitud, detalle)"
                " VALUES (?,?,?,?,?,?)",
                (
                    ahora(),
                    actor,
                    accion,
                    estudiante,
                    solicitud,
                    json.dumps(detalle, ensure_ascii=False),
                ),
            )

    def auditoria(self, estudiante: str | None = None, limite: int = 200) -> list[dict]:
        sql, args = "SELECT * FROM auditoria", []
        if estudiante:
            sql += " WHERE estudiante=?"
            args.append(estudiante)
        sql += " ORDER BY id DESC LIMIT ?"
        args.append(limite)
        with self._lock:
            filas = self._db.execute(sql, args).fetchall()
        return [dict(f) | {"detalle": json.loads(f["detalle"])} for f in filas]

    # ------------------------------------------------------------------- runs
    def guardar_run(self, run: dict[str, Any]) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO runs(id, sesion, estudiante, modo, mensaje, eventos, final,"
                " metricas, creada) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    run["id"],
                    run["sesion"],
                    run["estudiante"],
                    run["modo"],
                    run["mensaje"],
                    json.dumps(run["eventos"], ensure_ascii=False),
                    json.dumps(run.get("final"), ensure_ascii=False),
                    json.dumps(run.get("metricas"), ensure_ascii=False),
                    run["creada"],
                ),
            )

    def run(self, rid: str) -> dict | None:
        with self._lock:
            f = self._db.execute("SELECT * FROM runs WHERE id=?", (rid,)).fetchone()
        if not f:
            return None
        return dict(f) | {k: json.loads(f[k]) for k in ("eventos", "final", "metricas")}

    def runs(self, estudiante: str | None = None, limite: int = 30) -> list[dict]:
        sql, args = "SELECT id, sesion, estudiante, modo, mensaje, metricas, creada FROM runs", []
        if estudiante:
            sql += " WHERE estudiante=?"
            args.append(estudiante)
        sql += " ORDER BY creada DESC LIMIT ?"
        args.append(limite)
        with self._lock:
            filas = self._db.execute(sql, args).fetchall()
        return [dict(f) | {"metricas": json.loads(f["metricas"] or "null")} for f in filas]
