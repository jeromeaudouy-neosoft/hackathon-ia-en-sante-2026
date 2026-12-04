# Contexte de build = racine du repo, pour accéder à train_model/
#   Coolify : Base Directory "/" + Dockerfile Location "/backend/Dockerfile"
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MODEL_PATH=/app/model/modele_chutes.joblib

WORKDIR /app

# Dépendances d'abord : couche mise en cache tant que requirements.txt ne change pas
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/main.py backend/db.py ./
COPY backend/service ./service
COPY backend/risque_chute ./risque_chute
COPY train_model/modele_chutes.joblib ./model/modele_chutes.joblib

# Utilisateur non-root
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

# /api/health vérifie aussi la connexion à PostgreSQL. En Python : l'image slim n'a ni curl ni wget
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"

# --proxy-headers : derrière le proxy de Coolify (HTTPS terminé par Traefik)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
