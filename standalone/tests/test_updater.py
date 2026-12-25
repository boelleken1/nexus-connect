import threading
import time
from types import SimpleNamespace

import pytest

import updater as up
from shell import Shell


class Release:
    def __init__(self, version="1.2.0", notes="Fixes") -> None:
        self.Version = version
        self.NotesMarkdown = notes


class Info:
    def __init__(self, version="1.2.0") -> None:
        self.TargetFullRelease = Release(version)


class FakeManager:
    def __init__(self, info=None, pending=None) -> None:
        self.info = info
        self.pending = pending
        self.check_error: Exception | None = None
        self.download_errors: list[Exception] = []
        self.downloads = 0
        self.applied: list[tuple] = []
        self.apply_error: Exception | None = None
        self.order: list[str] = []

    def check_for_updates(self):
        if self.check_error:
            raise self.check_error
        return self.info

    def get_update_pending_restart(self):
        return self.pending

    def download_updates(self, info, callback=None):
        self.downloads += 1
        if self.download_errors:
            raise self.download_errors.pop(0)
        if callback:
            for value in (10, 55, 100):
                callback(value)

    def wait_exit_then_apply_updates(self, target, silent=False, restart=True, restart_args=None):
        self.order.append("apply")
        if self.apply_error:
            raise self.apply_error
        self.applied.append((target, silent, restart))


def make(manager, changes=None):
    sleeps: list[float] = []
    updater = up.Updater("https://github.com/o/r", "1.0.0", lambda: manager, on_change=(changes.append if changes is not None else None), sleep=sleeps.append)
    return updater, sleeps


def test_latest_version_is_reported():
    updater, _ = make(FakeManager())
    assert updater.check() == up.LATEST
    snap = updater.snapshot()
    assert snap["label"] == "You're running the latest version" and snap["canInstall"] is False


def test_available_update_is_downloaded_with_progress_then_ready():
    changes: list[dict] = []
    updater, _ = make(FakeManager(info=Info()), changes)
    assert updater.check() == up.READY
    states = [c["state"] for c in changes]
    assert states[:3] == [up.CHECKING, up.AVAILABLE, up.DOWNLOADING]
    assert [c["progress"] for c in changes if c["state"] == up.DOWNLOADING][-1] == 100
    assert 55 in [c["progress"] for c in changes]
    snap = updater.snapshot()
    assert snap["version"] == "1.2.0" and snap["canInstall"] is True and snap["notes"] == "Fixes"


def test_download_is_retried_then_succeeds():
    manager = FakeManager(info=Info())
    manager.download_errors = [OSError("connection reset"), OSError("timed out")]
    updater, sleeps = make(manager)
    assert updater.check() == up.READY
    assert manager.downloads == 3 and sleeps == [2.0, 6.0]


def test_failed_download_is_not_installable_and_says_why():
    manager = FakeManager(info=Info())
    manager.download_errors = [OSError("connection reset")] * 3
    updater, _ = make(manager)
    assert updater.check() == up.ERROR
    snap = updater.snapshot()
    assert snap["canInstall"] is False and "internet" in snap["error"]
    assert updater.install(lambda: None) is False


def test_connection_error_on_check_is_friendly():
    manager = FakeManager()
    manager.check_error = RuntimeError("error sending request: dns error")
    updater, _ = make(manager)
    assert updater.check() == up.ERROR
    assert "GitHub" in updater.snapshot()["error"]


def test_running_outside_an_installed_app_is_unavailable_not_an_error():
    manager = FakeManager()
    manager.check_error = RuntimeError("Application is not properly installed")
    updater, _ = make(manager)
    assert updater.check() == up.UNAVAILABLE
    assert updater.snapshot()["canCheck"] is False


def test_install_applies_then_restarts_the_app():
    manager = FakeManager(info=Info())
    updater, _ = make(manager)
    updater.check()
    left: list[str] = []
    assert updater.install(lambda: left.append("bye")) is True
    assert manager.applied and manager.applied[0][1:] == (True, True)
    assert left == ["bye"] and updater.state == up.RESTARTING


def test_failed_install_keeps_the_app_running():
    manager = FakeManager(info=Info())
    manager.apply_error = RuntimeError("access denied")
    updater, _ = make(manager)
    updater.check()
    left: list[str] = []
    assert updater.install(lambda: left.append("bye")) is False
    assert left == [] and updater.state == up.ERROR


def test_interrupted_update_is_found_again_as_ready():
    updater, _ = make(FakeManager(pending=Release("1.3.0")))
    assert updater.check() == up.READY
    assert updater.snapshot()["version"] == "1.3.0"


def test_ready_update_is_applied_silently_when_the_app_quits():
    manager = FakeManager(info=Info())
    updater, _ = make(manager)
    updater.check()
    assert updater.apply_on_exit() is True
    assert manager.applied[-1][1:] == (True, False)
    fresh, _ = make(FakeManager())
    assert fresh.apply_on_exit() is False


def test_start_check_runs_in_the_background_and_ignores_double_clicks():
    gate = threading.Event()

    class Slow(FakeManager):
        def check_for_updates(self):
            gate.wait(5)
            return None

    updater, _ = make(Slow())
    assert updater.start_check() is True
    assert updater.start_check() is False
    gate.set()
    end = time.time() + 5
    while updater.state != up.LATEST and time.time() < end:
        time.sleep(0.02)
    assert updater.state == up.LATEST


def test_shell_reports_state_installs_and_switches_servers():
    manager = FakeManager(info=Info())
    updater, _ = make(manager)
    left: list[str] = []
    switched: list[str] = []
    shell = Shell(updater, "1.0.0", leave=lambda: left.append("x"), switch=switched.append, normalize=lambda v: v.strip().rstrip("/"), sleep=lambda s: None)
    shell.set_agent("active", "running")
    snap = shell.snapshot()
    assert snap["agent"] == {"state": "active", "detail": "running"} and snap["version"] == "1.0.0"
    updater.check()
    shell.install_update()
    end = time.time() + 5
    while not left and time.time() < end:
        time.sleep(0.02)
    assert left == ["x"]
    assert shell.join_server(" http://friend.example:8080/ ") is True
    end = time.time() + 5
    while not switched and time.time() < end:
        time.sleep(0.02)
    assert switched == ["http://friend.example:8080"]
    assert Shell(updater, "1", leave=lambda: None).join_server("x") is False


@pytest.mark.parametrize("text,fragment", [("HTTP 403 rate limit", "limiting"), ("404 not found", "No release"), ("sha256 mismatch", "damaged")])
def test_friendly_errors(text, fragment):
    assert fragment in up.friendly_error(RuntimeError(text))


def test_real_velopack_package_is_importable_and_reports_not_installed():
    velopack = pytest.importorskip("velopack")
    updater = up.Updater("https://github.com/o/r", "1.0.0")
    assert updater.check() in (up.UNAVAILABLE, up.ERROR)
    assert hasattr(velopack, "UpdateManager")
