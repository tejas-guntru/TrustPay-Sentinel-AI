"""Per-process sliding windows for direct clients. Never trust forwarded headers."""
from collections import deque
from math import ceil
from threading import Lock
from time import monotonic

from starlette.exceptions import HTTPException
from starlette.requests import Request

from .exception_handlers import handle


class Throttle:
    def __init__(self, app, settings):
        self.app = app
        self.settings = settings
        self.windows = {}
        self.lock = Lock()

    def check(self, host, group, limit):
        with self.lock:
            now = monotonic()
            key = (host, group)
            if key not in self.windows and len(self.windows) >= 4096:
                self.windows = {k:q for k,q in self.windows.items() if q[-1] > now - 60}
                if len(self.windows) >= 4096:
                    return 60
            q = self.windows.setdefault(key, deque())
            while q and q[0] <= now - 60:
                q.popleft()
            if len(q) >= limit:
                return max(1, ceil(q[0] + 60 - now))
            q.append(now)
            return 0

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            path = scope["path"].rstrip("/")
            group = None
            if path == "/api/lab/login":
                group, limit = "login", self.settings.login_per_minute
            elif path in ("/api/analyze", "/api/lab/analyze"):
                group, limit = "analysis", self.settings.analysis_per_minute
            elif path.startswith("/api/lab/"):
                group, limit = "lab", self.settings.lab_per_minute
            if group:
                wait = self.check((scope.get("client") or ("unknown",))[0], group, limit)
                if wait:
                    response = await handle(Request(scope, receive), HTTPException(
                        429, headers={"Retry-After":str(wait)}))
                    return await response(scope, receive, send)
        await self.app(scope, receive, send)
