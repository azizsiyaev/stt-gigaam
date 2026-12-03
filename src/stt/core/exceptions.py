from __future__ import annotations


class STTError(Exception):
    """Base class for expected service failures."""

    code = "stt_error"
    status_code = 500

    def __init__(self, message: str, *, details: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ConfigurationError(STTError):
    code = "configuration_error"
    status_code = 500


class ModelNotReadyError(STTError):
    code = "model_not_ready"
    status_code = 503


class CapacityError(STTError):
    code = "capacity_exhausted"
    status_code = 429


class InvalidAudioError(STTError):
    code = "invalid_audio"
    status_code = 422


class ProtocolError(STTError):
    code = "protocol_error"
    status_code = 400


class AuthenticationError(STTError):
    code = "authentication_failed"
    status_code = 401
