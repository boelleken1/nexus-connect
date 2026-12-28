import threading
import time
from typing import Callable


class Shell:
    def __init__(
        self,
        updater,
        version: str,
        leave: Callable[[], None],
        switch: Callable[[str], None] | None = None,
        normalize: Callable[[str], str] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.updater = updater
        self.version = version
        self.leave = leave
        self.switch = switch
        self.normalize = normalize or (lambda value: value.strip())
        self.sleep = sleep
        self.agent = {"state": "waiting", "detail": "Waiting for Roblox"}
        self.connection = {"mode": "host", "url": ""}
        self.agent_hooks: dict[str, Callable] = {}

    def set_agent(self, state: str, detail: str = "") -> None:
        self.agent = {"state": state, "detail": detail}

    def set_connection(self, mode: str, url: str) -> None:
        self.connection = {"mode": mode, "url": url}

    def snapshot(self) -> dict:
        return {
            "version": self.version,
            "update": self.updater.snapshot(),
            "agent": dict(self.agent),
            "connection": dict(self.connection),
        }

    def check_updates(self) -> dict:
        self.updater.start_check()
        return self.snapshot()

    def install_update(self) -> dict:
        def run() -> None:
            self.sleep(0.6)
            self.updater.install(self.leave)

        if self.updater.snapshot()["canInstall"]:
            threading.Thread(target=run, name="nexus-install", daemon=True).start()
        return self.snapshot()

    def can_join(self) -> bool:
        return self.switch is not None

    def join_server(self, url: str) -> bool:
        if self.switch is None:
            return False
        url = self.normalize(url)

        def run() -> None:
            self.sleep(0.6)
            self.switch(url)

        threading.Thread(target=run, name="nexus-switch", daemon=True).start()
        return True

    def agent_settings(self) -> dict | None:
        hook = self.agent_hooks.get("settings")
        return hook() if hook else None

    def set_agent_settings(self, values: dict) -> dict | None:
        from nexus_agent.hotkeys import HotkeyError, parse_hotkey

        hotkey = str(values.get("panel_hotkey", "")).strip().lower()
        try:
            parse_hotkey(hotkey)
        except HotkeyError as exc:
            raise ValueError(str(exc)) from exc
        hook = self.agent_hooks.get("apply")
        if hook is None:
            return None
        hook({
            "focus_game": bool(values.get("focus_game", True)),
            "auto_paste": bool(values.get("auto_paste", False)),
            "panel_hotkey": hotkey,
            "remember_panel": bool(values.get("remember_panel", True)),
        })
        return self.agent_settings()

    def reset_panel(self) -> bool:
        hook = self.agent_hooks.get("reset_panel")
        if hook is None:
            return False
        hook()
        return True

    def roblox_lines(self) -> list[str]:
        hook = self.agent_hooks.get("roblox")
        return list(hook()) if hook else []
