from pathlib import Path

from intro import IntroPlayer, kiosk_command


class FakeProcess:
    def __init__(self, ends_at=None, clock=None) -> None:
        self.ends_at = ends_at
        self.clock = clock
        self.terminated = False

    def poll(self):
        if self.terminated:
            return 0
        if self.ends_at is not None and self.clock() >= self.ends_at:
            return 0
        return None

    def terminate(self):
        self.terminated = True

    def wait(self, timeout=None):
        return 0

    def kill(self):
        self.terminated = True


def page(tmp_path):
    folder = tmp_path / "intro"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text("<html></html>")
    (folder / "startup.mp4").write_bytes(b"x")
    return folder / "index.html"


def test_kiosk_command_is_borderless_fullscreen_and_uses_its_own_profile(tmp_path):
    command = kiosk_command(Path("/x/chrome"), page(tmp_path), tmp_path / "p", (1920, 1080))
    assert "--kiosk" in command and "--window-size=1920,1080" in command and "--window-position=0,0" in command
    assert any(part.startswith("--user-data-dir=") for part in command)
    assert "--autoplay-policy=no-user-gesture-required" in command
    assert command[-1].startswith("file://") and command[-1].endswith("index.html")
    assert not any("--app=" in part for part in command)
    edge = kiosk_command(Path("C:/msedge.exe"), page(tmp_path), tmp_path / "p")
    assert "--edge-kiosk-type=fullscreen" in edge


def test_intro_waits_for_the_video_to_end(tmp_path):
    now = {"t": 0.0}
    clock = lambda: now["t"]
    process = FakeProcess(ends_at=11.8, clock=clock)

    def sleep(seconds):
        now["t"] += seconds

    player = IntroPlayer(Path("/x/chrome"), page(tmp_path), tmp_path / "p", popen=lambda *a, **k: process, clock=clock, sleep=sleep)
    assert player.start() is True
    player.wait()
    assert 11.7 < now["t"] < 12.2 and not process.terminated


def test_intro_is_stopped_when_the_player_never_closes(tmp_path):
    now = {"t": 0.0}
    clock = lambda: now["t"]
    process = FakeProcess()

    def sleep(seconds):
        now["t"] += seconds

    player = IntroPlayer(Path("/x/chrome"), page(tmp_path), tmp_path / "p", popen=lambda *a, **k: process, clock=clock, sleep=sleep)
    player.start()
    player.wait()
    assert process.terminated and now["t"] >= 13.2


def test_no_browser_or_missing_files_means_no_intro(tmp_path):
    assert IntroPlayer(None, page(tmp_path), tmp_path / "p").start() is False
    assert IntroPlayer(Path("/x/chrome"), tmp_path / "missing.html", tmp_path / "p").start() is False
    broken = IntroPlayer(Path("/x/chrome"), page(tmp_path), tmp_path / "p", popen=lambda *a, **k: (_ for _ in ()).throw(OSError("no")))
    assert broken.start() is False
    broken.wait()
