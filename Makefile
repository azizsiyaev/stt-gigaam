.PHONY: install download-model export-onnx quantize validate-model run-cpu run-gpu run-metal docker-cpu docker-gpu test test-unit test-integration test-e2e test-gpu benchmark-accuracy benchmark-concurrency lint format typecheck coverage monitoring sonarqube sonar-scan security-scan clean frontend

install:
	uv sync --extra test
	cd frontend && npm ci

download-model:
	uv run --extra gigaam --extra torch python scripts/download_model.py

export-onnx:
	uv run --extra gigaam --extra torch --extra onnx-cpu python scripts/export_onnx.py --streaming

quantize:
	uv run --extra onnx-cpu python scripts/quantize_model.py models/onnx models/onnx-int8

validate-model:
	uv run --extra gigaam --extra torch python scripts/validate_model.py

run-cpu:
	DEVICE=cpu INFERENCE_BACKEND=pytorch_cpu MODEL_PRECISION=fp32 uv run --extra gigaam --extra torch stt-server

run-gpu:
	DEVICE=cuda INFERENCE_BACKEND=pytorch_cuda MODEL_PRECISION=fp16 uv run --extra gigaam --extra torch stt-server

run-metal:
	HOST=127.0.0.1 DEVICE=mps INFERENCE_BACKEND=pytorch_mps MODEL_PRECISION=fp32 \
		HF_HOME="$${HF_HOME:-$$(pwd)/models/huggingface}" \
		uv run --frozen --extra gigaam --extra torch stt-server

docker-cpu:
	docker compose -f docker-compose.cpu.yml up -d --build

docker-gpu:
	docker compose -f docker-compose.gpu.yml up -d --build

test: test-unit

test-unit:
	uv run pytest tests/unit tests/contract

test-integration:
	uv run --extra gigaam --extra torch pytest -m integration tests/integration

test-e2e:
	cd frontend && npm test

test-gpu:
	uv run --extra gigaam --extra torch pytest -m gpu

benchmark-accuracy:
	uv run python benchmarks/accuracy/run.py $(MANIFEST)

benchmark-concurrency:
	uv run python benchmarks/concurrency/client.py $(AUDIO) --clients $${CLIENTS:-10}

lint:
	uv run ruff check .
	cd frontend && npm run lint

format:
	uv run ruff format .

typecheck:
	uv run mypy src/stt
	cd frontend && npm run typecheck

coverage:
	uv run pytest tests/unit tests/contract --cov=stt --cov-report=term-missing --cov-report=xml

frontend:
	cd frontend && npm run dev

monitoring:
	docker compose -f docker-compose.monitoring.yml up -d

sonarqube:
	docker compose -f docker-compose.sonarqube.yml up -d

sonar-scan:
	docker run --rm -e SONAR_HOST_URL -e SONAR_TOKEN -v "$$(pwd):/usr/src" sonarsource/sonar-scanner-cli:11

security-scan:
	uv export --frozen --no-dev > /tmp/stt-requirements.txt
	uvx pip-audit -r /tmp/stt-requirements.txt

clean:
	find . -type d -name __pycache__ -prune -exec rm -r {} +
	find . -type d -name .pytest_cache -prune -exec rm -r {} +
