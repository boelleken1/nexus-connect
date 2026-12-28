import asyncio
<<<<<<< HEAD
import threading
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
import time
import uuid

import httpx
import pytest

from conftest import USER_PASSWORD
from fakes import FakePlatform, FakeUi
from nexus_agent import __version__
from nexus_agent.api import ApiClient, ApiError
from nexus_agent.config import AgentConfig
from nexus_agent.controller import Controller


class Agent:
    def __init__(self, world, username=None, platform=None, ui=None, agent_id=None, **config) -> None:
        self.world = world
        self.username = username or world.username
        self.platform = platform or FakePlatform()
        self.ui = ui or FakeUi()
        self.config = AgentConfig(server_url=world.url, agent_id=agent_id or str(uuid.uuid4()), **config)
        self.api = ApiClient(world.url, self.config.agent_id, "TESTPC", __version__)
        self.controller = Controller(self.config, self.platform, self.ui, self.api, backoff=(0.1, 0.4), retry_delay=0.05)
        self.task: asyncio.Task | None = None
        self.reason: str | None = None

    async def start(self) -> "Agent":
        await self.controller.login(self.username, USER_PASSWORD)
        self.task = asyncio.create_task(self.controller.run())
        await self.until(lambda: self.controller.state == "online")
        return self

    async def until(self, predicate, timeout: float = 15.0) -> None:
        end = time.time() + timeout
        while time.time() < end:
            if predicate():
                return
            await asyncio.sleep(0.05)
        raise AssertionError("condition not reached in time")

    async def status(self, broadcast_id: str, wanted: set[str], timeout: float = 20.0) -> dict:
        return await asyncio.to_thread(self.world.wait_status, broadcast_id, wanted, timeout)

    async def stop(self) -> None:
        self.controller.request_shutdown()
        if self.task is not None:
            self.reason = await asyncio.wait_for(self.task, timeout=15)
        await self.api.aclose()


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, timeout=90))


def test_happy_path_prepares_then_operator_confirms(world):
    async def scenario():
        agent = await Agent(world).start()
        agent.ui.auto["ready"] = lambda ui: asyncio.get_running_loop().call_later(0.3, ui.on_confirm)
        broadcast = await asyncio.to_thread(world.send, "restart in five minutes")
        prepared_seen = {}

        def snapshot():
            prepared_seen.update(world.get(broadcast["id"]))

        await agent.until(lambda: agent.ui.ready_open)
        await asyncio.to_thread(snapshot)
        assert prepared_seen["status"] == "prepared"
        assert prepared_seen.get("sentAt") is None
        assert agent.platform.clipboard == "TESTCMD restart in five minutes"
        assert agent.platform.focus_calls == 1
        view = agent.ui.readies[0]
        assert view.focused and not view.pasted
        assert agent.platform.pastes == 0 and agent.platform.hotkeys == []
        final = await agent.status(broadcast["id"], {"sent"})
        assert final["deliveryMode"] == "agent-operator"
        assert final["sentAt"]
        await agent.until(lambda: agent.platform.clipboard == "my own clipboard text")
        await agent.until(lambda: len(agent.controller.finished) == 1)
        assert agent.controller.finished[0][1] == "confirmed"
        assert agent.ui.remaining and agent.ui.remaining[0] <= 2.05
        await agent.stop()

    run(scenario())


def test_cancel_button_during_countdown_stops_everything(world):
    async def scenario():
        agent = await Agent(world).start()
        agent.ui.auto["countdown"] = lambda ui: asyncio.get_running_loop().call_later(0.4, ui.on_cancel)
        broadcast = await asyncio.to_thread(world.send)
        final = await agent.status(broadcast["id"], {"cancelled", "failed", "sent", "prepared"})
        assert final["status"] == "cancelled"
        await agent.until(lambda: len(agent.controller.finished) == 1)
        assert agent.controller.finished[0][1] == "cancelled"
        assert agent.platform.set_calls == []
        assert agent.platform.focus_calls == 0
        assert not agent.ui.ready_open and not agent.ui.countdown_open
        await asyncio.sleep(2.5)
        assert (await asyncio.to_thread(world.get, broadcast["id"]))["status"] == "cancelled"
        assert agent.platform.set_calls == []
        await agent.stop()

    run(scenario())


def test_web_cancel_during_countdown_closes_window(world):
    async def scenario():
        agent = await Agent(world).start()
        broadcast = await asyncio.to_thread(world.send)
        await agent.until(lambda: agent.ui.countdown_open)
        response = await asyncio.to_thread(world.cancel, broadcast["id"])
        assert response.status_code in (200, 202, 204), response.text
        await agent.until(lambda: len(agent.controller.finished) == 1)
        assert agent.controller.finished[0][1] in ("cancelled_remote", "prepare_refused")
        assert agent.platform.set_calls == []
        assert not agent.ui.countdown_open
        final = await agent.status(broadcast["id"], {"cancelled"})
        assert final["status"] == "cancelled"
        await agent.stop()

    run(scenario())


<<<<<<< HEAD
def test_no_game_window_still_copies_but_never_focuses_or_pastes(world):
=======
def test_no_game_window_fails_without_touching_clipboard(world):
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    async def scenario():
        agent = await Agent(world, platform=FakePlatform(game=False)).start()
        broadcast = await asyncio.to_thread(world.send)
        final = await agent.status(broadcast["id"], {"failed", "sent", "prepared"})
<<<<<<< HEAD
        assert final["status"] == "prepared"
        assert agent.platform.focus_calls == 0
        assert agent.platform.set_calls
=======
        assert final["status"] == "failed"
        assert agent.platform.set_calls == [] and agent.platform.focus_calls == 0
        assert agent.ui.countdowns == []
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        await agent.stop()

    run(scenario())


def test_game_closing_during_countdown_cancels(world):
    async def scenario():
        agent = await Agent(world).start()
        agent.ui.auto["countdown"] = lambda ui: asyncio.get_running_loop().call_later(0.3, lambda: setattr(agent.platform, "window", None))
        broadcast = await asyncio.to_thread(world.send)
        final = await agent.status(broadcast["id"], {"cancelled", "failed", "prepared", "sent"})
        assert final["status"] in ("cancelled", "failed")
        assert agent.platform.set_calls == []
        await agent.stop()

    run(scenario())


def test_clipboard_failure_fails_and_is_not_sent(world):
    async def scenario():
        platform = FakePlatform()
        platform.fail_clipboard = True
        agent = await Agent(world, platform=platform).start()
        broadcast = await asyncio.to_thread(world.send)
        final = await agent.status(broadcast["id"], {"failed", "sent", "prepared"})
        assert final["status"] == "failed"
        assert platform.focus_calls == 0
        assert not agent.ui.ready_open
        assert any("clipboard" in text.lower() for _, text in agent.ui.notes)
        await agent.stop()

    run(scenario())


def test_focus_failure_still_prepares_for_manual_paste(world):
    async def scenario():
        platform = FakePlatform()
        platform.focus_ok = False
        agent = await Agent(world, platform=platform).start()
        agent.ui.auto["ready"] = lambda ui: asyncio.get_running_loop().call_later(0.2, ui.on_discard)
        broadcast = await asyncio.to_thread(world.send)
        await agent.until(lambda: len(agent.ui.readies) == 1)
        assert agent.ui.readies[0].focused is False
        final = await agent.status(broadcast["id"], {"cancelled", "failed", "sent"})
        assert final["status"] == "cancelled"
        assert final.get("sentAt") is None
        await agent.until(lambda: platform.clipboard == "my own clipboard text")
        await agent.stop()

    run(scenario())


def test_auto_paste_is_off_by_default_and_never_presses_enter_when_on(world):
    async def scenario():
        agent = await Agent(world, auto_paste=True, panel_hotkey="ctrl+shift+p").start()
        agent.ui.auto["ready"] = lambda ui: asyncio.get_running_loop().call_later(0.2, ui.on_discard)
        broadcast = await asyncio.to_thread(world.send)
        await agent.until(lambda: len(agent.ui.readies) == 1)
        assert agent.ui.readies[0].pasted is True
        assert agent.platform.hotkeys == [["ctrl", "shift", "p"]]
        assert agent.platform.pastes == 1
        flat = [part for combo in agent.platform.hotkeys for part in combo]
        assert "enter" not in flat
        status = await agent.status(broadcast["id"], {"cancelled", "sent", "failed"})
        assert status["status"] == "cancelled"
        await agent.stop()

    run(scenario())


def test_duplicate_job_events_are_processed_once(world):
    async def scenario():
        agent = await Agent(world).start()
        agent.ui.auto["ready"] = lambda ui: asyncio.get_running_loop().call_later(0.2, ui.on_confirm)
        broadcast = await asyncio.to_thread(world.send)
        job_id = f"{broadcast['id']}:1"
        await agent.status(broadcast["id"], {"sent"})
        await agent.until(lambda: len(agent.controller.finished) == 1)
        jobs = await agent.api.list_jobs()
        replay = {"type": "job.available", "data": {"id": job_id, "broadcastId": broadcast["id"], "message": "hello players", "command": "TESTCMD hello players", "status": "queued", "attempt": 1, "countdownSeconds": 2}}
        for _ in range(3):
            agent.controller._on_message(replay)
        await asyncio.sleep(1.0)
        assert len(agent.controller.finished) == 1
        assert agent.platform.set_calls.count("TESTCMD hello players") == 1
        assert jobs == []
        await agent.stop()

    run(scenario())


def test_jobs_never_reach_another_users_agent(world):
    async def scenario():
        other_name = f"other{world.tag}"
<<<<<<< HEAD
        await asyncio.to_thread(world.make_user, other_name, "user")
=======
        await asyncio.to_thread(world.make_user, other_name, "broadcaster")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        mine = await Agent(world).start()
        theirs = await Agent(world, username=other_name).start()
        broadcast = await asyncio.to_thread(world.send)
        mine.ui.auto["ready"] = lambda ui: asyncio.get_running_loop().call_later(0.2, ui.on_discard)
        await mine.status(broadcast["id"], {"cancelled", "prepared", "sent"})
        await asyncio.sleep(0.5)
        assert theirs.platform.set_calls == [] and theirs.ui.countdowns == []
        await mine.stop()
        await theirs.stop()

    run(scenario())


def test_restart_recovery_fails_job_the_old_agent_left_behind(world):
    async def scenario():
        agent_id = str(uuid.uuid4())
        first = await Agent(world, agent_id=agent_id).start()
        broadcast = await asyncio.to_thread(world.send)
        await first.until(lambda: first.ui.ready_open)
        first.task.cancel()
        await asyncio.gather(first.task, return_exceptions=True)
        await first.api.aclose()
        second = await Agent(world, agent_id=agent_id).start()
        final = await second.status(broadcast["id"], {"failed", "sent", "cancelled"})
        assert final["status"] == "failed"
        assert final.get("sentAt") is None
        assert second.ui.readies == [] and second.platform.set_calls == []
        await second.stop()

    run(scenario())


def test_reconnects_after_the_socket_drops_and_keeps_working(world):
    async def scenario():
        agent = await Agent(world).start()
        agent.ui.auto["ready"] = lambda ui: asyncio.get_running_loop().call_later(0.2, ui.on_confirm)
        await agent.controller._socket.close()
        await agent.until(lambda: "reconnecting" in agent.ui.states)
        await agent.until(lambda: agent.controller.state == "online")
        broadcast = await asyncio.to_thread(world.send)
        final = await agent.status(broadcast["id"], {"sent", "failed"})
        assert final["status"] == "sent"
        await agent.stop()

    run(scenario())


def test_broadcast_with_no_agent_connected_is_refused_not_queued(world):
    r = world.http.post("/api/broadcasts", json={"message": "hi"}, headers=world.web)
    assert r.status_code == 409
    assert "agent" in r.json()["detail"].lower()


def test_missed_push_is_recovered_by_the_catch_up_listing(world):
    async def scenario():
        agent = await Agent(world).start()
        agent.ui.auto["ready"] = lambda ui: asyncio.get_running_loop().call_later(0.2, ui.on_discard)
        agent.controller._on_message = lambda message: None
        broadcast = await asyncio.to_thread(world.send)
        await asyncio.sleep(0.8)
        assert agent.ui.countdowns == []
        assert (await asyncio.to_thread(world.get, broadcast["id"]))["status"] == "pending"
        await agent.controller._catch_up()
        await agent.controller._catch_up()
        final = await agent.status(broadcast["id"], {"cancelled", "prepared", "sent", "failed"})
        assert final["status"] in ("cancelled", "prepared")
        assert len(agent.ui.readies) == 1
        await agent.stop()

    run(scenario())


def test_shutdown_during_countdown_cancels_the_broadcast(world):
    async def scenario():
        agent = await Agent(world).start()
        broadcast = await asyncio.to_thread(world.send)
        await agent.until(lambda: agent.ui.countdown_open)
        await agent.stop()
        final = await asyncio.to_thread(world.wait_status, broadcast["id"], {"cancelled", "failed"}, 10)
        assert final["status"] == "cancelled"
        assert agent.platform.set_calls == []

    run(scenario())


def test_shutdown_after_prepare_marks_unconfirmed_and_restores_clipboard(world):
    async def scenario():
        agent = await Agent(world).start()
        broadcast = await asyncio.to_thread(world.send)
        await agent.until(lambda: agent.ui.ready_open)
        await agent.stop()
        final = await asyncio.to_thread(world.wait_status, broadcast["id"], {"failed", "cancelled", "sent"}, 10)
        assert final["status"] == "failed"
        assert final.get("sentAt") is None
        assert agent.platform.clipboard == "my own clipboard text"

    run(scenario())


<<<<<<< HEAD
def test_wrong_password_cannot_sign_in(world):
=======
def test_wrong_password_and_viewer_role_cannot_sign_in(world):
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    async def scenario():
        api = ApiClient(world.url, str(uuid.uuid4()), "PC", __version__)
        with pytest.raises(ApiError) as bad:
            await api.login(world.username, "not-the-password-1")
        assert bad.value.status == 401
<<<<<<< HEAD
=======
        await asyncio.to_thread(world.make_user, f"view{world.tag}", "viewer")
        with pytest.raises(ApiError) as viewer:
            await api.login(f"view{world.tag}", USER_PASSWORD)
        assert viewer.value.status == 403
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        await api.aclose()

    run(scenario())


def test_disabled_account_ends_the_session(world):
    async def scenario():
        agent = await Agent(world).start()
        users = world.http.get("/api/auth/users", headers=world.dev).json()
        uid = next(u["id"] for u in users if u["username"] == world.username)
        await asyncio.to_thread(lambda: world.http.patch(f"/api/auth/users/{uid}", json={"disabled": True}, headers=world.dev))
        reason = await asyncio.wait_for(agent.task, timeout=20)
        assert reason == "signed_out"
        assert agent.controller.state == "signed_out"
        await agent.api.aclose()

    run(scenario())


def test_second_agent_with_same_account_and_id_replaces_the_first(world):
    async def scenario():
        agent_id = str(uuid.uuid4())
        first = await Agent(world, agent_id=agent_id).start()
        second = await Agent(world, agent_id=agent_id).start()
        reason = await asyncio.wait_for(first.task, timeout=15)
        assert reason in ("replaced", "signed_out")
        await second.stop()
        await first.api.aclose()

    run(scenario())


def test_unreachable_server_reports_network_error():
    async def scenario():
        from nexus_agent.api import NetworkError

        api = ApiClient("http://127.0.0.1:1", str(uuid.uuid4()), "PC", __version__, timeout=2)
        with pytest.raises(NetworkError):
            await api.login("x", "y")
        await api.aclose()

    run(scenario())


def test_stale_and_invalid_jobs_are_skipped_locally():
    from datetime import datetime, timedelta, timezone

    from nexus_agent.models import Job

    class StubApi:
        token = "t"
        expires_at = None

        def __init__(self):
            self.calls = []

        def server_now(self):
            return datetime.now(timezone.utc)

        async def claim(self, job_id):
            self.calls.append("claim")
            return make(command="bad\ncommand")

        async def fail(self, job_id, code, detail):
            self.calls.append(f"fail:{code}")

    def make(**kw):
        base = dict(id="b:1", broadcast_id="b", message="m", command="CMD m", status="queued", attempt=1, countdown_seconds=2, agent_id=None, hostname=None, countdown_ends_at=None, confirm_deadline=None, expires_at=None)
        base.update(kw)
        return Job(**base)

    async def scenario():
        api = StubApi()
        platform, ui = FakePlatform(), FakeUi()
        controller = Controller(AgentConfig(server_url="http://x"), platform, ui, api)
        stale = make(expires_at=datetime.now(timezone.utc) - timedelta(seconds=5))
        await controller._handle(stale)
        assert api.calls == [] and controller.finished[-1] == ("b:1", "stale")
        await controller._handle(make(expires_at=datetime.now(timezone.utc) + timedelta(seconds=60)))
        assert api.calls == ["claim", "fail:invalid_job"]
        assert platform.set_calls == [] and ui.countdowns == []

    run(scenario())


def test_web_login_still_works_alongside_agent(world):
    r = httpx.post(world.url + "/api/auth/login", json={"username": world.username, "password": USER_PASSWORD}, headers={"User-Agent": "NexusConnectApp/test"})
    assert r.status_code == 200


def test_pairing_code_signs_the_agent_in_once(world):
    async def scenario():
        issued = world.http.post("/api/agent/pair", headers=world.web)
        assert issued.status_code == 200, issued.text
        code = issued.json()["code"]
        assert len(code) == 9 and code[4] == "-"
        api = ApiClient(world.url, str(uuid.uuid4()), "PC", __version__)
        result = await api.pair(code.lower())
        assert result.username == world.username
        again = ApiClient(world.url, str(uuid.uuid4()), "PC", __version__)
        with pytest.raises(ApiError) as bad:
            await again.pair(code)
        assert bad.value.status == 401
        with pytest.raises(ApiError):
            await again.pair("ZZZZ-ZZZZ")
        await api.aclose()
        await again.aclose()

    run(scenario())


<<<<<<< HEAD
def test_a_signed_in_user_can_create_a_pairing_code(world):
    assert world.http.post("/api/agent/pair", headers=world.web).status_code == 200
    assert world.http.post("/api/agent/pair").status_code == 401
=======
def test_pairing_needs_the_broadcaster_role(world):
    viewer = f"viewer{world.tag}"
    world.make_user(viewer, "viewer")
    headers = world.web_headers(viewer)
    assert world.http.post("/api/agent/pair", headers=headers).status_code == 403
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


def test_remembered_computer_signs_in_without_a_code(world, tmp_path):
    from nexus_agent.secret import clear_key, load_key, save_key

    async def scenario():
        code = world.http.post("/api/agent/pair", headers=world.web).json()["code"]
        agent_id = str(uuid.uuid4())
        api = ApiClient(world.url, agent_id, "PC", __version__)
        await api.pair(code, True)
        assert api.device_key
        assert save_key(api.device_key, tmp_path)
        assert load_key(tmp_path) == api.device_key
        second = ApiClient(world.url, agent_id, "PC", __version__)
        result = await second.resume(load_key(tmp_path))
        assert result.username == world.username and second.token
        await second.logout(True)
        third = ApiClient(world.url, agent_id, "PC", __version__)
        with pytest.raises(ApiError) as bad:
            await third.resume(api.device_key)
        assert bad.value.status == 401
        clear_key(tmp_path)
        assert load_key(tmp_path) == ""
        for c in (api, second, third):
            await c.aclose()

    run(scenario())


def test_agent_connects_on_the_server_computer_without_any_code(world):
    async def scenario():
        api = ApiClient(world.url, str(uuid.uuid4()), "PC", __version__)
        result = await api.local()
        assert result.role == "owner" and api.token
        await api.aclose()

    run(scenario())
<<<<<<< HEAD


class LiveSession:
    def __init__(self, world) -> None:
        self.world = world
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()
        self.future = None
        self.controller = None
        self.starts = 0
        self.platform = FakePlatform()
        self.ui = FakeUi()

    async def _go(self):
        config = AgentConfig(server_url=self.world.url, agent_id=str(uuid.uuid4()))
        api = ApiClient(self.world.url, config.agent_id, "TESTPC", __version__)
        self.controller = Controller(config, self.platform, self.ui, api, backoff=(0.1, 0.4), retry_delay=0.05)
        await self.controller.login(self.world.username, USER_PASSWORD)
        try:
            return await self.controller.run()
        finally:
            await api.aclose()

    def auto_start(self) -> bool:
        self.starts += 1
        self.future = asyncio.run_coroutine_threadsafe(self._go(), self.loop)
        return True

    def is_running(self) -> bool:
        return self.future is not None and not self.future.done()

    def stop_session(self) -> None:
        if self.controller is not None:
            self.controller.request_shutdown()
        if self.future is not None:
            self.future.result(timeout=15)

    def online(self) -> bool:
        return self.controller is not None and self.controller.state == "online"

    def close(self) -> None:
        self.loop.call_soon_threadsafe(self.loop.stop)


def test_agent_starts_with_roblox_stops_when_it_closes_and_returns(world):
    from nexus_agent.supervisor import ACTIVE, WAITING, RobloxSupervisor

    session = LiveSession(world)
    flag = {"roblox": True}
    sup = RobloxSupervisor(session, lambda: flag["roblox"], poll=0.05, grace=0.2, backoff=(0.1, 0.4))

    def wait(predicate, timeout=15.0):
        end = time.time() + timeout
        while time.time() < end:
            if predicate():
                return
            time.sleep(0.05)
        raise AssertionError("condition not reached in time")

    sup.start()
    try:
        wait(lambda: sup.state == ACTIVE and session.online())
        users = world.http.get("/api/agents/status", headers=world.web).json()
        assert users["connected"] is True
        flag["roblox"] = False
        wait(lambda: sup.state == WAITING)
        wait(lambda: not world.http.get("/api/agents/status", headers=world.web).json()["connected"])
        flag["roblox"] = True
        wait(lambda: sup.state == ACTIVE and session.starts == 2 and session.online())
    finally:
        sup.stop()
        session.close()
    assert sup.state == WAITING


def test_split_command_pastes_in_three_parts():
    from nexus_agent.models import split_command

    assert split_command("message broadcast @all hello there  world") == ["message broadcast ", "@all ", "hello there  world"]
    assert split_command("something custom {x}") == ["something custom {x}"]
    assert split_command("message broadcast @all ") == ["message broadcast @all "]


def test_default_broadcast_command_is_pasted_part_by_part(world):
    async def scenario():
        r = world.http.put("/api/admin/command", json={"template": "message broadcast @all {message}"}, headers=world.dev)
        assert r.status_code == 200, r.text
        agent = await Agent(world, auto_paste=True, panel_hotkey="ctrl+shift+p").start()
        agent.ui.auto["ready"] = lambda ui: asyncio.get_running_loop().call_later(0.2, ui.on_discard)
        await asyncio.to_thread(world.send, "hello players")
        await agent.until(lambda: len(agent.ui.readies) == 1)
        assert agent.ui.readies[0].pasted is True
        assert agent.platform.hotkeys == [["ctrl", "shift", "p"]]
        assert agent.platform.pasted == ["message broadcast ", "@all ", "hello players"]
        flat = [part for combo in agent.platform.hotkeys for part in combo]
        assert "enter" not in flat
        await agent.stop()

    run(scenario())


def test_failed_paste_leaves_the_whole_command_on_the_clipboard(world):
    async def scenario():
        r = world.http.put("/api/admin/command", json={"template": "message broadcast @all {message}"}, headers=world.dev)
        assert r.status_code == 200, r.text
        agent = await Agent(world, auto_paste=True, panel_hotkey="ctrl+shift+p").start()
        agent.platform.paste_ok = False
        agent.ui.auto["ready"] = lambda ui: asyncio.get_running_loop().call_later(0.2, ui.on_discard)
        await asyncio.to_thread(world.send, "hello players")
        await agent.until(lambda: len(agent.ui.readies) == 1)
        assert agent.ui.readies[0].pasted is False
        assert agent.platform.pastes == 1
        assert agent.platform.set_calls[-1] == "message broadcast @all hello players"
        await agent.stop()

    run(scenario())


def test_hotkey_is_skipped_while_the_panel_is_remembered_open(world):
    async def scenario():
        agent = await Agent(world, auto_paste=True, panel_hotkey="f2").start()
        agent.controller.hotkey_gap = 0
        agent.ui.auto["ready"] = lambda ui: asyncio.get_running_loop().call_later(0.1, ui.on_discard)
        await asyncio.to_thread(world.send)
        await agent.until(lambda: len(agent.ui.readies) == 1)
        await asyncio.to_thread(world.send)
        await agent.until(lambda: len(agent.ui.readies) == 2)
        assert agent.platform.hotkeys == [["f2"]]
        assert agent.platform.pastes == 2
        agent.controller.reset_panel()
        await asyncio.to_thread(world.send)
        await agent.until(lambda: len(agent.ui.readies) == 3)
        assert agent.platform.hotkeys == [["f2"], ["f2"]]
        await agent.stop()

    run(scenario())
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
