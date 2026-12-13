import os
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse

RESERVED = ("api", "ws", "health", "docs", "openapi.json")


def find_web_dir() -> Path | None:
    candidates = []
    configured = os.environ.get("NEXUS_WEB_DIR")
    if configured:
        candidates.append(Path(configured))
    frozen = getattr(sys, "_MEIPASS", None)
    if frozen:
        candidates.append(Path(frozen) / "web")
    for candidate in candidates:
        if (candidate / "index.html").is_file():
            return candidate.resolve()
    return None


def mount_frontend(app: FastAPI, web_dir: Path) -> None:
    root = web_dir.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    async def spa(path: str):
        first = path.split("/", 1)[0]
        if first in RESERVED:
            return JSONResponse({"detail": "Not found"}, status_code=404)
        target = (root / path).resolve()
        if path and target.is_file() and root in target.parents:
            response = FileResponse(target)
            if "assets" in target.relative_to(root).parts:
                response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
            return response
        response = FileResponse(root / "index.html")
        response.headers["Cache-Control"] = "no-cache"
        return response
