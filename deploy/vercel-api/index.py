"""Vercel entrypoint for the Lantern API (see deploy/vercel-api/README.md): the FastAPI app from backend/app/main.py."""
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent / "backend"
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)

from app.main import app as _app  # noqa: E402
from app.proxy import ClientFromForwardedFor  # noqa: E402

app = ClientFromForwardedFor(_app)
