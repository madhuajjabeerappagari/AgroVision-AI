"""FastAPI application entrypoint for AgroVision AI."""

from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

# Allow running `python backend/app/main.py` directly from any working directory
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.config import settings
from backend.app.database import Base, SessionLocal, engine
from backend.app.routers import admin, advisory, dashboard, detect, diseases, health, treatments
from backend.app.seed_data import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create database tables and seed verified agricultural knowledge on startup."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="AgroVision AI API",
    description=(
        "Smart Plant Disease Detection and Agricultural Advisory System powered by "
        "MobileNetV2, Grad-CAM, OpenCV, and verified extension agronomy data."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

_cors_origins = settings.cors_origins_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials="*" not in _cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount uploaded leaf photographs and Grad-CAM overlays
app.mount(
    "/media/uploads",
    StaticFiles(directory=str(settings.upload_dir_resolved)),
    name="uploads",
)
app.mount(
    "/media/gradcam",
    StaticFiles(directory=str(settings.gradcam_dir_resolved)),
    name="gradcam",
)

app.include_router(health.router)
app.include_router(detect.router)
app.include_router(diseases.router)
app.include_router(treatments.router)
app.include_router(dashboard.router)
app.include_router(admin.router)
app.include_router(advisory.router)


_FRONTEND_DIST = _PROJECT_ROOT / "frontend" / "dist"
if settings.SERVE_FRONTEND and (_FRONTEND_DIST / "assets").exists():
    app.mount(
        "/assets",
        StaticFiles(directory=str(_FRONTEND_DIST / "assets")),
        name="frontend-assets",
    )


@app.get("/")
def root():
    if settings.SERVE_FRONTEND and (_FRONTEND_DIST / "index.html").exists():
        return FileResponse(_FRONTEND_DIST / "index.html")
    return {
        "application": settings.APP_NAME,
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/{full_path:path}")
def spa_fallback(full_path: str):
    if full_path in ("api", "media", "docs", "redoc", "openapi.json") or full_path.startswith(
        ("api/", "media/", "docs/", "redoc/", "openapi.json")
    ):
        raise HTTPException(status_code=404, detail="Not found")
    if settings.SERVE_FRONTEND and (_FRONTEND_DIST / "index.html").exists():
        candidate = _FRONTEND_DIST / full_path
        if candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_FRONTEND_DIST / "index.html")
    raise HTTPException(status_code=404, detail="Not found")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        reload_dirs=[str(_PROJECT_ROOT / "backend"), str(_PROJECT_ROOT / "ml")],
    )
