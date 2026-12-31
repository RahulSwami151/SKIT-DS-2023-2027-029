"""
main.py
---------
FastAPI app entrypoint. Run with: uvicorn backend.app.main:app --reload
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from .database import init_db
from .api import router

app = FastAPI(title="TIM - Dependency Detection Service")
app.include_router(router)
project_root = Path(__file__).resolve().parents[2]
dist_path = project_root / "frontend" / "dist"
dashboard_path = dist_path / "index.html"
assets_path = dist_path / "assets"
if assets_path.exists():
    app.mount("/assets", StaticFiles(directory=assets_path), name="assets")


@app.get("/", include_in_schema=False)
@app.get("/dashboard", include_in_schema=False)
def get_dashboard():
    """Serve the task graph dashboard from the application origin."""
    if dashboard_path.exists():
        html = dashboard_path.read_text(encoding="utf-8")
    else:
        frontend_path = project_root / "frontend" / "index.html"
        if not frontend_path.exists():
            raise RuntimeError("The TIM frontend build is missing.")
        html = frontend_path.read_text(encoding="utf-8")
    html = html.replace(
        "TIM - Task Interdependency Mapper",
        "Task Dependency Graph",
    )
    return HTMLResponse(content=html)


@app.on_event("startup")
def on_startup():
    init_db()