from __future__ import annotations


def test_health_and_model_info(client) -> None:
    assert client.get("/health/live").json() == {"status": "ok"}
    assert client.get("/health/ready").status_code == 200
    response = client.get("/v1/info")
    assert response.status_code == 200
    assert response.json()["model"]["backend"] == "mock"


def test_languages_contract(client) -> None:
    assert [item["code"] for item in client.get("/v1/languages").json()["data"]] == [
        "auto",
        "ru",
        "uz",
    ]


def test_models_and_authorized_status(client) -> None:
    assert client.get("/v1/models").json()["data"][0]["model_id"] == "mock"
    status = client.get("/v1/status")
    assert status.status_code == 200
    assert status.json()["active_streams"] == 0


def test_file_transcription(client, wav_bytes) -> None:
    response = client.post(
        "/v1/audio/transcriptions",
        files={"file": ("sample.wav", wav_bytes, "audio/wav")},
        data={"language": "uz", "response_format": "verbose_json"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["text"] == "sinov transkripsiyasi"
    assert body["language"] == "uz"
    assert body["real_time_factor"] >= 0


def test_empty_file_is_structured_error(client) -> None:
    response = client.post(
        "/v1/audio/transcriptions",
        files={"file": ("empty.wav", b"", "audio/wav")},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_audio"


def test_plain_text_file_response(client, wav_bytes) -> None:
    response = client.post(
        "/v1/audio/transcriptions",
        files={"file": ("sample.wav", wav_bytes, "audio/wav")},
        data={"language": "ru", "response_format": "text"},
    )
    assert response.status_code == 200
    assert response.text == "тестовая расшифровка"


def test_metrics_are_prometheus_compatible(client) -> None:
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "stt_model_loaded" in response.text
