import logging
import threading
import time
from typing import Callable

log = logging.getLogger("nexus.updater")

IDLE = "idle"
CHECKING = "checking"
LATEST = "latest"
AVAILABLE = "available"
DOWNLOADING = "downloading"
READY = "ready"
INSTALLING = "installing"
RESTARTING = "restarting"
ERROR = "error"
UNAVAILABLE = "unavailable"

LABELS = {
    IDLE: "",
    CHECKING: "Checking for updates",
    LATEST: "You're running the latest version",
    AVAILABLE: "Update available",
    DOWNLOADING: "Downloading update",
    READY: "Update ready to install",
    INSTALLING: "Installing update",
    RESTARTING: "Restarting Nexus Connect",
    ERROR: "Update failed",
    UNAVAILABLE: "Updates work in the installed app",
}

NOT_INSTALLED_HINTS = ("not properly installed", "not installed", "locator", "could not find", "no such file", "update.exe", "velopack")
DOWNLOAD_DELAYS = (2.0, 6.0)


def friendly_error(exc: BaseException) -> str:
    text = str(exc).lower()
    if any(word in text for word in ("timed out", "timeout", "connection", "dns", "network", "resolve", "unreachable", "error sending request", "tls", "certificate")):
        return "Could not reach GitHub. Check your internet connection and try again."
    if "404" in text or "not found" in text:
        return "No release was found on GitHub yet."
    if "403" in text or "rate limit" in text:
        return "GitHub is limiting requests right now. Try again in a few minutes."
    if "checksum" in text or "hash" in text or "sha" in text:
        return "The downloaded update was damaged. Nothing was changed. Try again."
    return "The update could not be completed. Nothing was changed."


def not_installed(exc: BaseException) -> bool:
    text = str(exc).lower()
    return any(hint in text for hint in NOT_INSTALLED_HINTS)


def default_factory(repo_url: str) -> Callable[[], object]:
    def make():
        import velopack

        return velopack.UpdateManager(velopack.GithubSource(repo_url))

    return make


class Updater:
    def __init__(
        self,
        repo_url: str,
        current_version: str,
        manager_factory: Callable[[], object] | None = None,
        on_change: Callable[[dict], None] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.repo_url = repo_url
        self.current_version = current_version
        self.factory = manager_factory or default_factory(repo_url)
        self.on_change = on_change
        self.sleep = sleep
        self.state = IDLE
        self.version: str | None = None
        self.notes: str | None = None
        self.progress = 0
        self.error: str | None = None
        self._manager = None
        self._target = None
        self._lock = threading.Lock()
        self._busy = False

    def _set(self, state: str, **fields) -> None:
        self.state = state
        for key, value in fields.items():
            setattr(self, key, value)
        if self.on_change is not None:
            try:
                self.on_change(self.snapshot())
            except Exception:
                log.exception("Update callback failed")

    def snapshot(self) -> dict:
        return {
            "state": self.state,
            "label": LABELS.get(self.state, ""),
            "current": self.current_version,
            "version": self.version,
            "notes": self.notes,
            "progress": int(self.progress),
            "error": self.error,
            "canCheck": self.state not in (CHECKING, DOWNLOADING, INSTALLING, RESTARTING, UNAVAILABLE) and not self._busy,
            "canInstall": self.state == READY,
        }

    def start_check(self) -> bool:
        with self._lock:
            if self._busy or self.state in (INSTALLING, RESTARTING, UNAVAILABLE):
                return False
            self._busy = True
        threading.Thread(target=self._guarded_check, name="nexus-update-check", daemon=True).start()
        return True

    def _guarded_check(self) -> None:
        try:
            self._check()
        finally:
            self._busy = False

    def check(self) -> str:
        with self._lock:
            if self._busy or self.state in (INSTALLING, RESTARTING):
                return self.state
            self._busy = True
        try:
            self._check()
        finally:
            self._busy = False
        return self.state

    def _check(self) -> None:
        if self.state == READY:
            return
        self._set(CHECKING, error=None, progress=0)
        try:
            manager = self.factory()
            self._manager = manager
            info = manager.check_for_updates()
            pending = manager.get_update_pending_restart() if info is None else None
        except Exception as exc:
            log.warning("update check failed: %s", exc)
            if not_installed(exc):
                self._set(UNAVAILABLE, error=None)
            else:
                self._set(ERROR, error=friendly_error(exc))
            return
        if pending is not None:
            self._target = pending
            self._set(READY, version=str(pending.Version), progress=100)
            return
        if info is None:
            self._set(LATEST, version=None, notes=None)
            return
        release = info.TargetFullRelease
        self._target = info
        self._set(AVAILABLE, version=str(release.Version), notes=getattr(release, "NotesMarkdown", None) or None)
        self._download(info)

    def _download(self, info) -> None:
        self._set(DOWNLOADING, progress=0)

        def report(value=None, *_rest) -> None:
            try:
                number = int(float(value))
            except (TypeError, ValueError):
                return
            self.progress = max(0, min(100, number))
            self._set(DOWNLOADING)

        last: BaseException | None = None
        for attempt in range(len(DOWNLOAD_DELAYS) + 1):
            try:
                self._manager.download_updates(info, report)
                self._set(READY, progress=100)
                return
            except Exception as exc:
                last = exc
                log.warning("update download failed (attempt %d): %s", attempt + 1, exc)
                if attempt < len(DOWNLOAD_DELAYS):
                    self.sleep(DOWNLOAD_DELAYS[attempt])
        self._target = None
        self._set(ERROR, error=friendly_error(last) if last else "The update could not be downloaded.", progress=0)

    def download(self) -> None:
        if self._target is not None and self.state in (AVAILABLE, ERROR):
            self._download(self._target)

    def install(self, leave: Callable[[], None]) -> bool:
        with self._lock:
            if self.state != READY or self._manager is None or self._target is None or self._busy:
                return False
            self._busy = True
        try:
            self._set(INSTALLING)
            try:
                self._manager.wait_exit_then_apply_updates(self._target, True, True)
            except Exception as exc:
                log.exception("applying the update failed")
                self._set(ERROR, error=friendly_error(exc))
                return False
            self._set(RESTARTING)
        finally:
            self._busy = False
        try:
            leave()
        except Exception:
            log.exception("leaving for the update failed")
        return True

    def apply_on_exit(self) -> bool:
        if self.state != READY or self._manager is None or self._target is None:
            return False
        try:
            self._manager.wait_exit_then_apply_updates(self._target, True, False)
            return True
        except Exception:
            log.exception("could not schedule the update for exit")
            return False
