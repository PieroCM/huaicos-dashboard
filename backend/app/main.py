"""API FastAPI del dashboard de huaicos (Lima Este). Runtime SIN Spark.

Endpoints:
  GET /quebradas              -> geojson de susceptibilidad (capa base, el DÓNDE).
  GET /clima                  -> clima en vivo por estación (Open-Meteo).
  GET /riesgo                 -> por punto de alerta: susceptibilidad x temporal (mapa de luces).
  GET /pronostico?estacion=   -> prob por día a 7 días para una estación.
"""
from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from . import config, modelos, openmeteo, riesgo

# Estado en memoria cargado al inicio.
STATE: dict = {"quebradas": None, "puntos": None, "alerta": [], "coords": []}


def _cargar_geojson(path: str):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _construir_alerta() -> None:
    """Extrae los puntos de alerta de puntos.geojson en orden estable (props + lat/lon)."""
    STATE["alerta"] = []
    STATE["coords"] = []
    puntos = STATE.get("puntos")
    if not puntos:
        return
    for feat in puntos.get("features", []):
        props = feat.get("properties", {})
        if not props.get("es_alerta"):
            continue
        lon, lat = feat["geometry"]["coordinates"]
        p = dict(props)
        p["lat"], p["lon"] = lat, lon
        STATE["alerta"].append(p)
        STATE["coords"].append([lat, lon])


@asynccontextmanager
async def lifespan(app: FastAPI):
    modelos.cargar_modelos()
    STATE["quebradas"] = _cargar_geojson(config.PATH_QUEBRADAS)
    STATE["puntos"] = _cargar_geojson(config.PATH_PUNTOS)
    _construir_alerta()
    yield


app = FastAPI(
    title="Huaicos Dashboard API",
    description="Alerta de huaicos para Lima Este: susceptibilidad (DÓNDE) x temporal en vivo (CUÁNDO).",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # abierto para el frontend Vue
    allow_methods=["*"],
    allow_headers=["*"],
)


def _exigir_puntos():
    if not STATE["alerta"]:
        raise HTTPException(
            status_code=503,
            detail="puntos.geojson no disponible. Corre scripts/preparar_puntos.py (entorno Spark).",
        )


def _clima_raw():
    """Respuesta cruda de Open-Meteo alineada con STATE['coords'] (1 batch + caché)."""
    return openmeteo.obtener_clima(STATE["coords"])


@app.get("/")
def raiz():
    return {
        "servicio": "Huaicos Dashboard API",
        "endpoints": ["/quebradas", "/clima", "/riesgo", "/pronostico?estacion=", "/docs"],
        "puntos_alerta": len(STATE["alerta"]),
        "estaciones": [e["nombre"] for e in config.ESTACIONES],
    }


@app.get("/health")
def health():
    return {
        "ok": True,
        "modelos_cargados": modelos._TEMPORAL is not None and modelos._SUSC is not None,
        "quebradas": STATE["quebradas"] is not None,
        "puntos_alerta": len(STATE["alerta"]),
        "cache_clima_seg": openmeteo.edad_cache_seg(),
    }


@app.get("/quebradas")
def quebradas():
    """GeoJSON de susceptibilidad por celda (capa base)."""
    if STATE["quebradas"] is None:
        raise HTTPException(status_code=404, detail="susceptibilidad_quebradas.geojson no encontrado.")
    return STATE["quebradas"]


@app.get("/clima")
def clima():
    """Clima en vivo por estación (precip 3h/24h/72h, temperatura, humedad, viento)."""
    _exigir_puntos()
    raw = _clima_raw()
    salida = []
    for i, p in enumerate(STATE["alerta"]):
        if p.get("tipo") != "estacion":
            continue
        m = openmeteo.metricas_punto(raw[i])
        salida.append({
            "estacion": p.get("nombre") or p.get("estacion_cercana"),
            "lat": p["lat"],
            "lon": p["lon"],
            **m,
        })
    return {"actualizado": salida[0]["hora"] if salida else None, "estaciones": salida}


@app.get("/riesgo")
def riesgo_endpoint():
    """Por cada punto de alerta: combinación susceptibilidad x temporal (mapa de luces)."""
    _exigir_puntos()
    raw = _clima_raw()
    salida = []
    for i, p in enumerate(STATE["alerta"]):
        m = openmeteo.metricas_punto(raw[i])
        pred = modelos.predecir_temporal(p, m)
        salida.append(
            riesgo.evaluar_punto(p, pred["prob_temporal"], pred["alerta_temporal"], m)
        )
    salida.sort(key=lambda d: d["riesgo_combinado"], reverse=True)
    return {"n_puntos": len(salida), "puntos": salida}


@app.get("/pronostico")
def pronostico(estacion: str = Query(..., description="Nombre de estación: Chosica, Chaclacayo o Lurigancho")):
    """Probabilidad temporal por día a 7 días para la estación indicada."""
    _exigir_puntos()
    # Buscar el punto de alerta de tipo estación con ese nombre.
    idx = next(
        (i for i, p in enumerate(STATE["alerta"])
         if p.get("tipo") == "estacion"
         and (p.get("nombre") or p.get("estacion_cercana", "")).lower() == estacion.lower()),
        None,
    )
    if idx is None:
        disponibles = [e["nombre"] for e in config.ESTACIONES]
        raise HTTPException(status_code=404, detail=f"Estación '{estacion}' no encontrada. Use: {disponibles}")
    raw = _clima_raw()
    p = STATE["alerta"][idx]
    dias = openmeteo.pronostico_diario(raw[idx])
    out = []
    for d in dias:
        pred = modelos.predecir_temporal(p, d["clima"])
        out.append({
            "fecha": d["fecha"],
            "prob_temporal": round(pred["prob_temporal"], 4),
            "alerta": pred["alerta_temporal"],
            "lluvia_dia_mm": d["lluvia_dia_mm"],
        })
    return {
        "estacion": p.get("nombre") or estacion,
        "lat": p["lat"],
        "lon": p["lon"],
        "umbral_decision": modelos.umbral_temporal(),
        "pronostico": out,
    }
