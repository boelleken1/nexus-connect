import time
from collections import defaultdict, deque

from fastapi import Request
from starlette.responses import JSONResponse


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit: int, window: float = 60.0) -> bool:
        now = time.monotonic()
        q = self.hits[key]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        if len(self.hits) > 20000:
            for k in [k for k, v in self.hits.items() if not v]:
                del self.hits[k]
        return True

    def clear(self) -> None:
        self.hits.clear()


PAGE_CSP = (
    "default-src 'self'; script-src 'self' https://accounts.google.com/gsi/client; "
    "style-src 'self' 'unsafe-inline' https://accounts.google.com/gsi/style; "
    "img-src 'self' data: https://*.googleusercontent.com; "
    "connect-src 'self' ws: wss: https://accounts.google.com; "
    "frame-src https://accounts.google.com; form-action 'self'; "
    "frame-ancestors 'none'; base-uri 'self'"
)

LOGIN_PATHS = (
    "/api/auth/login",
    "/api/agent/login",
    "/api/auth/sso/login",
    "/api/auth/sso/nonce",
    "/api/auth/register",
    "/api/auth/verify-email",
    "/api/auth/resend-code",
    "/api/setup",
)

limiter = SlidingWindowLimiter()


class RateLimitMiddleware:
    def __init__(self, app, general: int, login: int) -> None:
        self.app = app
        self.general = general
        self.login = login

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"].startswith("/health"):
            await self.app(scope, receive, send)
            return
        ip = scope["client"][0] if scope.get("client") else "unknown"
        path = scope["path"]
        if path in LOGIN_PATHS or path.startswith("/api/auth/oauth/"):
            bucket, limit = "login", self.login
        else:
            bucket, limit = "api", self.general
        if not limiter.allow(f"{bucket}:{ip}", limit):
            response = JSONResponse(
                {"detail": "Too many requests. Try again shortly."},
                status_code=429,
                headers={"Retry-After": "60"},
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    elif "text/html" in response.headers.get("content-type", ""):
        response.headers["Content-Security-Policy"] = PAGE_CSP
    return response
