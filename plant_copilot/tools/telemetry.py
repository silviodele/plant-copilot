"""Tool dati: query su telemetria e allarmi (TimescaleDB popolato da forge-telemetry)."""
from __future__ import annotations

import psycopg

DSN = "host=localhost port=5432 dbname=telemetry user=forge password=forge"

# Definizioni dei tool nel formato dell'API Anthropic.
TELEMETRY_TOOLS = [
    {
        "name": "query_telemetry",
        "description": (
            "Recupera statistiche sulla telemetria di un sensore in una finestra temporale: "
            "media, minimo, massimo, ultimo valore e numero di campioni. "
            "Usa questo tool per capire il comportamento recente di un sensore."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "sensor_id": {"type": "string", "description": "ID del sensore, es. vib-x-001"},
                "minutes": {"type": "integer", "description": "Ampiezza della finestra in minuti", "default": 60},
            },
            "required": ["sensor_id"],
        },
    },
    {
        "name": "get_active_alarms",
        "description": (
            "Recupera gli allarmi recenti dell'impianto, ordinati dal più recente, "
            "con severità, codice e valore che li ha scatenati."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "minutes": {"type": "integer", "description": "Finestra in minuti", "default": 60},
                "sensor_id": {"type": "string", "description": "Filtra per sensore (opzionale)"},
            },
        },
    },
]


def query_telemetry(sensor_id: str, minutes: int = 60) -> dict:
    with psycopg.connect(DSN) as conn:
        row = conn.execute(
            """
            SELECT count(*), avg(value), min(value), max(value),
                   (SELECT value FROM telemetry WHERE sensor_id = %(sid)s ORDER BY ts DESC LIMIT 1)
            FROM telemetry
            WHERE sensor_id = %(sid)s AND ts > now() - make_interval(mins => %(mins)s)
            """,
            {"sid": sensor_id, "mins": minutes},
        ).fetchone()
    count, avg, vmin, vmax, last = row
    if not count:
        return {"sensor_id": sensor_id, "samples": 0, "note": "Nessun dato nella finestra richiesta"}
    return {
        "sensor_id": sensor_id,
        "window_minutes": minutes,
        "samples": count,
        "avg": round(float(avg), 3),
        "min": round(float(vmin), 3),
        "max": round(float(vmax), 3),
        "last": round(float(last), 3),
    }


def get_active_alarms(minutes: int = 60, sensor_id: str | None = None) -> list[dict]:
    query = """
        SELECT ts, sensor_id, severity, code, message, value, threshold
        FROM alarms
        WHERE ts > now() - make_interval(mins => %(mins)s)
    """
    params: dict = {"mins": minutes}
    if sensor_id:
        query += " AND sensor_id = %(sid)s"
        params["sid"] = sensor_id
    query += " ORDER BY ts DESC LIMIT 50"

    with psycopg.connect(DSN) as conn:
        rows = conn.execute(query, params).fetchall()
    return [
        {
            "ts": str(ts), "sensor_id": sid, "severity": sev,
            "code": code, "message": msg, "value": val, "threshold": th,
        }
        for ts, sid, sev, code, msg, val, th in rows
    ]
