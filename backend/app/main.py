from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api.routes_analysis import router as analysis_router
from backend.app.api.routes_datasets import router as datasets_router
from backend.app.api.routes_evaluation import router as evaluation_router
from backend.app.api.routes_experiments import router as experiments_router
from backend.app.api.routes_health import router as health_router
from backend.app.api.routes_models import router as models_router
from backend.app.api.routes_prompts import router as prompts_router
from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger, setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    log = get_logger("app")
    log.info("Starting %s (%s)", s.app_name, s.app_env)
    yield
    log.info("Shutdown %s", s.app_name)


def create_app() -> FastAPI:
    s = get_settings()
    setup_logging(s.log_level)
    log = get_logger("app")
    app = FastAPI(title=s.app_name, version="0.2.0", description="AIML-141 Prompt Sensitivity Platform", lifespan=lifespan)

    app.include_router(health_router, prefix="/api")
    app.include_router(datasets_router, prefix="/api")
    app.include_router(models_router, prefix="/api")
    app.include_router(prompts_router, prefix="/api")
    app.include_router(experiments_router, prefix="/api")
    app.include_router(evaluation_router, prefix="/api")
    app.include_router(analysis_router, prefix="/api")

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        log.exception("Unhandled %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    fe = s.frontend_dir
    if fe.exists():
        if (fe / "css").exists() or (fe / "js").exists() or (fe / "assets").exists():
            app.mount("/static", StaticFiles(directory=str(fe)), name="static")

        @app.get("/", include_in_schema=False)
        async def index():
            idx = fe / "index.html"
            if idx.exists():
                return FileResponse(str(idx))
            return JSONResponse({"detail": "index.html missing"}, status_code=404)
    return app


app = create_app()
