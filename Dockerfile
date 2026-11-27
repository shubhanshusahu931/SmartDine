# ==============================================================================
# SmartDine Backend - Production Multi-Stage Dockerfile
# ==============================================================================

# Stage 1: Build & Dependency Resolution
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libmariadb-dev \
    pkg-config \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Minimal Runtime Image
FROM python:3.11-slim AS runner

# Create non-root user for security best practices
RUN groupadd -g 1001 smartdine && \
    useradd -u 1001 -g smartdine -m -s /bin/bash smartdine

WORKDIR /app

# Install minimal runtime shared libraries for mysqlclient and Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmariadb3 \
    libjpeg62-turbo \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from builder stage
COPY --from=builder /install /usr/local

# Copy application backend source
COPY backend/app ./app
COPY backend/seed.py ./seed.py
COPY backend/alembic ./alembic
COPY backend/alembic.ini ./alembic.ini

# Copy frontend static assets for unified hosting
COPY frontend ../frontend

# Create and set permissions for upload and qr storage
RUN mkdir -p uploads/menu generated_qr && \
    chown -R smartdine:smartdine /app /app/uploads /app/generated_qr

USER smartdine

# Environment defaults
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000 \
    ENVIRONMENT=production

EXPOSE 8000

# Container Healthcheck
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Production WSGI/ASGI Command
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--proxy-headers"]
