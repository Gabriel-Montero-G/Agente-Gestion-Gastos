import json
import logging
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint


def configure_logging(data_dir: Path) -> logging.Logger:
    logger = logging.getLogger("expense_agent.requests")
    logger.setLevel(logging.INFO)
    log_path = data_dir / "logs" / "app.jsonl"
    if not any(
        isinstance(handler, RotatingFileHandler)
        and Path(handler.baseFilename) == log_path.resolve()
        for handler in logger.handlers
    ):
        handler = RotatingFileHandler(log_path, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    logger.propagate = False
    return logger


def _error(status_code: int, code: str, request_id: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"code": code, "message": code, "details": None, "request_id": request_id},
        headers={"x-request-id": request_id},
    )


class LocalSecurityMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, logger: logging.Logger) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self.logger = logger

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        started = time.perf_counter()
        request_id = request.headers.get("x-request-id") or str(uuid4())
        request.state.request_id = request_id
        host = request.headers.get("host", "").split(":", 1)[0].casefold()
        if host not in {"127.0.0.1", "localhost", "testserver", "[::1]"}:
            response: Response = _error(400, "HOST_NOT_ALLOWED", request_id)
        else:
            origin = request.headers.get("origin")
            parsed_origin = urlparse(origin) if origin else None
            hostname = parsed_origin.hostname if parsed_origin else None
            origin_host = hostname.casefold() if hostname else None
            if origin_host and origin_host not in {"127.0.0.1", "localhost", "::1"}:
                response = _error(403, "ORIGIN_NOT_ALLOWED", request_id)
            else:
                response = await call_next(request)
        response.headers["x-request-id"] = request_id
        response.headers["x-content-type-options"] = "nosniff"
        response.headers["x-frame-options"] = "DENY"
        response.headers["referrer-policy"] = "no-referrer"
        response.headers["content-security-policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'"
        )
        self.logger.info(
            json.dumps(
                {
                    "timestamp": time.time(),
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round((time.perf_counter() - started) * 1000),
                },
                separators=(",", ":"),
            )
        )
        return response
