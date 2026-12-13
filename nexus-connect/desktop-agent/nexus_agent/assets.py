import sys
from pathlib import Path


def asset_path(name: str) -> Path:
    frozen_root = getattr(sys, "_MEIPASS", None)
    base = Path(frozen_root) / "nexus_agent" / "assets" if frozen_root else Path(__file__).parent / "assets"
    return base / name
