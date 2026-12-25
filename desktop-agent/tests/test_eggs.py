import asyncio

from nexus_agent.controller import Controller
from nexus_agent.eggs import ClickStreak


def test_three_quick_clicks_trigger_once():
    now = [0.0]
    s = ClickStreak(3, gap=2.0, clock=lambda: now[0])
    assert [s.hit(), s.hit(), s.hit()] == [False, False, True]
    assert s.hit() is False


def test_a_slow_click_starts_over():
    now = [0.0]
    s = ClickStreak(3, gap=2.0, clock=lambda: now[0])
    s.hit()
    s.hit()
    now[0] = 5.0
    assert s.hit() is False
    assert s.hit() is False
    assert s.hit() is True


def test_egg_is_refused_when_not_connected():
    controller = Controller.__new__(Controller)
    controller._loop = None
    controller._socket = None
    controller.state = "connecting"
    assert controller.send_egg("ghost") is False


def test_egg_is_sent_over_the_existing_socket_when_online():
    sent = []

    class Sock:
        async def send(self, payload):
            sent.append(payload)

    async def go():
        controller = Controller.__new__(Controller)
        controller._loop = asyncio.get_running_loop()
        controller._socket = Sock()
        controller.state = "online"
        ok = await asyncio.get_running_loop().run_in_executor(None, controller.send_egg, "ghost")
        bad = await asyncio.get_running_loop().run_in_executor(None, controller.send_egg, "unknown")
        await asyncio.sleep(0.05)
        return ok, bad

    ok, bad = asyncio.run(go())
    assert ok is True and bad is False
    assert sent == [{"type": "egg", "id": "ghost"}]
