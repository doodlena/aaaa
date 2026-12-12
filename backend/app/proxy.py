"""ASGI wrapper for hosts without uvicorn --proxy-headers (Vercel): take the visitor's IP from X-Forwarded-For.

The web app proxies /api to the API, so without this every request would carry the proxy's address and the per-client
rate limits (sign-in, reports, AI search) would be shared by every visitor. Same behaviour as Render's
`uvicorn --proxy-headers --forwarded-allow-ips='*'`: the first address in X-Forwarded-For is the client.
"""


class ClientFromForwardedFor:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            for name, value in scope.get("headers") or []:
                if name == b"x-forwarded-for":
                    first = value.decode("latin-1").split(",")[0].strip()
                    if first:
                        port = scope["client"][1] if scope.get("client") else 0
                        scope = {**scope, "client": (first, port)}
                    break
        await self.inner(scope, receive, send)
