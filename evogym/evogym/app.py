"""FastAPI web application for EvoGym."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .config import WEB_DIR, REPORTS_DIR
from .levels import load_all_levels, get_level_by_id
from .grid import GridState


def create_app() -> FastAPI:
    app = FastAPI(title="EvoGym", description="A game world that evolves to teach agents")

    static_dir = WEB_DIR / "static"
    templates_dir = WEB_DIR / "templates"

    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    templates = Jinja2Templates(directory=str(templates_dir))

    @app.get("/", response_class=HTMLResponse)
    async def index(request: Request):
        all_levels = load_all_levels()
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"levels": all_levels},
        )

    @app.get("/play/{level_id}", response_class=HTMLResponse)
    async def play(request: Request, level_id: str):
        level = get_level_by_id(level_id)
        if not level:
            return HTMLResponse("<h1>Level not found</h1>", status_code=404)
        return templates.TemplateResponse(
            request=request,
            name="play.html",
            context={
                "level": level.model_dump(),
                "level_json": json.dumps(level.model_dump()),
            },
        )

    @app.get("/report", response_class=HTMLResponse)
    async def report_page(request: Request):
        html_path = REPORTS_DIR / "report.html"
        if html_path.exists():
            return HTMLResponse(html_path.read_text())
        return templates.TemplateResponse(
            request=request, 
            name="report.html", 
            context={"content": "No report generated yet. Run: python -m evogym.cli report"}
        )

    # ── API endpoints ────────────────────────────────────────────────────

    @app.get("/api/levels")
    async def api_levels():
        all_levels = load_all_levels()
        return {split: [lv.model_dump() for lv in levels] for split, levels in all_levels.items()}

    @app.get("/api/level/{level_id}")
    async def api_level(level_id: str):
        level = get_level_by_id(level_id)
        if not level:
            return JSONResponse({"error": "Not found"}, status_code=404)
        return level.model_dump()

    @app.post("/api/play/{level_id}")
    async def api_play(level_id: str, request: Request):
        """Run an agent on a level and return the trace."""
        level = get_level_by_id(level_id)
        if not level:
            return JSONResponse({"error": "Not found"}, status_code=404)

        body = await request.json()
        agent_name = body.get("agent", "baseline")

        from .agent import AGENT_REGISTRY
        from .runner import run_agent

        factory = AGENT_REGISTRY.get(agent_name)
        if not factory:
            return JSONResponse({"error": f"Unknown agent: {agent_name}"}, status_code=400)

        agent_fn = factory()
        trace = run_agent(agent_fn, level, agent_name=agent_name)
        return trace.model_dump()

    return app
