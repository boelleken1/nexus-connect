from nexus_agent.instance import InstanceLock
from nexus_agent.supervisor import ACTIVE, BLOCKED, ERROR, WAITING, RobloxSupervisor


class FakeSession:
    def __init__(self) -> None:
        self.running = False
        self.starts = 0
        self.stops = 0
        self.can_start = True
        self.raises = False

    def auto_start(self) -> bool:
        self.starts += 1
        if self.raises:
            raise RuntimeError("boom")
        if not self.can_start:
            return False
        self.running = True
        return True

    def stop_session(self) -> None:
        self.stops += 1
        self.running = False

    def is_running(self) -> bool:
        return self.running


class Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def build(lock=None, roblox=True):
    session = FakeSession()
    clock = Clock()
    flag = {"roblox": roblox}
    seen: list[tuple[str, str]] = []
    sup = RobloxSupervisor(session, lambda: flag["roblox"], lambda s, d: seen.append((s, d)), lock=lock, grace=6.0, backoff=(3.0, 60.0), clock=clock)
    return sup, session, clock, flag, seen


def test_roblox_already_running_at_startup_starts_the_agent():
    sup, session, _clock, _flag, _seen = build()
    sup.step()
    assert sup.state == ACTIVE and session.starts == 1


def test_waits_while_roblox_is_closed_and_starts_when_it_opens():
    sup, session, _clock, flag, _seen = build(roblox=False)
    sup.step()
    assert sup.state == WAITING and session.starts == 0
    flag["roblox"] = True
    sup.step()
    assert sup.state == ACTIVE and session.starts == 1
    sup.step()
    assert session.starts == 1


def test_agent_stops_after_the_grace_period_and_restarts_when_roblox_returns():
    sup, session, clock, flag, _seen = build()
    sup.step()
    flag["roblox"] = False
    clock.now += 2
    sup.step()
    assert sup.state == ACTIVE and session.stops == 0
    flag["roblox"] = True
    clock.now += 1
    sup.step()
    flag["roblox"] = False
    clock.now += 10
    sup.step()
    clock.now += 7
    sup.step()
    assert sup.state == WAITING and session.stops == 1 and not session.running
    flag["roblox"] = True
    sup.step()
    assert sup.state == ACTIVE and session.starts == 2


def test_crash_is_retried_with_backoff():
    sup, session, clock, _flag, _seen = build()
    sup.step()
    session.running = False
    sup.step()
    assert sup.state == ERROR and session.starts == 1
    clock.now += 1
    sup.step()
    assert session.starts == 1
    clock.now += 3
    sup.step()
    assert sup.state == ACTIVE and session.starts == 2
    session.raises = True
    session.running = False
    sup.step()
    clock.now += 3
    sup.step()
    assert sup.state == ERROR and session.starts == 3
    clock.now += 3
    sup.step()
    assert session.starts == 3
    clock.now += 3
    sup.step()
    assert session.starts == 4


def test_start_exception_becomes_an_error_not_a_crash():
    sup, session, clock, _flag, seen = build()
    session.raises = True
    sup.step()
    assert sup.state == ERROR
    session.raises = False
    clock.now += 4
    sup.step()
    assert sup.state == ACTIVE
    assert any(state == ERROR for state, _ in seen)


def test_server_that_needs_a_pairing_code_is_blocked_not_started():
    sup, session, _clock, _flag, _seen = build()
    session.can_start = False
    sup.step()
    assert sup.state == BLOCKED and session.starts == 1


def test_second_copy_cannot_run_a_duplicate_agent(tmp_path):
    first = InstanceLock(tmp_path / "agent.lock")
    other = InstanceLock(tmp_path / "agent.lock")
    sup_a, session_a, _c1, _f1, _s1 = build(lock=first)
    sup_b, session_b, _c2, _f2, _s2 = build(lock=other)
    sup_a.step()
    sup_b.step()
    assert sup_a.state == ACTIVE and session_a.starts == 1
    assert sup_b.state == ERROR and session_b.starts == 0
    sup_a.stop()
    assert not first.held
    assert other.acquire()
    other.release()


def test_stop_shuts_the_agent_down_cleanly():
    sup, session, _clock, _flag, _seen = build()
    sup.step()
    sup.stop()
    assert session.stops == 1 and sup.state == WAITING
