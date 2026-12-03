# Testing

Fast tests use the same API/session/audio layers with a deterministic mock engine. They cover configuration, PCM packet boundaries, stateful resampling, VAD transitions, auth, REST schemas, and the WebSocket lifecycle. Expensive tests are marked `integration`, `gpu`, or `slow` and must never be reported as passed when skipped.

Run `make coverage`; the configured targets are 85% line and 75% branch coverage. Frontend tests use Vitest. Real inference tests require the pinned model cache. Browser microphone E2E should use Chromium fake-media flags and a controlled WAV fixture in an environment allowed to launch a browser.
