# ═══════════════════════════════════════
# Detex ML Detection Service — Dockerfile
# ═══════════════════════════════════════

FROM python:3.13-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download spaCy model
RUN python -m spacy download xx_sent_ud_sm 2>/dev/null || true

COPY . .

ENV PYTHONUNBUFFERED=1 \
    DEVICE=cpu \
    PORT=8001

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "1"]
