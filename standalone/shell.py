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
