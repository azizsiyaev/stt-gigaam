# syntax=docker/dockerfile:1.7
FROM ghcr.io/astral-sh/uv:0.7.8 AS uv
FROM python:3.12.10-slim-bookworm AS builder
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --extra gigaam --extra onnx-cpu --no-install-project \
    && uv pip install --python /app/.venv/bin/python torch==2.7.0 torchaudio==2.7.0 --index-url https://download.pytorch.org/whl/cpu
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable --extra gigaam --extra onnx-cpu --inexact

FROM python:3.12.10-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl tini && rm -rf /var/lib/apt/lists/* \
    && groupadd --system stt && useradd --system --gid stt --home /app stt
WORKDIR /app
COPY --from=builder --chown=stt:stt /app/.venv /app/.venv
COPY --chown=stt:stt configs ./configs
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 MODEL_CACHE_DIR=/models DEVICE=cpu INFERENCE_BACKEND=pytorch_cpu MODEL_PRECISION=fp32
ENV HF_HOME=/models/huggingface
RUN mkdir -p /models && chown stt:stt /models
USER stt
RUN python -c 'from stt.main import app'
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10m --retries=3 CMD curl -fsS http://localhost:8000/health/ready || exit 1
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["uvicorn", "stt.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
