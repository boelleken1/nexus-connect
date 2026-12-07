import asyncio
import logging
import time
from dataclasses import dataclass

from fastapi import WebSocket
from fastapi.encoders import jsonable_encoder

logger = logging.getLogger("nexus.ws")


@dataclass(eq=False)
class Client:
    ws: WebSocket
    user_id: str
    server_ids: set[str] | None
    exp: float


class ConnectionManager:
    def __init__(self) -> None:
        self._clients: set[Client] = set()

    @property
    def count(self) -> int:
        return len(self._clients)

    def add(self, client: Client) -> None:
        self._clients.add(client)

    def remove(self, client: Client) -> None:
        self._clients.discard(client)

    async def _send(self, client: Client, payload: dict) -> None:
        if time.time() > client.exp:
            self._clients.discard(client)
            try:
                await client.ws.close(code=4401)
            except Exception:
                pass
            return
        try:
            await client.ws.send_json(payload)
        except Exception:
            self._clients.discard(client)

    async def send_to_server(self, server_id: str, event: dict) -> None:
        payload = jsonable_encoder(event)
        targets = [c for c in list(self._clients) if c.server_ids is None or server_id in c.server_ids]
        await asyncio.gather(*(self._send(c, payload) for c in targets))

    async def send_to_user(self, user_id: str, event: dict) -> int:
        payload = jsonable_encoder(event)
        targets = [c for c in list(self._clients) if c.user_id == user_id]
        await asyncio.gather(*(self._send(c, payload) for c in targets))
        return len(targets)

    async def drop_user(self, user_id: str) -> None:
        for c in [c for c in list(self._clients) if c.user_id == user_id]:
            self._clients.discard(c)
            try:
                await c.ws.close(code=4001)
            except Exception:
                pass
