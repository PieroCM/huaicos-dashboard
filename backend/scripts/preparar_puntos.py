"""PASO 1 (offline, CON Spark) — enriquece puntos con features de terreno -> puntos.geojson.

Corre con el Python que tiene pyspark + sklearn (el Python global del proyecto BigData):
    python backend/scripts/preparar_puntos.py

Lee proyectobigdata.gold_susc_buffer (features de terreno + lat/lon), calcula la
susceptibilidad con el modelo (mismo que el geojson), deriva estacion_cercana, marca los
puntos de alerta (3 estaciones + 10 celdas top) y exporta backend/data/puntos.geojson.

NO se usa Spark en el runtime del backend; este script es la única pieza que lo necesita.
"""
from __future__ import annotations

import json
import math
import os
import sys

# Consola Windows en cp1252 -> fuerza UTF-8 para no romper prints con emojis (local_setup).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# --- Rutas / imports ------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))          # .../backend/scripts
BACKEND = os.path.dirname(HERE)                            # .../backend
sys.path.insert(0, BACKEND)                               # para importar app.*

WS = os.path.dirname(os.path.dirname(BACKEND))            # .../Big_DATA
BIGDATA_DIR = os.path.join(WS, "BigData")                 # .../Big_DATA/BigData
LOCAL_SETUP_DIR = os.path.join(BIGDATA_DIR, "Codigo", "01_Bronze_local")
FALLBACK = r"C:\Users\marks\Documents\Piero\Big_DATA\BigData\Codigo\01_Bronze_local"
for d in (LOCAL_SETUP_DIR, FALLBACK):
    if os.path.isdir(d):
        sys.path.insert(0, d)
        break

# local_setup tiene rutas por defecto al path antiguo (Piero\BigData). Apuntamos el
# warehouse/raíz a ESTE proyecto (Piero\Big_DATA\BigData), donde vive gold_susc_buffer.
os.environ.setdefault("BIGDATA_LOCAL_ROOT", BIGDATA_DIR)
os.environ.setdefault("BIGDATA_WAREHOUSE", os.path.join(BIGDATA_DIR, "spark_warehouse"))
# Evita UnicodeEncodeError al imprimir (consola cp1252 en Windows).
os.environ.setdefault("PYTHONUTF8", "1")

from local_setup import spark, SCHEMA_NAME  # noqa: E402  (bootstrap Spark)
from app import config, modelos             # noqa: E402

TERRENO = [
    "elevacion_m", "pendiente_grados", "aspecto_sin", "aspecto_cos",
    "curvatura_plan", "curvatura_perfil", "tri", "twi",
    "dist_drenaje_m", "dist_falla_m", "ndvi_promedio",
]


def _num(v):
    """float finito o None (evita NaN en el JSON)."""
    try:
        f = float(v)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def _lito(v):
    if v is None:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    return str(v)


def _haversine(la1, lo1, la2, lo2):
    R = 6371000.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dphi = math.radians(la2 - la1)
    dl = math.radians(lo2 - lo1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _estacion_cercana(lat, lon):
    return min(config.ESTACIONES, key=lambda e: _haversine(lat, lon, e["lat"], e["lon"]))["nombre"]


def main():
    print("=== PASO 1: preparar_puntos.py ===")
    print(f"Leyendo {SCHEMA_NAME}.gold_susc_buffer ...")
    df = spark.table(f"{SCHEMA_NAME}.gold_susc_buffer").toPandas()
    n = len(df)
    print(f"  {n} celdas leídas.")

    filas = df.to_dict("records")

    # Susceptibilidad con el MISMO modelo/spec que el export (reproduce el geojson).
    print("Calculando susceptibilidad con clasificacion_susc.joblib ...")
    susc = modelos.predecir_susceptibilidad(filas)

    # --- Feature por celda ------------------------------------------------------------
    celdas = []
    for i, row in enumerate(filas):
        lat = _num(row.get("latitude"))
        lon = _num(row.get("longitude"))
        if lat is None or lon is None:
            continue
        props = {t: _num(row.get(t)) for t in TERRENO}
        props["susceptibilidad"] = round(float(susc[i]), 4)
        props["litologia"] = _lito(row.get("litologia"))
        props["estacion_cercana"] = _estacion_cercana(lat, lon)
        ih = _num(row.get("is_huaico"))
        props["is_huaico"] = int(ih) if ih is not None else 0
        props["es_alerta"] = False
        props["tipo"] = "celda"
        celdas.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
            "properties": props,
        })

    # --- Marcar 10 celdas de mayor susceptibilidad ------------------------------------
    orden = sorted(range(len(celdas)), key=lambda k: celdas[k]["properties"]["susceptibilidad"],
                   reverse=True)
    for k in orden[: config.N_CELDAS_ALERTA]:
        celdas[k]["properties"]["es_alerta"] = True
        celdas[k]["properties"]["tipo"] = "celda_alerta"

    # --- Features de estación (terreno copiado de la celda más cercana) ---------------
    estaciones_feats = []
    for est in config.ESTACIONES:
        # celda más cercana
        kmin, dmin = None, float("inf")
        for k, c in enumerate(celdas):
            clon, clat = c["geometry"]["coordinates"]
            d = _haversine(est["lat"], est["lon"], clat, clon)
            if d < dmin:
                dmin, kmin = d, k
        base = dict(celdas[kmin]["properties"])
        props = {t: base.get(t) for t in TERRENO}
        props["susceptibilidad"] = base.get("susceptibilidad")
        props["litologia"] = base.get("litologia")
        props["estacion_cercana"] = est["nombre"]
        props["nombre"] = est["nombre"]
        props["is_huaico"] = 0
        props["es_alerta"] = True
        props["tipo"] = "estacion"
        estaciones_feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(est["lon"], 6), round(est["lat"], 6)]},
            "properties": props,
        })

    features = estaciones_feats + celdas  # estaciones primero (orden estable)

    gj = {
        "type": "FeatureCollection",
        "name": "puntos_huaicos",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
        "features": features,
    }

    os.makedirs(config.DATA_DIR, exist_ok=True)
    with open(config.PATH_PUNTOS, "w", encoding="utf-8") as f:
        json.dump(gj, f, ensure_ascii=False, allow_nan=False)

    n_alerta = sum(1 for ft in features if ft["properties"].get("es_alerta"))
    print(f"  puntos.geojson OK -> {config.PATH_PUNTOS}")
    print(f"  features={len(features)} ({len(celdas)} celdas + {len(estaciones_feats)} estaciones), "
          f"es_alerta={n_alerta} (3 estaciones + {config.N_CELDAS_ALERTA} celdas top)")
    print("LISTO.")


if __name__ == "__main__":
    main()
