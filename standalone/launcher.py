import atexit
import json
import logging
import os
<<<<<<< HEAD
import queue
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

<<<<<<< HEAD
HERE = Path(__file__).resolve().parent
for extra in (HERE, HERE.parent / "desktop-agent", HERE.parent / "backend"):
    if extra.is_dir() and str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

DEFAULT_PORT = 8080
DEFAULT_UPDATE_REPO = "https://github.com/boelleken1/nexus-connect"
=======
DEFAULT_PORT = 8080
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
MONGO_PORT = 27018
MONGO_DB = "nexus_connect"
MONGO_READY_SECONDS = 60
MONGO_STOP_SECONDS = 15
CREATE_NO_WINDOW = 0x08000000

VOID = "#0a0612"
CRYPT = "#140c24"
LINE = "#34224f"
EMBER = "#8b3cf0"
ECTO = "#34d399"
BLOOD = "#f87171"
CANDLE = "#fbbf24"
TEXT = "#f4eefc"
MUTED = "#a99cc0"
FONT = "Segoe UI"

log = logging.getLogger("nexus.launcher")


def data_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home())
        return Path(base) / "NexusConnect"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "NexusConnect"


def resource(*parts: str) -> Path:
    frozen = getattr(sys, "_MEIPASS", None)
    base = Path(frozen) if frozen else Path(__file__).resolve().parent
    return base.joinpath(*parts)


def setup_logging(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    handle = open(directory / "server.log", "a", encoding="utf-8", buffering=1)
    if sys.stdout is None or getattr(sys, "frozen", False):
        sys.stdout = handle
        sys.stderr = handle
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s", stream=handle, force=True)


def port_free(port: int) -> bool:
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def nexus_running(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1.5) as response:
            return b"Nexus Connect" in response.read(2048)
    except Exception:
        return False


def pick_port(preferred: int) -> int:
    for port in range(preferred, preferred + 20):
        if port_free(port):
            return port
    raise RuntimeError("No free port between %d and %d" % (preferred, preferred + 19))


def find_mongod() -> Path | None:
    configured = os.environ.get("NEXUS_MONGOD")
    candidates = [Path(configured)] if configured else []
    name = "mongod.exe" if os.name == "nt" else "mongod"
    candidates.append(resource("mongod", name))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


class MongoProcess:
    def __init__(self, binary: Path, directory: Path, port: int) -> None:
        self.binary = binary
        self.directory = directory
        self.port = port
        self.process: subprocess.Popen | None = None

    def start(self) -> None:
        db_path = self.directory / "db"
        db_path.mkdir(parents=True, exist_ok=True)
        command = [
            str(self.binary),
            "--dbpath", str(db_path),
            "--bind_ip", "127.0.0.1",
            "--port", str(self.port),
            "--logpath", str(self.directory / "mongod.log"),
            "--logappend",
            "--wiredTigerCacheSizeGB", "0.25",
        ]
        flags = CREATE_NO_WINDOW if os.name == "nt" else 0
        self.process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
        self._wait_ready()

    def _wait_ready(self) -> None:
        end = time.time() + MONGO_READY_SECONDS
        while time.time() < end:
            if self.process.poll() is not None:
                raise RuntimeError("The database exited while starting. See mongod.log in the data folder.")
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=1):
                    return
            except OSError:
                time.sleep(0.4)
        raise RuntimeError("The database did not start in time. See mongod.log in the data folder.")

    def stop(self) -> None:
        process = self.process
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=MONGO_STOP_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()


class Server:
    def __init__(self, port: int, mongo_uri: str) -> None:
        self.port = port
        self.mongo_uri = mongo_uri
        self.server = None
        self.thread: threading.Thread | None = None
        self.error: str | None = None

    def start(self) -> None:
        os.environ.update(
            MONGO_URI=self.mongo_uri,
            MONGO_DB=MONGO_DB,
            ENVIRONMENT="production",
            CORS_ORIGINS=f"http://127.0.0.1:{self.port},http://localhost:{self.port}",
        )
        import uvicorn

        from app.main import app

        config = uvicorn.Config(app, host="127.0.0.1", port=self.port, log_config=None, access_log=False)
        self.server = uvicorn.Server(config)
        self.thread = threading.Thread(target=self._run, name="nexus-server", daemon=True)
        self.thread.start()

    def _run(self) -> None:
        try:
            self.server.run()
        except BaseException as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            log.exception("server crashed")

    def wait_ready(self, timeout: float = 40.0) -> bool:
        end = time.time() + timeout
        while time.time() < end:
            if self.error or (self.thread and not self.thread.is_alive()):
                return False
            if self.server and self.server.started:
                return True
            time.sleep(0.2)
        return False

    def stop(self) -> None:
        if self.server is not None:
            self.server.should_exit = True
        if self.thread is not None:
            self.thread.join(timeout=10)


class Stack:
    def __init__(self) -> None:
        self.directory = data_dir()
        self.mongo: MongoProcess | None = None
        self.server: Server | None = None
        self.port = DEFAULT_PORT

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> None:
        external = os.environ.get("NEXUS_MONGO_URI")
        if os.environ.get("NEXUS_DEV_MEMORY_DB") == "1":
            self._memory_database()
            uri = "mongodb://memory.invalid"
        elif external:
            uri = external
        else:
            binary = find_mongod()
            if binary is None:
                raise RuntimeError("The bundled database (mongod) was not found. Reinstall Nexus Connect.")
            self.mongo = MongoProcess(binary, self.directory, MONGO_PORT)
            self.mongo.start()
            uri = f"mongodb://127.0.0.1:{MONGO_PORT}"
        self.port = pick_port(int(os.environ.get("NEXUS_PORT", DEFAULT_PORT)))
        self.server = Server(self.port, uri)
        self.server.start()
        if not self.server.wait_ready():
            raise RuntimeError(self.server.error or "The server did not start. See server.log in the data folder.")

    @staticmethod
    def _memory_database() -> None:
        from mongomock_motor import AsyncMongoMockClient

        import app.database as database

        mock = AsyncMongoMockClient()
        database.AsyncIOMotorClient = lambda *a, **k: mock

    def stop(self) -> None:
        if self.server is not None:
            self.server.stop()
        if self.mongo is not None:
            self.mongo.stop()


def app_version() -> str:
    try:
        from app.version import VERSION

        return VERSION
    except Exception:
        return "0"


def find_shell_browser() -> Path | None:
    configured = os.environ.get("NEXUS_SHELL_BROWSER")
    candidates = [Path(configured)] if configured else []
    for key in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        base = os.environ.get(key)
        if not base:
            continue
        candidates.append(Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe")
        candidates.append(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe")
    for name in ("msedge", "microsoft-edge", "google-chrome", "chromium"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def profile_in_use(profile: Path) -> bool:
    lock = profile / "lockfile"
    if not lock.exists():
        return False
    try:
        with open(lock, "rb"):
            return False
    except PermissionError:
        return True
    except OSError:
        return False


SHELL_PROCESS: dict = {}


def app_window_open(directory: Path) -> bool:
    proc = SHELL_PROCESS.get("proc")
    if proc is not None and proc.poll() is None:
        return True
    return profile_in_use(directory / "shell-profile")


def open_app_window(url: str, directory: Path) -> bool:
    browser = find_shell_browser()
    if browser is None:
        return False
    profile = directory / "shell-profile"
    profile.mkdir(parents=True, exist_ok=True)
    if app_window_open(directory):
        return True
    command = [
        str(browser),
        f"--app={url}",
        f"--user-data-dir={profile}",
        f"--user-agent=Mozilla/5.0 NexusConnectApp/{app_version()}",
        "--window-size=1180,780",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-features=Translate",
    ]
    try:
        SHELL_PROCESS["proc"] = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        log.exception("could not open the app window")
        return False
    return True


def clean_join_url(raw: str) -> str:
    raw = (raw or "").strip()
    if raw and "://" not in raw:
        raw = "http://" + raw if raw.split(":")[0].replace(".", "").isdigit() or raw.startswith("localhost") else "https://" + raw
    parsed = urllib.parse.urlparse(raw)
    try:
        parsed.port
    except ValueError:
        raise ValueError("The address has an invalid port") from None
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Enter the address the owner gave you, for example https://nexus.example.com")
    if parsed.username or parsed.password:
        raise ValueError("Do not put a username or password in the address")
    return f"{parsed.scheme}://{parsed.netloc}"


def load_shell(directory: Path) -> dict:
    try:
        data = json.loads((directory / "shell.json").read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_shell(directory: Path, data: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "shell.json").write_text(json.dumps(data), encoding="utf-8")


<<<<<<< HEAD
=======
def base_window(title: str, height: int):
    import tkinter as tk

    root = tk.Tk()
    root.title(title)
    root.configure(bg=VOID)
    root.geometry(f"420x{height}")
    root.resizable(False, False)
    images = []
    try:
        icon = tk.PhotoImage(file=str(resource("assets", "logo-64.png")))
        root.iconphoto(True, icon)
        images.append(icon)
        banner = tk.PhotoImage(file=str(resource("assets", "banner-440.png")))
        crop = tk.PhotoImage(width=420, height=140)
        crop.tk.call(crop, "copy", banner, "-from", 10, 50, 430, 190, "-to", 0, 0)
        images.extend([banner, crop])
        tk.Label(root, image=crop, bg=VOID, bd=0).pack()
    except tk.TclError:
        pass
    root.images = images
    body = tk.Frame(root, bg=CRYPT, highlightthickness=1, highlightbackground=LINE)
    body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
    return root, body


def make_button(parent, text, command, primary=False):
    import tkinter as tk

    return tk.Button(parent, text=text, command=command, bg=EMBER if primary else VOID, fg=TEXT, relief="flat", bd=0, padx=14, pady=7, cursor="hand2", font=(FONT, 10, "bold"))


def label(parent, text, fg=TEXT, size=10, bold=False, wrap=380, font=None):
    import tkinter as tk

    return tk.Label(parent, text=text, bg=CRYPT, fg=fg, font=font or (FONT, size, "bold" if bold else "normal"), wraplength=wrap, justify="left")


def run_host_window(stack: Stack, directory: Path) -> None:
    import tkinter as tk

    root, body = base_window("Nexus Connect", 360)
    label(body, "Nexus Connect is running", fg=ECTO, size=12, bold=True).pack(anchor="w", padx=14, pady=(12, 0))
    label(body, stack.url, font=("Consolas", 10)).pack(anchor="w", padx=14)
    label(body, "This computer is the server. Keep this window open, or minimize it. For other people to join, you need to make this address reachable (a tunnel or a port forward) and give them the public address.", fg=MUTED, size=9).pack(anchor="w", padx=14, pady=(4, 8))
    row = tk.Frame(body, bg=CRYPT)
    row.pack(anchor="w", padx=14)

    def open_app() -> None:
        if not open_app_window(stack.url, directory):
            webbrowser.open(stack.url)

    make_button(row, "Open app", open_app, True).pack(side="left")
    make_button(row, "Open in browser", lambda: webbrowser.open(stack.url)).pack(side="left", padx=8)
    make_button(row, "Quit", root.destroy).pack(side="left")
    open_app()
    root.mainloop()


def run_join(url: str, directory: Path) -> int:
    if open_app_window(url, directory):
        return 0
    show_error("Nexus Connect needs Microsoft Edge or Google Chrome to open its app window, and none was found on this computer.")
    return 1


>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
def show_error(message: str) -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Nexus Connect", message)
        root.destroy()
    except Exception:
        print(message, file=sys.stderr)


<<<<<<< HEAD
def update_repo_url() -> str:
    configured = (os.environ.get("NEXUS_UPDATE_REPO") or "").strip()
    if configured:
        return configured
    try:
        text = resource("assets", "update-repo.txt").read_text(encoding="utf-8").strip()
        if text:
            return text
    except OSError:
        pass
    return DEFAULT_UPDATE_REPO


def velopack_startup() -> None:
    try:
        import velopack

        velopack.App().run()
    except Exception:
        log.warning("Velopack startup hook was skipped", exc_info=True)


def intro_enabled() -> bool:
    return os.environ.get("NEXUS_NO_INTRO") != "1"


def relaunch_command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable]
    return [sys.executable, str(Path(__file__).resolve())]


class AgentSession:
    def __init__(self, agent_app, url_getter) -> None:
        self.app = agent_app
        self.url_getter = url_getter

    def auto_start(self) -> bool:
        return self.app.auto_start(self.url_getter())

    def stop_session(self) -> None:
        self.app.stop_session()

    def is_running(self) -> bool:
        return self.app.is_running()


def run_app(directory: Path, join_url: str, preferred: int) -> int:
    import tkinter as tk

    from control import ControlWindow
    from intro import IntroPlayer
    from nexus_agent.app import AgentApp
    from nexus_agent.config import load_config
    from nexus_agent.instance import InstanceLock
    from nexus_agent.platform import create_platform
    from nexus_agent.supervisor import RobloxSupervisor
    from nexus_agent.ui.tk_ui import TkUi
    from shell import Shell
    from updater import Updater

    lock = InstanceLock(directory / "app.lock")
    if not lock.acquire():
        url = join_url or f"http://127.0.0.1:{preferred}"
        if join_url or nexus_running(preferred):
            if not open_app_window(url, directory):
                webbrowser.open(url)
        return 0

    root = tk.Tk()
    root.withdraw()
    tasks: queue.Queue = queue.Queue()
    state = {"quit": False, "relaunch": False, "intro_done": False, "ready": False, "opened": False, "error": None}
    stack = Stack()
    holder: dict = {}

    def post(fn) -> None:
        tasks.put(fn)

    def pump() -> None:
        try:
            while True:
                tasks.get_nowait()()
        except queue.Empty:
            pass
        except Exception:
            log.exception("UI task failed")
        if not state["quit"]:
            root.after(50, pump)

    def server_url() -> str:
        return join_url or stack.url

    def show_agent(name: str, detail: str = "") -> None:
        mapped = {"online": ("active", "Online and waiting for broadcasts"), "connecting": ("starting", detail or "Connecting"), "reconnecting": ("active", "Reconnecting"), "replaced": ("error", "Replaced by another agent")}
        if name == "signed_out":
            return
        name, detail = mapped.get(name, (name, detail))
        holder["shell"].set_agent(name, detail)
        control = holder.get("control")
        if control is not None:
            post(lambda: control.set_agent(name, detail))
            if name == "blocked" and join_url:
                post(control.show)

    def agent_log(text: str, tone: str = "info") -> None:
        control = holder.get("control")
        if control is not None:
            post(lambda: control.log(text, tone))

    def update_changed(snapshot: dict) -> None:
        control = holder.get("control")
        if control is not None:
            post(lambda: control.set_update(snapshot))

    def quit_app(relaunch: bool = False) -> None:
        if state["quit"]:
            return
        state["quit"] = True
        state["relaunch"] = relaunch
        root.quit()

    def switch_server(url: str) -> None:
        save_shell(directory, {"url": url} if url else {})
        post(lambda: quit_app(True))

    updater = Updater(update_repo_url(), app_version(), on_change=update_changed)
    shell = Shell(updater, app_version(), leave=lambda: post(quit_app), switch=None if join_url else switch_server, normalize=clean_join_url)
    shell.set_connection("join" if join_url else "host", join_url)
    holder["shell"] = shell
    shell.agent_hooks = {
        "settings": lambda: agent_app.settings(),
        "apply": lambda values: agent_app.on_settings(values),
        "reset_panel": lambda: agent_app.controller.reset_panel() if agent_app.controller else None,
        "roblox": lambda: agent_app.describe_roblox(),
    }

    config = load_config()
    platform = create_platform(config)
    agent_app = AgentApp(
        config,
        platform,
        lambda app: TkUi(app.settings(), app.on_login, app.on_logout, app.on_quit, app.on_settings, app.describe_roblox, root=root, on_status=show_agent, on_log=agent_log),
    )
    supervisor = RobloxSupervisor(AgentSession(agent_app, server_url), platform.roblox_running, on_state=show_agent, lock=InstanceLock(Path(config_dir_for_agent()) / "agent.lock"))

    def open_main() -> None:
        if state["opened"]:
            return
        state["opened"] = True
        if open_app_window(server_url(), directory):
            threading.Thread(target=watch_window, name="nexus-window", daemon=True).start()
        else:
            webbrowser.open(server_url())

    def watch_window() -> None:
        seen = False
        closed_since = 0.0
        while not state["quit"]:
            time.sleep(1.0)
            if app_window_open(directory):
                seen = True
                closed_since = 0.0
                continue
            if not seen:
                continue
            closed_since = closed_since or time.monotonic()
            if time.monotonic() - closed_since >= 4.0:
                post(quit_app)
                return

    def maybe_open() -> None:
        if state["quit"]:
            return
        if state["error"]:
            show_error(f"Nexus Connect could not start.\n\n{state['error']}\n\nLogs are in {directory}")
            quit_app()
            return
        if state["intro_done"] and state["ready"]:
            open_main()
            return
        root.after(150, maybe_open)

    def boot_services() -> None:
        try:
            if not join_url:
                stack.start()
                from app.services import shell_bridge

                shell_bridge.register(shell)
                log.info("Nexus Connect running at %s", stack.url)
            state["ready"] = True
            post(lambda: (updater.start_check(), supervisor.start()))
        except Exception as exc:
            log.exception("startup failed")
            state["error"] = str(exc)

    def use_here() -> None:
        switch_server("")

    def pair(code: str) -> None:
        agent_app.on_login(join_url, "", "", code)

    holder["control"] = ControlWindow(
        root,
        app_version(),
        on_open=lambda: open_app_window(server_url(), directory) or webbrowser.open(server_url()),
        on_check=lambda: shell.check_updates(),
        on_install=lambda: shell.install_update(),
        on_quit=lambda: quit_app(),
        join_url=join_url,
        on_pair=pair if join_url else None,
        on_use_here=use_here if join_url else None,
        on_egg=lambda egg: bool(agent_app.controller and agent_app.controller.send_egg(egg)),
    )
    holder["control"].window.withdraw()
    holder["control"].set_update(updater.snapshot())

    player = None
    if intro_enabled():
        browser = find_shell_browser()
        player = IntroPlayer(browser, resource("assets", "intro", "index.html"), directory / "intro-profile", screen=(root.winfo_screenwidth(), root.winfo_screenheight()))
        if not player.start():
            player = None

    def watch_intro() -> None:
        if player is not None:
            player.wait()
        state["intro_done"] = True

    threading.Thread(target=boot_services, name="nexus-boot", daemon=True).start()
    threading.Thread(target=watch_intro, name="nexus-intro", daemon=True).start()
    root.after(50, pump)
    root.after(150, maybe_open)
    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        state["quit"] = True
        if player is not None:
            player.stop()
        try:
            supervisor.stop()
        except Exception:
            log.exception("supervisor stop failed")
        try:
            agent_app.shutdown()
        except Exception:
            log.exception("agent stop failed")
        stack.stop()
        updater.apply_on_exit()
        lock.release()
        try:
            root.destroy()
        except Exception:
            pass
    if state["relaunch"]:
        try:
            subprocess.Popen(relaunch_command(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            log.exception("could not restart")
    return 0


def config_dir_for_agent() -> Path:
    from nexus_agent.config import config_dir

    return config_dir()


=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
def main() -> int:
    directory = data_dir()
    setup_logging(directory)
    headless = os.environ.get("NEXUS_HEADLESS") == "1" or (os.name != "nt" and not os.environ.get("DISPLAY"))
    shell = load_shell(directory)
    if "--reset" in sys.argv:
        shell = {}
        save_shell(directory, {})
<<<<<<< HEAD
    join_url = ""
    if shell.get("url"):
        try:
            join_url = clean_join_url(shell["url"])
=======
    if shell.get("url"):
        shell["mode"] = "join"
    if shell.get("mode") == "join":
        try:
            return run_join(clean_join_url(shell.get("url", "")), directory)
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        except ValueError:
            show_error("The saved server address is not valid. Start Nexus Connect with --reset to use this computer as the server instead.")
            return 1
    preferred = int(os.environ.get("NEXUS_PORT", DEFAULT_PORT))
<<<<<<< HEAD
    if headless:
        if nexus_running(preferred):
            return 0
        stack = Stack()
        atexit.register(stack.stop)
        try:
            stack.start()
        except Exception as exc:
            log.exception("startup failed")
            stack.stop()
            print(f"Nexus Connect could not start: {exc}", file=sys.stderr)
            return 1
        print(f"READY {stack.url}", flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            stack.stop()
        return 0
    return run_app(directory, join_url, preferred)


if __name__ == "__main__":
    velopack_startup()
=======
    if nexus_running(preferred):
        url = f"http://127.0.0.1:{preferred}"
        if not open_app_window(url, directory):
            webbrowser.open(url)
        return 0
    stack = Stack()
    atexit.register(stack.stop)
    try:
        stack.start()
    except Exception as exc:
        log.exception("startup failed")
        stack.stop()
        show_error(f"Nexus Connect could not start.\n\n{exc}\n\nLogs are in {directory}")
        return 1
    log.info("Nexus Connect running at %s", stack.url)
    try:
        if headless:
            print(f"READY {stack.url}", flush=True)
            while True:
                time.sleep(1)
        else:
            run_host_window(stack, directory)
    except KeyboardInterrupt:
        pass
    finally:
        stack.stop()
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    raise SystemExit(main())
