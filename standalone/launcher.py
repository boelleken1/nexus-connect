import atexit
import logging
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

DEFAULT_PORT = 8080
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
            EH_MODE="real",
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


def run_window(stack: Stack) -> None:
    import tkinter as tk

    root = tk.Tk()
    root.title("Nexus Connect")
    root.configure(bg=VOID)
    root.geometry("420x330")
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
    body = tk.Frame(root, bg=CRYPT, highlightthickness=1, highlightbackground=LINE)
    body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
    tk.Label(body, text="Nexus Connect is running", bg=CRYPT, fg=ECTO, font=(FONT, 12, "bold")).pack(anchor="w", padx=14, pady=(12, 0))
    tk.Label(body, text=stack.url, bg=CRYPT, fg=TEXT, font=("Consolas", 10)).pack(anchor="w", padx=14)
    tk.Label(body, text="Only this computer can open it. Keep this window open, or minimize it, while you use the app.", bg=CRYPT, fg=MUTED, font=(FONT, 9), wraplength=380, justify="left").pack(anchor="w", padx=14, pady=(4, 8))
    row = tk.Frame(body, bg=CRYPT)
    row.pack(anchor="w", padx=14)

    def button(text, command, primary=False):
        return tk.Button(row, text=text, command=command, bg=EMBER if primary else VOID, fg=VOID if primary else TEXT, relief="flat", bd=0, padx=14, pady=7, cursor="hand2", font=(FONT, 10, "bold"))

    button("Open Nexus Connect", lambda: webbrowser.open(stack.url), True).pack(side="left")
    button("Quit", root.destroy).pack(side="left", padx=8)
    webbrowser.open(stack.url)
    root.mainloop()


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


def main() -> int:
    directory = data_dir()
    setup_logging(directory)
    preferred = int(os.environ.get("NEXUS_PORT", DEFAULT_PORT))
    if nexus_running(preferred):
        webbrowser.open(f"http://127.0.0.1:{preferred}")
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
    headless = os.environ.get("NEXUS_HEADLESS") == "1" or (os.name != "nt" and not os.environ.get("DISPLAY"))
    try:
        if headless:
            print(f"READY {stack.url}", flush=True)
            while True:
                time.sleep(1)
        else:
            run_window(stack)
    except KeyboardInterrupt:
        pass
    finally:
        stack.stop()
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
    raise SystemExit(main())
