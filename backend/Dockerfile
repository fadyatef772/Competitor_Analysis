# =============================================================================
# Competitor Intelligence API — Production Dockerfile
#
# Base: python:3.12-slim-bookworm (Debian 12 / glibc)
#
# Why Debian-slim and not Alpine:
#   - Playwright Chromium binaries link against glibc.  Alpine uses musl libc,
#     so Chromium will not run on Alpine even when installed.
#   - The PyPI ``playwright`` package has no musl wheel.
#   - ``opencv-python-headless`` and ``numpy`` ship glibc-only wheels.
#
# Multi-stage layout:
#   - builder : installs Python deps with --user prefix and downloads NLTK lexicon
#   - runtime : installs only Chromium's runtime system libs + Chromium binary,
#               then copies the prepared --user tree from builder.
#
# This keeps build tools (gcc/g++) out of the final image while still
# producing a complete runtime with Chromium and all native wheels.
# =============================================================================

# ── Stage 1: builder ─────────────────────────────────────────────────────────
FROM python:3.12-slim-bookworm AS builder

WORKDIR /build

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Compilers for any source builds (most wheels are binary but keep these in
# the builder stage as a safety net — they are NOT carried into runtime).
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        g++ \
        libffi-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install full requirements.txt — playwright, opencv, numpy all included now
# that we're on glibc.
RUN pip install --upgrade pip setuptools \
 && pip install --user --no-cache-dir --prefer-binary -r requirements.txt

# Pre-download NLTK VADER lexicon so it's baked into the image and the app
# does not depend on internet access at startup.
RUN python -c "import nltk; nltk.download('vader_lexicon', download_dir='/root/nltk_data')"


# ── Stage 2: runtime ────────────────────────────────────────────────────────
FROM python:3.12-slim-bookworm AS runtime

WORKDIR /app

ENV PATH=/root/.local/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NLTK_DATA=/root/nltk_data \
    PLAYWRIGHT_BROWSERS_PATH=/root/.cache/ms-playwright

# Runtime system libraries required by headless Chromium + curl for the
# Railway healthcheck.  This list is deliberately explicit (not
# ``playwright install --with-deps``) so Docker layer caching is stable
# even when the playwright version bumps.
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        fonts-liberation \
        fonts-noto-color-emoji \
        libasound2 \
        libatk-bridge2.0-0 \
        libatk1.0-0 \
        libatspi2.0-0 \
        libcairo2 \
        libcups2 \
        libdbus-1-3 \
        libdrm2 \
        libgbm1 \
        libglib2.0-0 \
        libnspr4 \
        libnss3 \
        libpango-1.0-0 \
        libx11-6 \
        libxcb1 \
        libxcomposite1 \
        libxdamage1 \
        libxext6 \
        libxfixes3 \
        libxkbcommon0 \
        libxrandr2 \
        wget \
        xdg-utils \
    && rm -rf /var/lib/apt/lists/*

# Copy the prepared --user Python tree (includes playwright SDK) and the
# pre-downloaded NLTK lexicon from the builder.
COPY --from=builder /root/.local /root/.local
COPY --from=builder /root/nltk_data /root/nltk_data

# Download the Chromium browser binary into the image.  This runs inside
# the runtime stage so the binary lives alongside the runtime libs.
# Pinning to chromium only keeps the image down vs ``all``.
RUN python -m playwright install chromium

# Copy the FastAPI application source.
COPY app ./app

# Railway provides PORT at runtime; default to 8000 for local docker-compose.
EXPOSE 8000

# Healthcheck — matches railway.json's /health endpoint.
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fsS http://localhost:${PORT:-8000}/health || exit 1

CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'
