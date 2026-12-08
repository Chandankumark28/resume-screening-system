# Root Dockerfile = Django backend image (kept for platforms that expect ./Dockerfile).
# The AI service image is docker/Dockerfile.fastapi; docker-compose.yml builds both.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-backend.txt .
RUN pip install -r requirements-backend.txt
COPY backend/ backend/
COPY frontend/ frontend/
COPY ai_service/__init__.py ai_service/__init__.py
COPY ai_service/skill_extraction/ ai_service/skill_extraction/
COPY data/processed/ data/processed/
COPY data/sample/ data/sample/
COPY docker/entrypoint-django.sh /entrypoint.sh
RUN sed -i 's/\r$//' /entrypoint.sh && chmod +x /entrypoint.sh \
    && useradd --create-home appuser && mkdir -p /app/backend/media && chown -R appuser /app
USER appuser
WORKDIR /app/backend
EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120"]
