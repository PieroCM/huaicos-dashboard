"""Carga de modelos sklearn y predicción — SIN Spark.

Cada `.joblib` es un dict (ver BigData/export_modelos.py):
  temporal_rf.joblib       -> {"model","cols","num","litologias","medians","umbral","seed"}
  clasificacion_susc.joblib-> {"model","cols","num","litologias","medians","seed"}   (sin "umbral")

`cols`        : orden EXACTO de columnas que espera el estimador.
`num`         : columnas numéricas.
`litologias`  : valores de litología -> one-hot en columnas "lito_<valor>".
`medians`     : medianas de imputación (faltantes / NaN).
`umbral`      : umbral de decisión (solo temporal; 0.07).
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

import joblib
import numpy as np

from . import config

# Caché de modelos a nivel de módulo (se cargan una sola vez).
_TEMPORAL: dict | None = None
_SUSC: dict | None = None

UMBRAL_TEMPORAL_DEFECTO = 0.07


def cargar_modelos() -> None:
    """Carga ambos modelos en memoria (idempotente)."""
    global _TEMPORAL, _SUSC
    if _TEMPORAL is None:
        _TEMPORAL = joblib.load(config.PATH_TEMPORAL)
    if _SUSC is None:
        _SUSC = joblib.load(config.PATH_SUSC)


def spec_temporal() -> dict:
    cargar_modelos()
    return _TEMPORAL


def spec_susc() -> dict:
    cargar_modelos()
    return _SUSC


def umbral_temporal() -> float:
    return float(spec_temporal().get("umbral", UMBRAL_TEMPORAL_DEFECTO))


# ---------------------------------------------------------------------------
# Vectorización
# ---------------------------------------------------------------------------
def _valor_numerico(features: dict, col: str, medians: dict) -> float:
    """Valor numérico de `col`; si falta o es NaN usa la mediana (o 0.0)."""
    v = features.get(col, None)
    try:
        if v is None:
            raise ValueError
        v = float(v)
        if math.isnan(v):
            raise ValueError
        return v
    except (TypeError, ValueError):
        m = medians.get(col, 0.0)
        return float(m) if m is not None and not (isinstance(m, float) and math.isnan(m)) else 0.0


def construir_vector(features: dict, spec: dict) -> np.ndarray:
    """Arma X (shape (1, n_features)) en el ORDEN de spec['cols'].

    - Numéricas de spec['num'] (imputa con spec['medians']).
    - Litología -> one-hot en 'lito_<valor>' para cada valor de spec['litologias'].
    - Reindexa a spec['cols'] (columnas faltantes = 0.0).
    """
    medians = spec.get("medians", {})
    fila: dict[str, float] = {}
    for col in spec["num"]:
        fila[col] = _valor_numerico(features, col, medians)
    lito_actual = features.get("litologia", None)
    for L in spec["litologias"]:
        fila["lito_" + str(L)] = 1.0 if lito_actual == L else 0.0
    x = [fila.get(c, 0.0) for c in spec["cols"]]
    return np.asarray([x], dtype=float)


def construir_matriz(lista_features: Sequence[dict], spec: dict) -> np.ndarray:
    """Versión batch de construir_vector para muchas filas (shape (n, n_features))."""
    return np.vstack([construir_vector(f, spec) for f in lista_features])


# ---------------------------------------------------------------------------
# Predicción
# ---------------------------------------------------------------------------
# Features de clima que consume el modelo temporal (el resto son de terreno).
FEATURES_CLIMA = (
    "precip_instantanea",
    "precip_3h",
    "precip_24h",
    "precip_72h",
    "temperatura",
    "humedad",
    "viento",
)


def predecir_temporal(punto_props: dict, clima_punto: dict) -> dict:
    """Probabilidad temporal (lluvia -> huaico) para un punto de alerta.

    `punto_props` : properties del Feature (features de terreno + litologia).
    `clima_punto` : métricas de clima de ESE punto (FEATURES_CLIMA).
    """
    spec = spec_temporal()
    features = dict(punto_props)
    for k in FEATURES_CLIMA:
        features[k] = clima_punto.get(k)
    X = construir_vector(features, spec)
    proba = float(spec["model"].predict_proba(X)[0, 1])
    return {"prob_temporal": proba, "alerta_temporal": bool(proba >= umbral_temporal())}


def predecir_susceptibilidad(lista_features: Iterable[dict]) -> np.ndarray:
    """Susceptibilidad (prob clase 1) para una lista de feature-dicts (uso offline)."""
    spec = spec_susc()
    X = construir_matriz(list(lista_features), spec)
    return spec["model"].predict_proba(X)[:, 1]
