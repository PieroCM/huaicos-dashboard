# Huaicos Dashboard — Backend (FASE 1)

Backend FastAPI para alerta temprana de **huaicos** en Lima Este (Chosica / Chaclacayo / Lurigancho).
Combina dos modelos del proyecto BigData:

- **Susceptibilidad** (mapa estático, GradientBoosting) → el **DÓNDE**.
- **Temporal** (alerta por lluvia en vivo, RandomForest, umbral 0.07) → el **CUÁNDO**.

El runtime **no usa Spark**: carga los `.joblib` con sklearn y consume clima real de **Open-Meteo**.
Spark solo se usa una vez, offline, para generar `data/puntos.geojson`.

```
riesgo_combinado = 0.6 · prob_temporal + 0.4 · susceptibilidad   (pesos TUNEABLES en app/config.py)
nivel:  VERDE < 0.30   ·   AMARILLO 0.30–0.60   ·   ROJO > 0.60
```

## Arquitectura

```
backend/
  app/
    config.py     # estaciones, rutas, pesos y umbrales (TUNEABLES)
    openmeteo.py  # 1 sola llamada batch a Open-Meteo + caché 60 min + persistencia
    modelos.py    # carga .joblib (dict spec) + construir_vector + predecir_temporal
    riesgo.py     # combinación susceptibilidad x temporal -> nivel/color
    main.py       # FastAPI + CORS + endpoints
  data/           # puntos.geojson (generado) + clima_cache.json (runtime, gitignored)
  models/         # temporal_rf.joblib, clasificacion_susc.joblib, *_meta.json, susceptibilidad_quebradas.geojson
  scripts/preparar_puntos.py
```

Cada `.joblib` es un `dict`: `{"model", "cols", "num", "litologias", "medians", "umbral"(temporal), "seed"}`.
`construir_vector` arma X en el orden de `cols` (numéricas imputadas con `medians`; litología → OHE `lito_<valor>`).

## 1) Generar puntos.geojson (offline, CON Spark)

Requiere el **Python global** que tiene `pyspark` + `scikit-learn` (el del proyecto BigData):

```powershell
& "C:\Users\marks\AppData\Local\Programs\Python\Python313\python.exe" backend\scripts\preparar_puntos.py
```

Lee `proyectobigdata.gold_susc_buffer`, calcula susceptibilidad, deriva `estacion_cercana`,
marca los puntos de alerta (3 estaciones + 10 celdas de mayor susceptibilidad) y escribe
`backend/data/puntos.geojson` (~4822 features; 13 con `es_alerta`).

## 2) Correr el backend (runtime, SIN Spark)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Swagger: <http://127.0.0.1:8000/docs>
- CORS abierto (para el frontend Vue de la Fase 2).

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/quebradas` | GeoJSON de susceptibilidad por celda (capa base, el DÓNDE). |
| GET | `/clima` | Clima en vivo por estación: precip 3h/24h/72h, temperatura, humedad, viento. |
| GET | `/riesgo` | Por punto de alerta: combinación susceptibilidad x temporal (mapa de luces). |
| GET | `/pronostico?estacion=Chosica` | Probabilidad temporal por día a 7 días. |

## Cadencias recomendadas

- **Temporal / clima:** refrescar cada **hora** (la caché de Open-Meteo es de 60 min; 1 sola llamada batch).
- **Susceptibilidad:** es un mapa estático; recalcular en **batch mensual**.
- Regenerar artefactos: `BigData/export_modelos.py` (modelos + geojson base) y
  `scripts/preparar_puntos.py` (puntos enriquecidos).

## Notas

- No se inventan datos: el clima viene de **Open-Meteo real**; las features de terreno salen de
  `puntos.geojson` (derivado de `gold_susc_buffer`). La susceptibilidad se **lee** del geojson, no se
  recalcula en vivo.
- Lima es UTC−5 fijo (sin horario de verano); el cálculo de "ahora" usa ese offset.
