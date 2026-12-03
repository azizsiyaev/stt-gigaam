# Security and privacy

- No audio/transcript persistence or content logging by default.
- Constant-time API-key comparison; keys belong in secret stores, never images or browser bundles.
- Shell-free FFmpeg invocation with timeouts and temporary-file cleanup.
- Upload byte and decoded-duration limits; stream duration, idle, and concurrency limits.
- Explicit CORS origins and configurable trusted hosts.
- Model inference does not call cloud services. Initial artifact preparation may use Hugging Face.
- Pin and review `trust_remote_code`; vendor the audited code for high-assurance deployments.
- Terminate TLS at a hardened reverse proxy and restrict metrics/admin dashboards by network policy.

Run dependency, secret, and container scanners in CI. SonarQube complements rather than replaces runtime and dependency testing.
