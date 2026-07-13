# ── Clippy – Network as Code Assistant (headless API server) ──────────────────
# Runs clippy_server.py — no display required.
# Desktop GUI mode requires a host display; see README.md for X11/VNC options.

FROM python:3.12-slim

LABEL maintainer="Wade Gerencser"
LABEL description="Clippy – Network as Code Assistant API server"
LABEL org.opencontainers.image.source="https://github.com/wadegerencser/clippy-nac-assistant"

WORKDIR /app

# System deps for ncclient optional integration (install requirements-netconf.txt to use)
RUN apt-get update && apt-get install -y --no-install-recommends \
        libxml2-dev \
        libxslt1-dev \
        gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY clippy_server.py .
COPY config.example.yaml ./config.yaml

# Non-root user
RUN useradd -r -u 1001 clippy && chown clippy /app
USER clippy

# Expose the API port
EXPOSE 5151

# Override port or host via env without editing config.yaml
ENV CLIPPY_PORT=5151
ENV CLIPPY_HOST=0.0.0.0

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:5151/health')"]

CMD ["python", "clippy_server.py", "--config", "config.yaml"]
