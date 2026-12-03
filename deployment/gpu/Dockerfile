# syntax=docker/dockerfile:1.7
FROM ghcr.io/astral-sh/uv:0.7.8 AS uv
FROM nvidia/cuda:12.6.3-cudnn-runtime-ubuntu22.04
COPY --from=uv /uv /usr/local/bin/uv
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends python3.11 python3.11-venv ffmpeg curl tini ca-certificates \
    && rm -rf /var/lib/apt/lists/* && groupadd --system stt && useradd --system --gid stt --home /app stt
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable --extra gigaam --extra torch \
    && mkdir -p /models && chown -R stt:stt /app /models
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 MODEL_CACHE_DIR=/models DEVICE=cuda INFERENCE_BACKEND=pytorch_cuda MODEL_PRECISION=fp16
ENV HF_HOME=/models/huggingface
USER stt
RUN python -c 'from stt.main import app'
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10m --retries=3 CMD curl -fsS http://localhost:8000/health/ready || exit 1
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["uvicorn", "stt.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
