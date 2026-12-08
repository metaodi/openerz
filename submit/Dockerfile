# Image for the submit service on fly.io (see submit/README.md).
# Build context is the repository root, the file list is in submit/Dockerfile.dockerignore:
#   docker build -f submit/Dockerfile .

FROM python:3.12-slim

RUN pip install --no-cache-dir "uv>=0.9,<1"

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PORT=8080

WORKDIR /app

# dependencies first (cached as long as the lock file does not change)
COPY pyproject.toml uv.lock setup.py ./
RUN uv sync --locked --no-dev --extra submit --no-install-project

COPY openerzpy ./openerzpy
COPY config/waste_types.yml ./config/waste_types.yml
COPY config/holidays.yml ./config/holidays.yml
COPY config/regions ./config/regions
COPY research/gemeinden.csv ./research/gemeinden.csv
COPY submit ./submit
RUN uv sync --locked --no-dev --extra submit

EXPOSE 8080
USER nobody
CMD ["/app/.venv/bin/gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "4", \
     "--timeout", "60", "--access-logfile", "-", "submit.app:create_app()"]
