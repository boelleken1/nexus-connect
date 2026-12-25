import logging
import threading
import time
from typing import Callable, Protocol

log = logging.getLogger("nexus_agent")

WAITING = "waiting"
STARTING = "starting"
ACTIVE = "active"
STOPPING = "stopping"
ERROR = "error"
BLOCKED = "blocked"

LIVE_STATES = (STARTING, ACTIVE, ERROR, BLOCKED)


class Session(Protocol):
    def auto_start(self) -> bool: ...

    def stop_session(self) -> None: ...

    def is_running(self) -> bool: ...


class RobloxSupervisor:
    def __init__(
        self,
        session: Session,
        roblox_running: Callable[[], bool],
        on_state: Callable[[str, str], None] | None = None,
        lock=None,
        poll: float = 2.0,
        grace: float = 6.0,
        backoff: tuple[float, float] = (3.0, 60.0),
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.session = session
        self.roblox_running = roblox_running
        self.on_state = on_state
        self.lock = lock
        self.poll = poll
        self.grace = grace
        self.backoff = backoff
        self.clock = clock
        self.state = WAITING
        self.detail = "Waiting for Roblox"
        self.failures = 0
        self._retry_at = 0.0
        self._gone_since: float | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._mutex = threading.Lock()

    def _set(self, state: str, detail: str) -> None:
        changed = (state, detail) != (self.state, self.detail)
        self.state = state
        self.detail = detail
        if changed and self.on_state is not None:
            try:
                self.on_state(state, detail)
            except Exception:
                log.exception("State callback failed")

    def _delay(self) -> float:
        first, last = self.backoff
        return min(last, first * (2 ** max(0, self.failures - 1)))

    def _fail(self, now: float, detail: str) -> None:
        self.failures += 1
        self._retry_at = now + self._delay()
        self._release()
        self._set(ERROR, detail)

    def _release(self) -> None:
        if self.lock is not None:
            self.lock.release()

    def _activate(self, now: float) -> None:
        self._set(STARTING, "Roblox found. Starting the agent")
        if self.lock is not None and not self.lock.acquire():
            self._fail(now, "Another Nexus agent is already running on this computer")
            return
        try:
            started = self.session.auto_start()
        except Exception as exc:
            log.exception("Agent start failed")
            self._fail(now, f"The agent could not start ({type(exc).__name__}). Trying again")
            return
        if not started:
            self._release()
            self._retry_at = now + self.backoff[1]
            self._set(BLOCKED, "The agent needs a pairing code for this server")
            return
        self.failures = 0
        self._set(ACTIVE, "Roblox found. The agent is running")

    def _deactivate(self) -> None:
        self._set(STOPPING, "Roblox closed. Stopping the agent")
        try:
            self.session.stop_session()
        except Exception:
            log.exception("Agent stop failed")
        self._release()
        self.failures = 0
        self._set(WAITING, "Waiting for Roblox")

    def step(self) -> None:
        with self._mutex:
            now = self.clock()
            try:
                present = bool(self.roblox_running())
            except Exception:
                present = False
            if present:
                self._gone_since = None
                if self.state == WAITING:
                    self._activate(now)
                elif self.state in (ERROR, BLOCKED):
                    if now >= self._retry_at:
                        self._activate(now)
                elif self.state in (STARTING, ACTIVE) and not self.session.is_running():
                    self._fail(now, "The agent stopped unexpectedly. Restarting")
                return
            if self.state == WAITING:
                return
            if self._gone_since is None:
                self._gone_since = now
            if now - self._gone_since >= self.grace:
                self._gone_since = None
                self._deactivate()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.step()
            except Exception:
                log.exception("Supervisor step failed")
            self._stop.wait(self.poll)

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="nexus-roblox-supervisor", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=3.0)
        with self._mutex:
            if self.state != WAITING:
                self._deactivate()
