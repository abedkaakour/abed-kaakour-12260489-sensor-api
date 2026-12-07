"""Sensor API: in-memory sensor readings with stats and an HTML dashboard."""

import html
import itertools
import threading
from collections import deque
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="Sensor API")


class ReadingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sensor_id: str = Field(min_length=1, max_length=20)
    value: float = Field(ge=-1000, le=1000, strict=True, allow_inf_nan=False)
    unit: Literal["C", "%", "V"]


class Reading(ReadingIn):
    id: int


class Stats(BaseModel):
    sensor_id: str
    count: int
    min: float
    max: float
    mean: float


MAX_READINGS = 10000

_readings: deque[Reading] = deque(maxlen=MAX_READINGS)
_next_id = 1
_lock = threading.Lock()


def reset_store() -> None:
    """Clear all readings and restart ids at 1."""
    global _next_id
    with _lock:
        _readings.clear()
        _next_id = 1


@app.post("/readings", status_code=201, response_model=Reading)
def create_reading(reading: ReadingIn) -> Reading:
    global _next_id
    with _lock:
        stored = Reading(id=_next_id, **reading.model_dump())
        _readings.append(stored)
        _next_id += 1
    return stored


@app.get("/readings", response_model=list[Reading])
def list_readings(sensor_id: str | None = None) -> list[Reading]:
    with _lock:
        snapshot = list(_readings)
    if sensor_id is None:
        return snapshot
    return [r for r in snapshot if r.sensor_id == sensor_id]


@app.get("/stats/{sensor_id}", response_model=Stats)
def sensor_stats(sensor_id: str) -> Stats:
    with _lock:
        values = [r.value for r in _readings if r.sensor_id == sensor_id]
    if not values:
        raise HTTPException(status_code=404, detail="Unknown sensor")
    return Stats(
        sensor_id=sensor_id,
        count=len(values),
        min=min(values),
        max=max(values),
        mean=round(sum(values) / len(values), 2),
    )


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    with _lock:
        latest = list(itertools.islice(reversed(_readings), 10))

    if latest:
        rows = "\n".join(
            "<tr>"
            f"<td>{r.id}</td>"
            f"<td>{html.escape(r.sensor_id)}</td>"
            f"<td>{html.escape(str(r.value))}</td>"
            f"<td>{html.escape(r.unit)}</td>"
            "</tr>"
            for r in latest
        )
    else:
        rows = '<tr><td colspan="4">No readings yet.</td></tr>'

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="5">
<title>Sensor Dashboard</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
  table {{ border-collapse: collapse; }}
  th, td {{ border: 1px solid #ccc; padding: 0.4rem 0.8rem; text-align: left; }}
  th {{ background: #f3f3f3; }}
</style>
</head>
<body>
<h1>Latest readings</h1>
<table>
<thead><tr><th>ID</th><th>Sensor</th><th>Value</th><th>Unit</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</body>
</html>"""
