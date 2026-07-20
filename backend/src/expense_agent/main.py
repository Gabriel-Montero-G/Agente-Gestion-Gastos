from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from expense_agent.api.middleware import LocalSecurityMiddleware, configure_logging
from expense_agent.api.resources import router as resources_router
from expense_agent.api.routes import router
from expense_agent.config import AppSettings
from expense_agent.infrastructure.db import Database
from expense_agent.paths import ensure_data_dirs


def create_app(settings: AppSettings | None = None) -> FastAPI:
    resolved = settings or AppSettings()
    ensure_data_dirs(resolved.data_dir)
    db = Database(resolved.database_url or "")
    db.initialize()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        db.engine.dispose()

    app = FastAPI(title=resolved.app_name, version=resolved.version, lifespan=lifespan)
    app.state.settings = resolved
    app.state.database = db
    app.add_middleware(LocalSecurityMiddleware, logger=configure_logging(resolved.data_dir))
    app.include_router(router)
    app.include_router(resources_router)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        code = exc.detail if isinstance(exc.detail, str) and exc.detail.isupper() else "HTTP_ERROR"
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": code, "message": str(exc.detail), "details": None, "request_id": getattr(request.state, "request_id", None)},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {"type": error["type"], "loc": error["loc"], "msg": error["msg"]}
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "code": "REQUEST_INVALID",
                "message": "La solicitud no es válida.",
                "details": details,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    frontend = Path(__file__).parents[3] / "frontend" / "dist"
    assets = frontend / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str) -> FileResponse:
            candidate = frontend / path
            return FileResponse(candidate if candidate.is_file() else frontend / "index.html")

    return app
