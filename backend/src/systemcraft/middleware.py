import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from systemcraft.logging import request_id_ctx

logger = logging.getLogger("systemcraft.request")


def _valid(rid: str) -> bool:
    return 0 < len(rid) <= 64 and rid.replace("-", "").isalnum()


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        incoming = request.headers.get("X-Request-ID", "")
        rid = incoming if _valid(incoming) else uuid.uuid4().hex
        request.state.request_id = rid
        token = request_id_ctx.set(rid)
        start = time.perf_counter()
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = rid
            ms = (time.perf_counter() - start) * 1000
            logger.info(
                "%s %s -> %s (%.1f ms)",
                request.method,
                request.url.path,
                response.status_code,
                ms,
            )
            return response
        finally:
            request_id_ctx.reset(token)
