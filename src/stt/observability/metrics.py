from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

ACTIVE_STREAMS = Gauge("stt_active_streams", "Currently active streaming sessions")
STREAMS_TOTAL = Counter("stt_streams_total", "Streaming sessions accepted")
STREAM_ERRORS = Counter("stt_stream_errors_total", "Streaming session errors", ["code"])
AUDIO_SECONDS = Counter("stt_audio_seconds_processed_total", "Audio seconds accepted", ["mode"])
INFERENCE_DURATION = Histogram(
    "stt_inference_duration_seconds",
    "Inference call duration",
    ["mode", "backend"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30, 60),
)
FIRST_PARTIAL = Histogram(
    "stt_first_partial_latency_seconds",
    "Time from stream start to first non-empty partial",
    buckets=(0.1, 0.25, 0.5, 0.8, 1, 2, 5),
)
FINALIZATION = Histogram(
    "stt_finalization_latency_seconds",
    "Explicit or endpoint finalization latency",
    buckets=(0.05, 0.1, 0.25, 0.5, 0.8, 1.2, 2, 5),
)
QUEUE_SIZE = Gauge("stt_queue_size", "Inference calls waiting for execution")
QUEUE_WAIT = Histogram("stt_queue_wait_seconds", "Time waiting for bounded inference execution")
MODEL_LOADED = Gauge("stt_model_loaded", "Whether the model is ready")
FILE_REQUESTS = Counter("stt_file_requests_total", "File transcription requests", ["status"])
FILE_DURATION = Histogram("stt_file_processing_duration_seconds", "File transcription duration")
REJECTED_SESSIONS = Counter(
    "stt_rejected_sessions_total", "Streaming sessions rejected", ["reason"]
)
DROPPED_PACKETS = Counter("stt_audio_packets_dropped_total", "Accepted audio packets dropped")
