from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.utils.errors import AppError, error_response

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


class OriginCheckMiddleware:
    """Cross-site request forgery protection for the session cookie.

    Requests that change state must carry an Origin header that is allowlisted or is this
    server itself (for the Swagger page). Browsers set the header and pages cannot forge it.
    """

    def __init__(self, app: ASGIApp, allowed_origins: list[str]):
        self.app = app
        self.allowed = set(allowed_origins)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] not in SAFE_METHODS:
            headers = Headers(scope=scope)
            origin = headers.get("origin", "")
            same_host = bool(origin) and urlsplit(origin).netloc == headers.get("host")
            if origin not in self.allowed and not same_host:
                response = error_response(
                    AppError(403, "ORIGIN_NOT_ALLOWED", "This request came from an unknown website.")
                )
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)
