from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.dependencies import AppServices, build_services
from app.routes import router

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"


def create_app(services: AppServices | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        should_close = services is None
        active_services = services or build_services()
        app.state.services = active_services
        app.state.templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
        yield
        if should_close:
            active_services.close()

    application = FastAPI(title="PulseSearch", lifespan=lifespan)
    application.include_router(router)
    application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    return application


app = create_app()

