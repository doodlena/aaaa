"""The Vercel entrypoint wraps the app so per-visitor limits use X-Forwarded-For (no database needed)."""
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.proxy import ClientFromForwardedFor


def _client():
    inner = FastAPI()

    @inner.get("/ip")
    def ip(request: Request):
        return request.client.host if request.client else None

    return TestClient(ClientFromForwardedFor(inner))


def test_first_forwarded_address_becomes_the_client():
    assert _client().get("/ip", headers={"X-Forwarded-For": "203.0.113.7, 10.0.0.1"}).json() == "203.0.113.7"


def test_without_the_header_the_socket_address_is_kept():
    assert _client().get("/ip").json() == "testclient"
