# ── Stage 1: builder ─────────────────────────────────────────────────────────
FROM python:3.12-alpine AS builder

WORKDIR /build

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apk add --no-cache \
        gcc \
        musl-dev \
        libffi-dev

COPY requirements.txt .

# opencv-python-headless and numpy have no musl/Alpine wheels and are unused
RUN pip install --upgrade pip setuptools && \
    grep -v -E "^opencv|^numpy" requirements.txt > requirements-docker.txt && \
    pip install --user --no-cache-dir --prefer-binary -r requirements-docker.txt

# Pre-download NLTK lexicon so it's baked into the image
RUN python -c "import nltk; nltk.download('vader_lexicon', download_dir='/root/nltk_data')"

# ── Stage 2: runtime ────────────────────────────────────────────────────────
FROM python:3.12-alpine

WORKDIR /app

ENV PATH=/root/.local/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NLTK_DATA=/root/nltk_data

RUN apk add --no-cache curl

# Copy installed packages and NLTK data from builder
COPY --from=builder /root/.local /root/.local
COPY --from=builder /root/nltk_data /root/nltk_data

# Copy application
COPY app ./app

# Railway provides PORT env var at runtime
EXPOSE 8000

# Healthcheck for Railway
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -fsS http://localhost:${PORT:-8000}/health || exit 1

CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'
