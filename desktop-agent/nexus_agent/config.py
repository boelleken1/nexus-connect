import json
import os
import uuid
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

DEFAULT_PROCESS_NAMES = ["RobloxPlayerBeta.exe"]
CONFIG_NAME = "config.json"


def config_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home())
        return Path(base) / "NexusConnectAgent"
    return Path.home() / ".nexus-connect-agent"


def clean_str(value, limit: int, default: str = "") -> str:
    if not isinstance(value, str):
        return default
    return "".join(ch for ch in value if ch.isprintable()).strip()[:limit]


def clean_names(value) -> list[str]:
    if not isinstance(value, list):
        return list(DEFAULT_PROCESS_NAMES)
    names = [clean_str(v, 64) for v in value if isinstance(v, str)]
    names = [n for n in names if n.lower().endswith(".exe") and "/" not in n and "\\" not in n]
    return names[:8] or list(DEFAULT_PROCESS_NAMES)


@dataclass
class AgentConfig:
    server_url: str = ""
    username: str = ""
    agent_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    allow_insecure_http: bool = False
    focus_game: bool = True
    auto_paste: bool = False
    panel_hotkey: str = ""
<<<<<<< HEAD
    remember_panel: bool = True
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    game_process_names: list[str] = field(default_factory=lambda: list(DEFAULT_PROCESS_NAMES))
    game_title_contains: str = "Roblox"

    def sanitized(self) -> "AgentConfig":
        agent_id = clean_str(self.agent_id, 64)
        valid = len(agent_id) >= 8 and all(c.isalnum() or c == "-" for c in agent_id)
        return AgentConfig(
            server_url=clean_str(self.server_url, 200),
            username=clean_str(self.username, 64),
            agent_id=agent_id if valid else str(uuid.uuid4()),
            allow_insecure_http=bool(self.allow_insecure_http),
            focus_game=bool(self.focus_game),
            auto_paste=bool(self.auto_paste),
            panel_hotkey=clean_str(self.panel_hotkey, 40).lower(),
<<<<<<< HEAD
            remember_panel=bool(self.remember_panel),
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            game_process_names=clean_names(self.game_process_names),
            game_title_contains=clean_str(self.game_title_contains, 40, "Roblox") or "Roblox",
        )


def load_config(path: Path | None = None) -> AgentConfig:
    target = path or config_dir() / CONFIG_NAME
    known = {f.name for f in fields(AgentConfig)}
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        data = {k: v for k, v in raw.items() if k in known} if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        data = {}
    config = AgentConfig(**data).sanitized()
    if not data.get("agent_id") or data.get("agent_id") != config.agent_id:
        save_config(config, target)
    return config


def save_config(config: AgentConfig, path: Path | None = None) -> None:
    target = path or config_dir() / CONFIG_NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(asdict(config.sanitized()), indent=2), encoding="utf-8")
    os.replace(temp, target)
