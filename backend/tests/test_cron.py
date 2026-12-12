"""GET /api/cron/refresh: the daily refresh trigger for Vercel cron (no database or network: refresh is stubbed)."""
from fastapi.testclient import TestClient

from app.config import get_settings
from app.ingestion.base import Fetcher
from app.main import create_app
from app.services import scheduler


def _client(monkeypatch, secret):
    if secret is None:
        monkeypatch.delenv("CRON_SECRET", raising=False)
        monkeypatch.delenv("FOODACCESS_CRON_SECRET", raising=False)
    else:
        monkeypatch.setenv("CRON_SECRET", secret)
    get_settings.cache_clear()
    calls = []
    monkeypatch.setattr(scheduler, "refresh_now", lambda: calls.append(1) or {"sources": 3})
    return TestClient(create_app()), calls  # no `with`: the lifespan (background scheduler) is not started


def test_cron_refresh_runs_with_the_secret(monkeypatch):
    client, calls = _client(monkeypatch, "s3cret-value")
    r = client.get("/api/cron/refresh", headers={"Authorization": "Bearer s3cret-value"})
    assert r.status_code == 200 and r.json() == {"sources": 3} and calls == [1]
    get_settings.cache_clear()


def test_cron_refresh_refuses_a_missing_or_wrong_secret(monkeypatch):
    client, calls = _client(monkeypatch, "s3cret-value")
    assert client.get("/api/cron/refresh").status_code == 401
    assert client.get("/api/cron/refresh", headers={"Authorization": "Bearer nope"}).status_code == 401
    assert calls == []
    get_settings.cache_clear()


def test_cron_refresh_does_not_exist_without_a_secret(monkeypatch):
    client, calls = _client(monkeypatch, None)
    assert client.get("/api/cron/refresh", headers={"Authorization": "Bearer "}).status_code == 404
    assert calls == []
    get_settings.cache_clear()


def test_fetch_cache_can_live_outside_the_code_folder(monkeypatch, tmp_path):
    monkeypatch.setenv("FOODACCESS_CACHE_DIR", str(tmp_path / "http"))
    get_settings.cache_clear()
    assert Fetcher().cache_dir == tmp_path / "http"
    monkeypatch.delenv("FOODACCESS_CACHE_DIR")
    get_settings.cache_clear()
    assert Fetcher().cache_dir == get_settings().data_dir / "cache" / "http"
    get_settings.cache_clear()
