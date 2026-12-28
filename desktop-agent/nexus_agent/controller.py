import asyncio
import logging
import random
import time
from datetime import timedelta
from typing import Callable

from nexus_agent.api import ApiClient, ApiError, NetworkError
from nexus_agent.config import AgentConfig
from nexus_agent.detect import Memory
from nexus_agent.hotkeys import HotkeyError, parse_hotkey
<<<<<<< HEAD
from nexus_agent.models import InvalidJob, Job, split_command, validate_command
=======
from nexus_agent.models import InvalidJob, Job, validate_command
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
from nexus_agent.platform.base import ClipboardError, GamePlatform, GameWindow
from nexus_agent.ui.base import AgentUi, CountdownView, ReadyView
from nexus_agent.urls import agent_socket_url
from nexus_agent.ws import AgentSocket, SocketRejected

log = logging.getLogger("nexus_agent")

TICK_SECONDS = 0.1
<<<<<<< HEAD
PASTE_GAP_SECONDS = 0.15
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
GAME_CHECK_SECONDS = 1.0
REFRESH_MARGIN = timedelta(minutes=45)
CALL_RETRIES = 3
SHUTDOWN_DRAIN_SECONDS = 8.0
CLOSE_UNAUTHORIZED = 4401
CLOSE_REPLACED = 4009


<<<<<<< HEAD
PANEL_MEMORY_SECONDS = 900


=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
class AuthLost(Exception):
    pass


class Controller:
    def __init__(
        self,
        config: AgentConfig,
        platform: GamePlatform,
        ui: AgentUi,
        api: ApiClient,
        socket_factory: Callable[[str, str], AgentSocket] | None = None,
        backoff: tuple[float, float] = (1.0, 30.0),
        retry_delay: float = 0.5,
<<<<<<< HEAD
        paste_gap: float = PASTE_GAP_SECONDS,
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    ) -> None:
        self.config = config
        self.platform = platform
        self.ui = ui
        self.api = api
        self.socket_factory = socket_factory or (lambda url, token: AgentSocket(url, token))
        self.backoff = backoff
        self.retry_delay = retry_delay
<<<<<<< HEAD
        self.paste_gap = paste_gap
        self._pasting: set[str] = set()
        self._panel: tuple[int, float] | None = None
        self.hotkey_gap = 0.3
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        self.state = "signed_out"
        self.current: Job | None = None
        self.finished: list[tuple[str, str]] = []
        self._seen: set[str] = set()
        self._queue: asyncio.Queue[Job] = asyncio.Queue()
        self._actions: asyncio.Queue[str] = asyncio.Queue()
        self._stop = asyncio.Event()
        self._shutdown = False
        self._loop: asyncio.AbstractEventLoop | None = None
        self._socket: AgentSocket | None = None
        self._tasks: list[asyncio.Task] = []
        self.session_ended: str | None = None
        self._memory = Memory()

<<<<<<< HEAD
    def send_egg(self, egg: str) -> bool:
        loop = self._loop
        socket = self._socket
        if loop is None or socket is None or self.state != "online" or egg not in ("ghost", "beyond"):
            return False
        asyncio.run_coroutine_threadsafe(self._send_egg(socket, egg), loop)
        return True

    async def _send_egg(self, socket: AgentSocket, egg: str) -> None:
        try:
            await socket.send({"type": "egg", "id": egg})
        except Exception:
            return

=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    def _set_state(self, state: str, detail: str = "") -> None:
        self.state = state
        self.ui.set_connection(state, detail)

    async def login(self, username: str, password: str, code: str = "", resume_key: str = "", local: bool = False):
        if local:
            result = await self.api.local()
        elif resume_key:
            result = await self.api.resume(resume_key)
        elif code:
            result = await self.api.pair(code, True)
        else:
            result = await self.api.login(username, password, True)
        self.session_ended = None
        return result

    def post_action(self, action: str) -> None:
        loop = self._loop
        if loop is None:
            return
        loop.call_soon_threadsafe(self._actions.put_nowait, action)

    def request_shutdown(self) -> None:
        self._shutdown = True
        self.post_action("shutdown")
        loop = self._loop
        if loop is not None:
            loop.call_soon_threadsafe(self._stop.set)

    async def call(self, fn, *args):
        refreshed = False
        attempt = 0
        while True:
            try:
                return await fn(*args)
            except NetworkError:
                attempt += 1
                if attempt >= CALL_RETRIES:
                    raise
                await asyncio.sleep(self.retry_delay)
            except ApiError as exc:
                if exc.status == 401 and not refreshed:
                    refreshed = True
                    try:
                        await self.api.refresh()
                    except (ApiError, NetworkError) as inner:
                        raise AuthLost(str(inner)) from inner
                    continue
                if exc.status == 401:
                    raise AuthLost(exc.detail) from exc
                raise

    async def run(self) -> str:
        self._loop = asyncio.get_running_loop()
        self._stop.clear()
        self._set_state("connecting")
        worker = asyncio.create_task(self._worker())
        refresher = asyncio.create_task(self._refresh_loop())
        watcher = asyncio.create_task(self._stop_watch())
        self._tasks = [worker, refresher, watcher]
        reason = "stopped"
        try:
            reason = await self._connection_loop()
        finally:
            await self._drain_current()
            for task in self._tasks:
                task.cancel()
            await asyncio.gather(*self._tasks, return_exceptions=True)
            if self._socket is not None:
                await self._socket.close()
        if self.session_ended != "signed_out":
            self.session_ended = reason
        reason = self.session_ended
        if reason == "signed_out":
            self._set_state("signed_out", "Your session ended. Sign in again.")
        elif reason == "replaced":
            self._set_state("replaced", "Another copy of the agent signed in with this account.")
        else:
            self._set_state("signed_out")
        return reason

    async def _stop_watch(self) -> None:
        await self._stop.wait()
        if self._socket is not None:
            await self._socket.close()

    async def _drain_current(self) -> None:
        if not self._shutdown:
            return
        loop = asyncio.get_running_loop()
        end = loop.time() + SHUTDOWN_DRAIN_SECONDS
        while self.current is not None and loop.time() < end:
            await asyncio.sleep(0.05)

    async def _connection_loop(self) -> str:
        delay = self.backoff[0]
        while not self._stop.is_set():
            socket = None
            try:
                token = self.api.token
                if not token:
                    return "signed_out"
                socket = self.socket_factory(agent_socket_url(self.config.server_url), token)
                self._socket = socket
                await socket.open()
                self._set_state("online")
                delay = self.backoff[0]
                await self._catch_up()
                async for message in socket.messages():
                    self._on_message(message)
            except AuthLost:
                return "signed_out"
            except SocketRejected as exc:
                if exc.code == CLOSE_REPLACED:
                    return "replaced"
                if exc.code == CLOSE_UNAUTHORIZED:
                    try:
                        await self.api.refresh()
                    except ApiError as inner:
                        if inner.status == 401:
                            return "signed_out"
                    except NetworkError:
                        pass
            except (OSError, asyncio.TimeoutError, NetworkError, ApiError) as exc:
                log.info("connection problem: %s", type(exc).__name__)
            except Exception as exc:
                if self._stop.is_set():
                    break
                log.warning("socket error: %s", type(exc).__name__)
            finally:
                if socket is not None:
                    await socket.close()
            if self._stop.is_set():
                break
            self._set_state("reconnecting", "Connection lost. Trying again.")
            await self._interruptible_sleep(delay * (0.75 + random.random() * 0.5))
            delay = min(delay * 2, self.backoff[1])
        return "stopped"

    async def _interruptible_sleep(self, seconds: float) -> None:
        try:
            await asyncio.wait_for(self._stop.wait(), timeout=seconds)
        except asyncio.TimeoutError:
            return

    async def _refresh_loop(self) -> None:
        while True:
            await asyncio.sleep(60)
            expires = self.api.expires_at
            if expires is None or self.api.server_now() < expires - REFRESH_MARGIN:
                continue
            try:
                await self.api.refresh()
            except ApiError as exc:
                if exc.status == 401:
                    self.request_shutdown()
                    return
            except NetworkError:
                continue

    async def _catch_up(self) -> None:
        jobs = await self.call(self.api.list_jobs)
        for job in jobs:
            if job.id in self._seen:
                continue
            if job.status == "queued":
                self._enqueue(job)
            elif job.agent_id == self.config.agent_id and job.status in ("claimed", "countdown", "preparing", "prepared"):
                self._seen.add(job.id)
                await self._quiet_fail(job, "agent_restarted", "The desktop agent restarted before this broadcast finished. Check the game and send it again if needed.")

    async def _quiet_fail(self, job: Job, code: str, detail: str) -> None:
        try:
            await self.call(self.api.fail, job.id, code, detail)
        except (ApiError, NetworkError, AuthLost):
            return

    def _enqueue(self, job: Job) -> None:
        if job.id in self._seen:
            return
        self._seen.add(job.id)
        self._queue.put_nowait(job)

    def _on_message(self, message: dict) -> None:
        kind = message.get("type")
        data = message.get("data")
        if not isinstance(kind, str) or not isinstance(data, dict):
            return
        try:
            job = Job.from_api(data)
        except InvalidJob:
            return
        if kind == "job.available":
            if job.status == "queued":
                self._enqueue(job)
            return
        current = self.current
        if current is not None and job.id == current.id and kind in ("job.cancelled", "job.failed", "job.confirmed"):
            self.post_action(f"remote:{kind}:{job.detail or ''}")

    async def _worker(self) -> None:
        while True:
            job = await self._queue.get()
            self.current = job
            self._actions = asyncio.Queue()
            try:
                await self._handle(job)
            except AuthLost:
                self.request_shutdown()
                self.session_ended = "signed_out"
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                log.exception("job %s crashed: %s", job.id, type(exc).__name__)
                self.ui.notify("Something went wrong with this broadcast. It was not sent.", "error")
                await self._quiet_fail(job, "internal_error", f"Agent error: {type(exc).__name__}")
            finally:
                self.current = None
                self.ui.close_countdown()
                self.ui.close_ready()

    def _done(self, job: Job, outcome: str) -> None:
        self.finished.append((job.id, outcome))

    def _game(self) -> GameWindow | None:
        try:
            found = self.platform.find_game()
        except Exception:
            found = None
        still = getattr(self.platform, "still_running", None) or (lambda window: False)
        return self._memory.update(found, time.monotonic(), still)

    async def _handle(self, job: Job) -> None:
        if self._shutdown:
            return
        if job.expires_at is not None and self.api.server_now() > job.expires_at:
            self._done(job, "stale")
            return
        try:
            claimed = await self.call(self.api.claim, job.id)
        except ApiError as exc:
            log.info("claim refused for %s: %s", job.id, exc.status)
            self._done(job, "claim_refused")
            return
        except NetworkError:
            self._done(job, "claim_failed")
            return
        job = claimed
        self.current = job
        try:
            validate_command(job.command)
        except InvalidJob as exc:
            await self._quiet_fail(job, "invalid_job", str(exc))
            self.ui.notify("A broadcast had an unusable command and was not prepared.", "error")
            self._done(job, "invalid")
            return
<<<<<<< HEAD
        game = self._game() or GameWindow(0, "", 0, "")
=======
        game = self._game()
        if game is None:
            await self._quiet_fail(job, "no_game_window", "The Roblox window was not found. Open the game and send again.")
            self.ui.notify("Roblox isn't open, so the broadcast was not prepared.", "error")
            self._done(job, "no_game_window")
            return
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        try:
            started = await self.call(self.api.countdown, job.id)
        except ApiError:
            self._done(job, "countdown_refused")
            return
        except NetworkError:
            await self._quiet_fail(job, "connection_lost", "Could not reach the server to start the countdown.")
            self._done(job, "connection_lost")
            return
        job = started
        self.current = job
        outcome = await self._countdown(job, game)
        if outcome != "finished":
            self._done(job, outcome)
            return
        await self._prepare_and_wait(job, game)

    def _remaining(self, job: Job) -> float:
        ends = job.countdown_ends_at
        if ends is None:
            return float(job.countdown_seconds)
        return max(0.0, (ends - self.api.server_now()).total_seconds())

    async def _countdown(self, job: Job, game: GameWindow) -> str:
        view = CountdownView(
            job_id=job.id,
            message=job.message,
            command=job.command,
            total_seconds=job.countdown_seconds,
            game_title=game.title,
        )
        self.ui.show_countdown(view, lambda: self.post_action("cancel"))
        last_check = 0.0
        loop = asyncio.get_running_loop()
        try:
            while True:
                remaining = self._remaining(job)
                self.ui.update_countdown(remaining)
                if remaining <= 0:
                    return "finished"
                try:
                    action = await asyncio.wait_for(self._actions.get(), timeout=min(TICK_SECONDS, remaining))
                except asyncio.TimeoutError:
                    action = None
                if action == "cancel":
                    await self._cancel_remote(job, "operator")
                    self.ui.notify("Broadcast cancelled. Nothing was sent.", "info")
                    return "cancelled"
                if action == "shutdown":
                    await self._cancel_remote(job, "shutdown")
                    return "shutdown"
                if action and action.startswith("remote:"):
                    self.ui.notify("This broadcast was cancelled from the web app.", "info")
                    return "cancelled_remote"
                now = loop.time()
                if now - last_check >= GAME_CHECK_SECONDS:
                    last_check = now
<<<<<<< HEAD
                    if game.handle and self._game() is None:
=======
                    if self._game() is None:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
                        await self._cancel_remote(job, "game_closed")
                        self.ui.notify("Roblox closed during the countdown. Broadcast cancelled.", "error")
                        return "game_closed"
        finally:
            self.ui.close_countdown()

    async def _cancel_remote(self, job: Job, reason: str) -> None:
        for _ in range(CALL_RETRIES):
            try:
                await self.api.cancel(job.id, reason)
                return
            except ApiError as exc:
                if exc.status == 401:
                    try:
                        await self.api.refresh()
                        continue
                    except (ApiError, NetworkError):
                        return
                return
            except NetworkError:
                await asyncio.sleep(self.retry_delay)

    async def _prepare_and_wait(self, job: Job, game: GameWindow) -> None:
        try:
            job = await self.call(self.api.prepare, job.id)
        except ApiError as exc:
            self.ui.notify(f"The server did not allow this broadcast to continue: {exc.detail}", "error")
            self._done(job, "prepare_refused")
            return
        except NetworkError:
            await self._quiet_fail(job, "connection_lost", "Lost the connection after the countdown. Nothing was copied.")
            self.ui.notify("Lost the connection after the countdown. Nothing was copied or sent.", "error")
            self._done(job, "connection_lost")
            return
        self.current = job
        if self._shutdown:
            await self._quiet_fail(job, "agent_shutdown", "The agent closed before preparing the command.")
            self._done(job, "shutdown")
            return
<<<<<<< HEAD
        window = self._game() or game
=======
        window = self._game()
        if window is None:
            await self._quiet_fail(job, "no_game_window", "The Roblox window closed before the command could be prepared.")
            self.ui.notify("Roblox closed before the command was prepared.", "error")
            self._done(job, "no_game_window")
            return
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        try:
            previous = self.platform.get_clipboard()
        except Exception:
            previous = None
        try:
            self.platform.set_clipboard(job.command)
        except (ClipboardError, Exception) as exc:
            await self._quiet_fail(job, "clipboard_failed", str(exc) or "Could not use the clipboard")
            self.ui.notify("The clipboard could not be used. Nothing was prepared.", "error")
            self._done(job, "clipboard_failed")
            return
<<<<<<< HEAD
        self._pasting = set()
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        try:
            await self._finish_prepared(job, window, previous)
        finally:
            self._restore_clipboard(job.command, previous)

    def _restore_clipboard(self, command: str, previous: str | None) -> None:
        try:
<<<<<<< HEAD
            if self.platform.get_clipboard() not in {command, *self._pasting}:
=======
            if self.platform.get_clipboard() != command:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
                return
            if previous is None:
                self.platform.clear_clipboard()
            else:
                self.platform.set_clipboard(previous)
        except Exception:
            return

    async def _finish_prepared(self, job: Job, window: GameWindow, previous: str | None) -> None:
        focused = False
<<<<<<< HEAD
        if self.config.focus_game and window.handle:
=======
        if self.config.focus_game:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            try:
                focused = bool(self.platform.focus(window))
            except Exception:
                focused = False
        pasted = False
        if focused and self.config.auto_paste:
<<<<<<< HEAD
            pasted = await self._try_auto_paste(job.command, window)
        report = {
            "windowFound": bool(window.handle),
=======
            pasted = self._try_auto_paste()
        report = {
            "windowFound": True,
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            "focused": focused,
            "clipboardSet": True,
            "pasted": pasted,
            "mode": "auto_paste" if pasted else "manual",
            "windowTitle": window.title[:120],
        }
        try:
            prepared = await self.call(self.api.prepared, job.id, report)
        except ApiError as exc:
            self.ui.notify(f"The server no longer wants this broadcast: {exc.detail}", "error")
            self._done(job, "prepared_refused")
            return
        except NetworkError:
            await self._quiet_fail(job, "connection_lost", "Lost the connection while preparing the command.")
            self.ui.notify("Lost the connection while preparing. The command is not confirmed as sent.", "error")
            self._done(job, "connection_lost")
            return
        self.current = prepared
        deadline = prepared.confirm_deadline
        wait_seconds = 600 if deadline is None else max(1, int((deadline - self.api.server_now()).total_seconds()))
<<<<<<< HEAD
        if job.auto and pasted:
            sent = await self._auto_send(job)
            self._done(job, sent)
            return
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        view = ReadyView(
            job_id=job.id,
            command=job.command,
            focused=focused,
            pasted=pasted,
            deadline_seconds=wait_seconds,
            game_title=window.title,
        )
        self.ui.show_ready(view, lambda: self.post_action("confirm"), lambda: self.post_action("discard"))
        try:
            outcome = await self._await_confirmation(prepared, wait_seconds)
        finally:
            self.ui.close_ready()
        self._done(job, outcome)

<<<<<<< HEAD
    async def _auto_send(self, job: Job) -> str:
        try:
            entered = bool(self.platform.press_enter())
        except Exception:
            entered = False
        if not entered:
            await self._quiet_fail(job, "enter_failed", "The agent could not press Enter in the game.")
            self.ui.notify("Could not press Enter. The repeat was not sent.", "error")
            return "enter_failed"
        try:
            await self.call(self.api.confirm, job.id)
        except (ApiError, NetworkError):
            self.ui.notify("Could not record the repeat. Check History.", "error")
            return "confirm_failed"
        self.ui.notify("Repeat broadcast sent automatically. Nexus Connect cannot verify it in game.", "info")
        return "auto_sent"

    def reset_panel(self) -> None:
        self._panel = None

    def _panel_is_open(self, window: GameWindow) -> bool:
        if not self.config.remember_panel or self._panel is None:
            return False
        handle, stamp = self._panel
        return handle == window.handle and time.monotonic() - stamp < PANEL_MEMORY_SECONDS

    async def _try_auto_paste(self, command: str, window: GameWindow) -> bool:
        try:
            keys = parse_hotkey(self.config.panel_hotkey)
        except HotkeyError:
            keys = []
        try:
            if keys and not self._panel_is_open(window):
                if not self.platform.press_hotkey(keys):
                    self._panel = None
                    return False
                self._panel = (window.handle, time.monotonic())
                await asyncio.sleep(self.hotkey_gap)
            elif keys:
                self._panel = (window.handle, time.monotonic())
            for index, part in enumerate(split_command(command)):
                if index:
                    await asyncio.sleep(self.paste_gap)
                self.platform.set_clipboard(part)
                self._pasting.add(part)
                if not self.platform.paste():
                    self._reset_clipboard(command)
                    return False
            self._reset_clipboard(command)
            return True
        except Exception:
            self._panel = None
            self._reset_clipboard(command)
            return False

    def _reset_clipboard(self, command: str) -> None:
        try:
            self.platform.set_clipboard(command)
        except Exception:
            return

=======
    def _try_auto_paste(self) -> bool:
        try:
            parts = parse_hotkey(self.config.panel_hotkey)
        except HotkeyError:
            parts = []
        try:
            if parts and not self.platform.press_hotkey(parts):
                return False
            return bool(self.platform.paste())
        except Exception:
            return False

>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    async def _await_confirmation(self, job: Job, wait_seconds: int) -> str:
        loop = asyncio.get_running_loop()
        end = loop.time() + wait_seconds
        while True:
            left = end - loop.time()
            if left <= 0:
                self.ui.notify("Timed out waiting for you. The broadcast is not confirmed as sent.", "error")
                return "confirm_timeout"
            try:
                action = await asyncio.wait_for(self._actions.get(), timeout=min(left, 1.0))
            except asyncio.TimeoutError:
                continue
            if action == "confirm":
                try:
                    await self.call(self.api.confirm, job.id)
                except (ApiError, NetworkError) as exc:
                    self.ui.notify("Could not tell the server you ran it. Check History.", "error")
                    log.info("confirm failed: %s", type(exc).__name__)
                    return "confirm_failed"
                self.ui.notify("Recorded as sent by you. Nexus Connect cannot verify it in game.", "info")
                return "confirmed"
            if action == "discard":
                await self._cancel_remote(job, "operator")
                self.ui.notify("Discarded. The command was not marked as sent.", "info")
                return "discarded"
            if action == "shutdown":
                await self._quiet_fail(job, "agent_shutdown", "The agent closed before you confirmed this command.")
                return "shutdown"
            if action.startswith("remote:"):
                return "remote_ended"
