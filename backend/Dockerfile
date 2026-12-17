# ─────────────────────────────────────────────────────────────
# BDM-1301 — Backend Dockerfile
# Build context: project root (set in docker-compose.yml)
# ─────────────────────────────────────────────────────────────
FROM python:3.12-slim AS base

RUN apt-get update && apt-get install -y --no-install-recommends \
        unixodbc \
        unixodbc-dev \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies (layer-cached)
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY backend/app ./app

# database/ and etl/ are bind-mounted at runtime (see docker-compose.yml)
# so they are NOT baked into the image; this keeps the image small and
# allows seed/ETL updates without a rebuild.

RUN addgroup --system bdm && adduser --system --ingroup bdm bdm
USER bdm

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]