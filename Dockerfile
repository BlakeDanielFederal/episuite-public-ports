FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv

# Runtime + RDKit shared-library dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libxrender1 \
        libxext6 \
        libsm6 \
        libgomp1 \
        curl \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.10.4 /uv /uvx /usr/local/bin/

# Non-root user
RUN useradd --create-home --shell /bin/bash app
WORKDIR /app

# Layer 1 — dependency lockfile (cache-friendly)
COPY --chown=app:app pyproject.toml uv.lock ./

# Layer 2 — install deps without project so the lockfile dictates resolution
RUN uv sync --locked --no-dev --no-install-project

# Layer 3 — application source
COPY --chown=app:app src/ ./src/
COPY --chown=app:app README.md ./

# Layer 4 — install the project itself
RUN uv sync --locked --no-dev

USER app
ENV PATH="/opt/venv/bin:$PATH"
EXPOSE 8003

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fsS http://localhost:8003/health || exit 1

CMD ["uvicorn", "episuite_ports.api:app", "--host", "0.0.0.0", "--port", "8003"]
