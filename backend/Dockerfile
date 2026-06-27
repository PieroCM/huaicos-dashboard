# Python 3.13 para igualar el entorno de entrenamiento (numpy 2.5.0 / pandas 3.0.3
# requieren >=3.12); así los .joblib se des-serializan sin avisos de versión.
FROM python:3.13-slim

WORKDIR /app

# Dependencias (pins == al entorno de entrenamiento para cargar los .joblib sin warnings)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Código + artefactos (modelos y puntos.geojson). NO se copia clima_cache.json (.dockerignore).
COPY app ./app
COPY data ./data
COPY models ./models

EXPOSE 8000

# Healthcheck sin curl (no está en slim): usa urllib contra /health.
HEALTHCHECK --interval=15s --timeout=5s --start-period=40s --retries=5 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health',timeout=4).status==200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
