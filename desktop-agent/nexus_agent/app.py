import asyncio
import logging
import os
import socket
import sys
import threading
from urllib.parse import urlsplit

from nexus_agent import __version__
from nexus_agent.api import ApiClient, ApiError, NetworkError
from nexus_agent.config import AgentConfig, config_dir, load_config, save_config
from nexus_agent.controller import Controller
from nexus_agent.hotkeys import HotkeyError, parse_hotkey
<<<<<<< HEAD
from nexus_agent.instance import InstanceLock
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
from nexus_agent.platform import create_platform
from nexus_agent.secret import clear_key, load_key, save_key
from nexus_agent.urls import UrlError, normalize_server_url

log = logging.getLogger("nexus_agent")
SHUTDOWN_WAIT_SECONDS = 6.0
DEFAULT_SERVER = "http://127.0.0.1:8080"


class AgentApp:
    def __init__(self, config: AgentConfig, platform, ui_factory) -> None:
        self.config = config
        self.platform = platform
        self.loop = asyncio.new_event_loop()
        self.controller: Controller | None = None
        self._task: asyncio.Future | None = None
        self._forget = False
        self._quit = False
        self._thread = threading.Thread(target=self._run_loop, name="nexus-agent-loop", daemon=True)
        self._thread.start()
        self.ui = ui_factory(self)

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def settings(self) -> dict:
        c = self.config
<<<<<<< HEAD
        return {"server_url": c.server_url, "username": c.username, "focus_game": c.focus_game, "auto_paste": c.auto_paste, "panel_hotkey": c.panel_hotkey, "remember_panel": c.remember_panel}
=======
        return {"server_url": c.server_url, "username": c.username, "focus_game": c.focus_game, "auto_paste": c.auto_paste, "panel_hotkey": c.panel_hotkey}
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

    def on_settings(self, values: dict) -> None:
        hotkey = str(values.get("panel_hotkey", "")).strip().lower()
        try:
            parse_hotkey(hotkey)
        except HotkeyError as exc:
            self.ui.notify(str(exc), "error")
            hotkey = ""
        self.config.focus_game = bool(values.get("focus_game", True))
        self.config.auto_paste = bool(values.get("auto_paste", False))
        self.config.panel_hotkey = hotkey
<<<<<<< HEAD
        self.config.remember_panel = bool(values.get("remember_panel", True))
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        try:
            save_config(self.config)
        except OSError:
            self.ui.notify("Could not save settings", "error")

    def describe_roblox(self) -> list[str]:
        try:
            lines = self.platform.describe_windows()
        except Exception as exc:
            return [f"Could not read the window list ({type(exc).__name__})"]
        return lines

    def on_login(self, server: str, username: str, password: str, code: str = "") -> None:
        if self._task is not None and not self._task.done():
            return
        try:
            url = normalize_server_url(server, self.config.allow_insecure_http)
        except UrlError as exc:
            self.ui.login_finished(False, str(exc))
            return
        username = username.strip()
        code = "".join(ch for ch in code.upper() if ch.isalnum())
        if code and len(code) != 8:
            self.ui.login_finished(False, "A pairing code has 8 letters and numbers, like ABCD-2345")
            return
        if not code and not username and not password and (urlsplit(url).hostname or "") in ("127.0.0.1", "localhost", "::1"):
            self.config.server_url = url
            try:
                save_config(self.config)
            except OSError:
                pass
            self.auto_start()
            return
        if not code and (not username or not password):
            self.ui.login_finished(False, "Enter the pairing code from Nexus Connect, or your email or username and password")
            return
        self.config.server_url = url
        self.config.username = username
        try:
            save_config(self.config)
        except OSError:
            pass
        self._forget = False
        self._quit = False
        self._task = asyncio.run_coroutine_threadsafe(self._session(url, username, password, code), self.loop)

<<<<<<< HEAD
    def auto_start(self, server_url: str = "") -> bool:
        if self._task is not None and not self._task.done():
            return True
        raw = server_url or self.config.server_url or DEFAULT_SERVER
        try:
            url = normalize_server_url(raw, self.config.allow_insecure_http)
        except UrlError:
            return False
=======
    def auto_start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        raw = self.config.server_url or DEFAULT_SERVER
        try:
            url = normalize_server_url(raw, self.config.allow_insecure_http)
        except UrlError:
            return
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        host = urlsplit(url).hostname or ""
        local = host in ("127.0.0.1", "localhost", "::1")
        key = "" if local else load_key()
        if not local and not key:
<<<<<<< HEAD
            return False
=======
            return
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        self._forget = False
        self._quit = False
        self.ui.set_connection("connecting", "Starting")
        self._task = asyncio.run_coroutine_threadsafe(self._auto_loop(url, key, local), self.loop)
<<<<<<< HEAD
        return True

    def is_running(self) -> bool:
        return self._task is not None and not self._task.done()

    def stop_session(self) -> None:
        self._quit = True
        controller = self.controller
        task = self._task
        if controller is not None:
            controller.request_shutdown()
        if task is not None and not task.done():
            try:
                task.result(timeout=SHUTDOWN_WAIT_SECONDS)
            except Exception:
                task.cancel()
        self.controller = None

    def shutdown(self) -> None:
        self.stop_session()
        self.loop.call_soon_threadsafe(self.loop.stop)
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

    async def _auto_loop(self, url: str, key: str, local: bool) -> None:
        while not self._quit and not self._forget:
            outcome = await self._session(url, "", "", "", key, local, True)
            if outcome == "failed":
                return
            await asyncio.sleep(4.0 if outcome == "network" else 2.0)

    async def _session(self, url: str, username: str, password: str, code: str = "", resume_key: str = "", local: bool = False, auto: bool = False) -> str:
        api = ApiClient(url, self.config.agent_id, socket.gethostname(), __version__)
        controller = Controller(self.config, self.platform, self.ui, api)
        self.controller = controller
<<<<<<< HEAD
        if hasattr(self.ui, "egg_handler"):
            self.ui.egg_handler = controller.send_egg
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        try:
            result = await controller.login(username, password, code, resume_key, local)
        except ApiError as exc:
            if resume_key and exc.status in (401, 403):
                clear_key()
                self.ui.login_finished(False, f"{exc.detail}. Type a new pairing code to connect again.")
            elif local and exc.status in (403, 409):
                self.ui.login_finished(False, f"{exc.detail}")
            else:
                self.ui.login_finished(False, exc.detail if exc.status in (400, 401, 403, 422, 429) else f"Server said: {exc.detail}")
            await api.aclose()
            self.controller = None
            return "failed"
        except NetworkError:
            if auto:
                self.ui.set_connection("connecting", "Waiting for Nexus Connect to start. Open it on this computer.")
            else:
                self.ui.login_finished(False, "Cannot reach the server. Check the address and your connection, then press Sign in.")
            await api.aclose()
            self.controller = None
            return "network"
        if api.device_key:
            if save_key(api.device_key):
                self.ui.notify("This computer is remembered. Next time the agent signs in by itself.", "ok")
        self.ui.login_finished(True)
        self.ui.notify(f"Connected as {result.username}", "ok")
        try:
            await controller.run()
        finally:
            try:
                await api.logout(self._forget)
            except Exception:
                pass
            if self._forget:
                clear_key()
            await api.aclose()
            self.controller = None
            self.ui.signed_out()
        return "ended"

    def on_logout(self) -> None:
        self._forget = True
        controller = self.controller
        if controller is not None:
            controller.request_shutdown()

    def on_quit(self) -> None:
        self._quit = True
        controller = self.controller
        task = self._task
        if controller is not None:
            controller.request_shutdown()
        if task is not None and not task.done():
            threading.Thread(target=self._finish_quit, args=(task,), daemon=True).start()
        else:
            self.ui.quit()

    def _finish_quit(self, task) -> None:
        try:
            task.result(timeout=SHUTDOWN_WAIT_SECONDS)
        except Exception:
            pass
        self.ui.quit()


def setup_logging() -> None:
    directory = config_dir()
    handlers: list[logging.Handler] = []
    try:
        directory.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(directory / "agent.log", encoding="utf-8"))
    except OSError:
        pass
    handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=handlers)


def main() -> int:
    setup_logging()
    if sys.platform != "win32" and os.environ.get("NEXUS_AGENT_DEV") != "1":
        print("Nexus Connect Agent only runs on Windows 10 and 11.")
        return 1
    from nexus_agent.ui.tk_ui import TkUi, available

    if not available():
        print("No display is available.")
        return 1
    config = load_config()
<<<<<<< HEAD
    lock = InstanceLock(config_dir() / "agent.lock")
    if not lock.acquire():
        print("Nexus Connect Agent is already running on this computer.")
        return 1
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    platform = create_platform(config)

    def make_ui(app: AgentApp):
        return TkUi(app.settings(), app.on_login, app.on_logout, app.on_quit, app.on_settings, app.describe_roblox)

    app = AgentApp(config, platform, make_ui)
    try:
        app.auto_start()
        app.ui.run()
    finally:
        app.loop.call_soon_threadsafe(app.loop.stop)
<<<<<<< HEAD
        lock.release()
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
