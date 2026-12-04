# ═══════════════════════════════════════
# Detex Backend — Multi-stage Docker Build
# ═══════════════════════════════════════

# Stage 1: Builder
FROM python:3.13-slim AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

COPY backend/requirements/base.txt requirements/base.txt
COPY backend/requirements/prod.txt requirements/prod.txt

RUN pip install --no-cache-dir --prefix=/install -r requirements/prod.txt

# Stage 2: Runtime
FROM python:3.13-slim AS runtime

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r detex && useradd -r -g detex -d /app -s /sbin/nologin detex

COPY --from=builder /install /usr/local

WORKDIR /app

COPY backend/ .

RUN python -m compileall . 2>/dev/null || true

RUN mkdir -p /app/staticfiles /app/media && \
    chown -R detex:detex /app

USER detex

EXPOSE 8000

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4 --threads 2 --worker-class gthread --timeout 120"]
