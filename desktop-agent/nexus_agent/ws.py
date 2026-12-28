import asyncio
import json

import websockets


class SocketRejected(Exception):
    def __init__(self, code: int | None) -> None:
        super().__init__(f"socket closed with code {code}")
        self.code = code


def close_code(exc: BaseException) -> int | None:
    received = getattr(exc, "rcvd", None)
    if received is not None and getattr(received, "code", None) is not None:
        return received.code
    return getattr(exc, "code", None)


class AgentSocket:
    def __init__(self, url: str, token: str, ping_interval: float = 15.0) -> None:
        self.url = url
        self.token = token
        self.ping_interval = ping_interval
        self._ws = None
        self._pinger: asyncio.Task | None = None

    async def open(self) -> None:
        try:
            self._ws = await websockets.connect(
                self.url, open_timeout=10, ping_interval=20, ping_timeout=20, max_size=1_000_000
            )
            await self._ws.send(json.dumps({"type": "auth", "token": self.token}))
            message = json.loads(await asyncio.wait_for(self._ws.recv(), timeout=10))
        except websockets.ConnectionClosed as exc:
            await self.close()
            raise SocketRejected(close_code(exc)) from exc
        except (OSError, asyncio.TimeoutError, websockets.WebSocketException, ValueError):
            await self.close()
            raise
        if not isinstance(message, dict) or message.get("type") != "ready":
            await self.close()
            raise SocketRejected(None)
        self._pinger = asyncio.create_task(self._ping_loop())

    async def _ping_loop(self) -> None:
        try:
            while True:
                await asyncio.sleep(self.ping_interval)
                await self._ws.send(json.dumps({"type": "ping"}))
        except (asyncio.CancelledError, websockets.ConnectionClosed, OSError):
            return

    async def messages(self):
        try:
            async for raw in self._ws:
                try:
                    message = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(message, dict):
                    yield message
        except websockets.ConnectionClosed as exc:
            raise SocketRejected(close_code(exc)) from exc
        raise SocketRejected(getattr(self._ws, "close_code", None))

<<<<<<< HEAD
    async def send(self, payload: dict) -> None:
        if self._ws is not None:
            await self._ws.send(json.dumps(payload))

=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    async def close(self) -> None:
        if self._pinger:
            self._pinger.cancel()
        if self._ws is not None:
            try:
                await self._ws.close()
            except Exception:
                pass
