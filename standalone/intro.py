import logging
import subprocess
import time
from pathlib import Path
from typing import Callable

log = logging.getLogger("nexus.intro")

INTRO_SECONDS = 11.8
EXTRA_SECONDS = 1.5


def kiosk_command(browser: Path, page: Path, profile: Path, screen: tuple[int, int] | None = None) -> list[str]:
    command = [
        str(browser),
        f"--user-data-dir={profile}",
        "--kiosk",
        "--autoplay-policy=no-user-gesture-required",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-features=Translate,msEdgeSplashScreen",
        "--disable-infobars",
        "--disable-session-crashed-bubble",
        "--hide-scrollbars",
    ]
    if screen is not None:
        width, height = screen
        command += ["--window-position=0,0", f"--window-size={width},{height}", "--force-device-scale-factor=1"]
    if "edge" in browser.name.lower():
        command.append("--edge-kiosk-type=fullscreen")
    command.append(page.resolve().as_uri())
    return command


class IntroPlayer:
    def __init__(
        self,
        browser: Path | None,
        page: Path,
        profile: Path,
        seconds: float = INTRO_SECONDS,
        popen: Callable = subprocess.Popen,
        screen: tuple[int, int] | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.browser = browser
        self.page = page
        self.profile = profile
        self.seconds = seconds
        self.popen = popen
        self.screen = screen
        self.clock = clock
        self.sleep = sleep
        self.process = None
        self.started_at = 0.0

    def start(self) -> bool:
        if self.browser is None or not self.page.is_file() or not (self.page.parent / "startup.mp4").is_file():
            return False
        try:
            self.profile.mkdir(parents=True, exist_ok=True)
            self.process = self.popen(
                kiosk_command(self.browser, self.page, self.profile, self.screen),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            log.exception("could not start the intro")
            self.process = None
            return False
        self.started_at = self.clock()
        return True

    def wait(self) -> None:
        process = self.process
        if process is None:
            return
        limit = self.started_at + self.seconds + EXTRA_SECONDS
        while self.clock() < limit:
            if process.poll() is not None:
                return
            self.sleep(0.1)
        self.stop()

    def stop(self) -> None:
        process = self.process
        self.process = None
        if process is None or process.poll() is not None:
            return
        try:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
        except OSError:
            pass
