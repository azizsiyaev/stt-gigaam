from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from stt.api.dependencies import require_api_key

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def liveness() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
async def readiness(request: Request) -> dict[str, object]:
    health = request.app.state.engine.get_health_status()
    if not health.get("healthy"):
        raise HTTPException(status_code=503, detail="model is not ready")
    return {"status": "ready", **health}


@router.get("/v1/status", dependencies=[Depends(require_api_key)])
async def status(request: Request) -> dict[str, object]:
    return {
        **request.app.state.engine.get_health_status(),
        "active_streams": request.app.state.sessions.active_count,
        "max_concurrent_streams": request.app.state.settings.max_concurrent_streams,
    }
