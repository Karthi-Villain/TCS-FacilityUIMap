"""FastAPI entrypoint for AP Community 360 Facility Map API & static SPA."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.routers import facilities, geo

settings = get_settings()
base = settings.normalized_base_path

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    docs_url=f"{base}/api/docs",
    openapi_url=f"{base}/api/openapi.json",
)

app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Accept", "Content-Type", "Authorization"],
)

app.include_router(facilities.router, prefix=base)
app.include_router(geo.router, prefix=base)

# Serve built React Vite dist/ as static files on the same port
if settings.serve_frontend and settings.frontend_dist_dir.exists():
    dist_dir = settings.frontend_dist_dir.resolve()
    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount(f"{base}/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    index_file = dist_dir / "index.html"

    @app.get(f"{base}/", include_in_schema=False)
    def serve_spa_root() -> FileResponse:
        return FileResponse(index_file)

    if base:
        @app.get(base, include_in_schema=False)
        def serve_spa_base() -> FileResponse:
            return FileResponse(index_file)

    @app.get(f"{base}/{{full_path:path}}", include_in_schema=False)
    def serve_spa_fallback(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (dist_dir / full_path).resolve()
        if candidate.is_file() and candidate.is_relative_to(dist_dir):
            return FileResponse(candidate)
        return FileResponse(index_file)
