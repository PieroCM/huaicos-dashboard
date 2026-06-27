"""Cliente Open-Meteo: 1 sola llamada batch + caché en memoria (TTL 60 min) + persistencia.

Open-Meteo admite multi-coordenada pasando lat/lon separadas por coma; en ese caso la
respuesta es una LISTA de objetos (uno por coordenada) en el mismo orden enviado.

Lima (America/Lima) es UTC-5 fijo (sin horario de verano) -> usamos offset fijo y evitamos
depender de la base de datos IANA (problemática en Windows sin el paquete `tzdata`).
"""
from __future__ import annotations

import json
import os
import time
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from typing import Sequence

import httpx

from . import config

LIMA = timezone(timedelta(hours=-5))

# Caché en memoria: la última respuesta cruda y las coordenadas a las que corresponde.
_cache = {"ts": 0.0, "coords": None, "raw": None}


def _ahora_lima() -> datetime:
    return datetime.now(timezone.utc).astimezone(LIMA)


def _coords_key(coords: Sequence[Sequence[float]]):
    return [[round(float(la), 5), round(float(lo), 5)] for la, lo in coords]


# ---------------------------------------------------------------------------
# Persistencia en disco
# ---------------------------------------------------------------------------
def _cargar_cache_disco() -> None:
    if _cache["raw"] is not None or not os.path.exists(config.PATH_CLIMA_CACHE):
        return
    try:
        with open(config.PATH_CLIMA_CACHE, encoding="utf-8") as f:
            d = json.load(f)
        _cache.update(ts=float(d["ts"]), coords=d["coords"], raw=d["raw"])
    except Exception:
        pass


def _guardar_cache_disco() -> None:
    try:
        os.makedirs(config.DATA_DIR, exist_ok=True)
        with open(config.PATH_CLIMA_CACHE, "w", encoding="utf-8") as f:
            json.dump(
                {"ts": _cache["ts"], "coords": _cache["coords"], "raw": _cache["raw"]},
                f, ensure_ascii=False,
            )
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Llamada batch
# ---------------------------------------------------------------------------
def _fetch(coords: Sequence[Sequence[float]]) -> list:
    lats = ",".join(f"{float(la):.5f}" for la, _ in coords)
    lons = ",".join(f"{float(lo):.5f}" for _, lo in coords)
    params = {
        "latitude": lats,
        "longitude": lons,
        "hourly": "precipitation,temperature_2m,relative_humidity_2m,wind_speed_10m",
        "past_days": config.PAST_DAYS,
        "forecast_days": config.FORECAST_DAYS,
        "timezone": config.TIMEZONE,
    }
    r = httpx.get(config.OPENMETEO_URL, params=params, timeout=30.0)
    r.raise_for_status()
    data = r.json()
    # multi-coord -> lista; single coord -> dict. Normalizamos a lista.
    return data if isinstance(data, list) else [data]


def obtener_clima(coords: Sequence[Sequence[float]], forzar: bool = False) -> list:
    """Devuelve la respuesta cruda de Open-Meteo (lista alineada con `coords`).

    Hace UNA sola llamada batch; reutiliza la caché si tiene < 60 min y las coordenadas
    coinciden. Persiste la última respuesta en data/clima_cache.json.
    """
    _cargar_cache_disco()
    ahora = time.time()
    key = _coords_key(coords)
    fresco = (
        not forzar
        and _cache["raw"] is not None
        and _cache["coords"] == key
        and (ahora - _cache["ts"]) < config.CACHE_TTL_SEG
    )
    if not fresco:
        raw = _fetch(coords)
        _cache.update(ts=ahora, coords=key, raw=raw)
        _guardar_cache_disco()
    return _cache["raw"]


def edad_cache_seg() -> float | None:
    """Antigüedad de la caché en segundos (None si no hay)."""
    if _cache["raw"] is None:
        return None
    return time.time() - _cache["ts"]


# ---------------------------------------------------------------------------
# Cálculo de métricas por punto
# ---------------------------------------------------------------------------
def _indice_ahora(times: list[str]) -> int:
    """Último índice horario cuyo timestamp <= ahora (hora Lima)."""
    objetivo = _ahora_lima().strftime("%Y-%m-%dT%H:00")
    idx = 0
    for i, t in enumerate(times):
        if t <= objetivo:
            idx = i
        else:
            break
    return idx


def _suma_movil(arr: list, idx: int, horas: int) -> float:
    ini = max(0, idx - horas + 1)
    return round(sum(v for v in arr[ini: idx + 1] if v is not None), 2)


def _val(arr: list, idx: int):
    return arr[idx] if 0 <= idx < len(arr) and arr[idx] is not None else None


def metricas_punto(loc: dict) -> dict:
    """precip_instantanea / 3h / 24h / 72h, temperatura, humedad, viento (valor en 'ahora')."""
    h = loc.get("hourly", {})
    times = h.get("time") or []
    idx = _indice_ahora(times)
    precip = h.get("precipitation") or []
    return {
        "hora": times[idx] if idx < len(times) else None,
        "precip_instantanea": round(_val(precip, idx) or 0.0, 2),
        "precip_3h": _suma_movil(precip, idx, 3),
        "precip_24h": _suma_movil(precip, idx, 24),
        "precip_72h": _suma_movil(precip, idx, 72),
        "temperatura": _val(h.get("temperature_2m") or [], idx),
        "humedad": _val(h.get("relative_humidity_2m") or [], idx),
        "viento": _val(h.get("wind_speed_10m") or [], idx),
    }


def _media(vals: list):
    xs = [v for v in vals if v is not None]
    return round(sum(xs) / len(xs), 1) if xs else None


def _rolling_max(p: list, w: int) -> float:
    if not p:
        return 0.0
    if len(p) <= w:
        return round(sum(p), 2)
    return round(max(sum(p[j: j + w]) for j in range(len(p) - w + 1)), 2)


def pronostico_diario(loc: dict) -> list[dict]:
    """Agrega el horario por día -> features de clima diarias para los próximos 7 días.

    TUNEABLE: precip_24h = suma del día; precip_72h = suma móvil de 3 días;
    precip_3h = pico móvil de 3 h del día; precip_instantanea = pico horario del día.
    """
    h = loc.get("hourly", {})
    times = h.get("time") or []
    precip = h.get("precipitation") or []
    temp = h.get("temperature_2m") or []
    hum = h.get("relative_humidity_2m") or []
    viento = h.get("wind_speed_10m") or []

    dias: "OrderedDict[str, list[int]]" = OrderedDict()
    for i, t in enumerate(times):
        dias.setdefault(t[:10], []).append(i)
    fechas = list(dias.keys())
    precip_dia = {f: round(sum((precip[i] or 0.0) for i in dias[f]), 2) for f in fechas}

    hoy = _ahora_lima().strftime("%Y-%m-%d")
    futuras = [f for f in fechas if f >= hoy][: config.FORECAST_DAYS]

    salida = []
    for f in futuras:
        idxs = dias[f]
        p = [precip[i] or 0.0 for i in idxs]
        pos = fechas.index(f)
        ventana = fechas[max(0, pos - 2): pos + 1]
        clima = {
            "precip_instantanea": round(max(p) if p else 0.0, 2),
            "precip_3h": _rolling_max(p, 3),
            "precip_24h": precip_dia[f],
            "precip_72h": round(sum(precip_dia[x] for x in ventana), 2),
            "temperatura": _media([temp[i] for i in idxs]),
            "humedad": _media([hum[i] for i in idxs]),
            "viento": _media([viento[i] for i in idxs]),
        }
        salida.append({"fecha": f, "clima": clima, "lluvia_dia_mm": precip_dia[f]})
    return salida
