# REST API

`POST /v1/audio/transcriptions` accepts multipart `file`, `language=auto|ru|uz`, `response_format=json|text|verbose_json`, `timestamps`, and `normalize_text`. Unsupported or malformed audio returns a structured 422 response. Size and duration are independently bounded.

On PyTorch, files longer than 30 seconds use GigaAM's long-form transcription with speech detection. When requested, word timestamps refer to the original file. `MAX_AUDIO_DURATION_SECONDS` sets the upload duration limit.

When `API_KEY_ENABLED=true`, protected REST calls require `X-API-Key`. Liveness/readiness and public model metadata remain available for platform probes; isolate them at the reverse proxy if deployment policy requires it.

The response reports server-side processing time and `RTF = processing_time / audio_duration`. It does not claim network or browser latency.

OpenAI-style multipart parameter names are supported. This is compatibility at the request surface, not a promise that every OpenAI response extension exists.
