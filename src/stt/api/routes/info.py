from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Request

router = APIRouter(prefix="/v1", tags=["service"])


@router.get("/info")
async def info(request: Request) -> dict[str, object]:
    settings = request.app.state.settings
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "model": asdict(request.app.state.engine.get_model_info()),
    }


@router.get("/models")
async def models(request: Request) -> dict[str, object]:
    return {"data": [asdict(request.app.state.engine.get_model_info())]}


@router.get("/languages")
async def languages() -> dict[str, object]:
    return {
        "data": [
            {"code": "auto", "name": "Automatic"},
            {"code": "ru", "name": "Русский"},
            {"code": "uz", "name": "O\u02bbzbekcha"},
        ]
    }
