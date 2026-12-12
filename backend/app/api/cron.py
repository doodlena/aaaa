"""Scheduled jobs called by the host's scheduler (Vercel cron, see deploy/vercel-api/vercel.json).

Serverless hosts cannot keep the built-in background scheduler (app/services/scheduler.py) alive, so the daily refresh
is triggered from outside instead. The route exists only when a cron secret is configured, and only a caller with that
secret can run it.
"""
import hmac

from fastapi import APIRouter, Header, HTTPException

from app.config import get_settings

router = APIRouter(prefix="/api/cron", include_in_schema=False)


@router.get("/refresh")
def cron_refresh(authorization: str | None = Header(default=None)):
    secret = get_settings().cron_secret
    if not secret:
        raise HTTPException(404, "Not Found")
    if not hmac.compare_digest((authorization or "").encode(), f"Bearer {secret}".encode()):
        raise HTTPException(401, "Unauthorized")
    from app.services import scheduler

    return scheduler.refresh_now()
