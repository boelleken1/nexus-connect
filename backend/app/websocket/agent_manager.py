import asyncio
import logging
import time
from dataclasses import dataclass

from fastapi import WebSocket
from fastapi.encoders import jsonable_encoder

logger = logging.getLogger("nexus.agentws")


@dataclass(eq=False)
class AgentClient:
    ws: WebSocket
    user_id: str
    agent_id: str
    exp: float


class AgentHub:
    def __init__(self) -> None:
        self._clients: dict[tuple[str, str], AgentClient] = {}

    @property
    def count(self) -> int:
        return len(self._clients)

    def is_live(self, user_id: str, agent_id: str) -> bool:
        return (user_id, agent_id) in self._clients

    def users_online(self, user_id: str) -> int:
        return sum(1 for (u, _a) in self._clients if u == user_id)

    async def add(self, client: AgentClient) -> None:
        key = (client.user_id, client.agent_id)
        previous = self._clients.get(key)
        self._clients[key] = client
        if previous is not None and previous is not client:
            try:
                await previous.ws.close(code=4009)
            except Exception:
                pass

    def remove(self, client: AgentClient) -> bool:
        key = (client.user_id, client.agent_id)
        if self._clients.get(key) is client:
            del self._clients[key]
            return True
        return False

    async def _send(self, client: AgentClient, payload: dict) -> bool:
        if time.time() > client.exp:
            self.remove(client)
            try:
                await client.ws.close(code=4401)
            except Exception:
                pass
            return False
        try:
            await client.ws.send_json(payload)
            return True
        except Exception:
            self.remove(client)
            return False

    async def send_to_user(self, user_id: str, event: dict) -> int:
        payload = jsonable_encoder(event)
        targets = [c for (u, _a), c in list(self._clients.items()) if u == user_id]
        results = await asyncio.gather(*(self._send(c, payload) for c in targets))
        return sum(1 for r in results if r)

    async def drop_user(self, user_id: str) -> None:
        for (u, a), c in list(self._clients.items()):
            if u == user_id:
                self._clients.pop((u, a), None)
                try:
                    await c.ws.close(code=4001)
                except Exception:
                    pass
