"""中间件：CORS、日志、限流"""
import time
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件"""

    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        elapsed = time.time() - start

        logger.info(
            f"{request.method} {request.url.path} "
            f"-> {response.status_code} ({elapsed:.3f}s)"
        )
        return response
