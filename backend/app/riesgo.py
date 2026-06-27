"""Combinación de susceptibilidad (DÓNDE) x probabilidad temporal (CUÁNDO) -> mapa de luces.

riesgo_combinado = W_TEMPORAL * prob_temporal + W_SUSC * susceptibilidad   (pesos TUNEABLES)
nivel:  VERDE   < 0.30
        AMARILLO 0.30 - 0.60
        ROJO    > 0.60
"""
from __future__ import annotations

from . import config

COLORES = {
    "VERDE": "#2ecc71",
    "AMARILLO": "#f1c40f",
    "ROJO": "#e74c3c",
}


def clasificar_nivel(riesgo: float) -> str:
    if riesgo > config.UMBRAL_ROJO:
        return "ROJO"
    if riesgo >= config.UMBRAL_AMARILLO:
        return "AMARILLO"
    return "VERDE"


def combinar(prob_temporal: float, susceptibilidad: float) -> dict:
    """Devuelve riesgo_combinado + nivel + color."""
    riesgo = config.W_TEMPORAL * float(prob_temporal) + config.W_SUSC * float(susceptibilidad)
    riesgo = round(riesgo, 4)
    nivel = clasificar_nivel(riesgo)
    return {"riesgo_combinado": riesgo, "nivel": nivel, "color": COLORES[nivel]}


def evaluar_punto(props: dict, prob_temporal: float, alerta_temporal: bool,
                  clima: dict) -> dict:
    """Objeto de salida del endpoint /riesgo para un punto de alerta."""
    susc = float(props.get("susceptibilidad") or 0.0)
    comb = combinar(prob_temporal, susc)
    return {
        "lat": props.get("lat"),
        "lon": props.get("lon"),
        "susceptibilidad": round(susc, 4),
        "prob_temporal": round(float(prob_temporal), 4),
        "riesgo_combinado": comb["riesgo_combinado"],
        "nivel": comb["nivel"],
        "color": comb["color"],
        "alerta_temporal": bool(alerta_temporal),
        "lluvia_24h": clima.get("precip_24h"),
        "lluvia_72h": clima.get("precip_72h"),
        "estacion_cercana": props.get("estacion_cercana"),
        "tipo": props.get("tipo"),
    }
