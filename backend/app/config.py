"""Constantes y rutas compartidas del backend."""
from __future__ import annotations

import os

# --- Rutas (relativas a backend/) ----------------------------------------------------
APP_DIR = os.path.dirname(os.path.abspath(__file__))          # .../backend/app
BACKEND_DIR = os.path.dirname(APP_DIR)                         # .../backend
MODELS_DIR = os.path.join(BACKEND_DIR, "models")
DATA_DIR = os.path.join(BACKEND_DIR, "data")

PATH_TEMPORAL = os.path.join(MODELS_DIR, "temporal_rf.joblib")
PATH_SUSC = os.path.join(MODELS_DIR, "clasificacion_susc.joblib")
PATH_QUEBRADAS = os.path.join(MODELS_DIR, "susceptibilidad_quebradas.geojson")
PATH_PUNTOS = os.path.join(DATA_DIR, "puntos.geojson")
PATH_CLIMA_CACHE = os.path.join(DATA_DIR, "clima_cache.json")

# --- Estaciones representativas (coordenadas del enunciado) --------------------------
ESTACIONES = [
    {"nombre": "Chosica", "lat": -11.93, "lon": -76.70},
    {"nombre": "Chaclacayo", "lat": -11.98, "lon": -76.77},
    {"nombre": "Lurigancho", "lat": -11.92, "lon": -76.82},
]

# Nº de celdas de mayor susceptibilidad que se marcan como puntos de alerta.
N_CELDAS_ALERTA = 10

# --- Pesos de la combinación de riesgo (TUNEABLES) -----------------------------------
W_TEMPORAL = 0.6
W_SUSC = 0.4

# Umbrales de nivel (sobre riesgo_combinado en [0, 1]).
UMBRAL_AMARILLO = 0.30
UMBRAL_ROJO = 0.60

# --- Open-Meteo ----------------------------------------------------------------------
OPENMETEO_URL = "https://api.open-meteo.com/v1/forecast"
TIMEZONE = "America/Lima"
# 31 días de histórico para el contexto de lluvia (acumulado 7/30 días, días sin lluvia).
# Las sumas móviles de 24h/72h solo usan las últimas horas; el resto alimenta el histórico.
PAST_DAYS = 31
FORECAST_DAYS = 7
CACHE_TTL_SEG = 60 * 60  # 60 minutos
