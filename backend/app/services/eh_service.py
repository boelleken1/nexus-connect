import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.config import Settings

logger = logging.getLogger("nexus.eh")


class IntegrationUnavailable(Exception):
    pass


class ConnectionFailed(Exception):
    pass


class ServerOffline(Exception):
    pass


@dataclass
class ConnectionStatus:
    state: str
    detail: str | None = None


@dataclass
class ServerInfo:
    online: bool
    player_count: int
    max_players: int | None = None
    name: str | None = None
    observed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class DeliveryResult:
    confirmed: bool
    detail: str | None = None
    reference: str | None = None


class EHService(ABC):
    mode: str = "abstract"
    supports_queued_delivery: bool = False

    @abstractmethod
    async def connect(self, server_ref: str, *, max_players: int | None = None) -> None: ...

    @abstractmethod
    async def disconnect(self, server_ref: str) -> None: ...

    @abstractmethod
    async def get_connection_status(self, server_ref: str) -> ConnectionStatus: ...

    @abstractmethod
    async def get_server_info(self, server_ref: str) -> ServerInfo: ...

    @abstractmethod
    async def get_player_count(self, server_ref: str) -> int: ...

    @abstractmethod
    async def send_broadcast(self, server_ref: str, kind: str, message: str) -> DeliveryResult: ...

    @abstractmethod
    async def get_pending_broadcasts(self, server_ref: str) -> list[dict]: ...

    @abstractmethod
    async def get_broadcast_history(self, server_ref: str, limit: int = 50) -> list[dict]: ...


class RealEHService(EHService):
    mode = "real"

    MESSAGE = (
        "No authorized Emergency Hamburg integration is implemented. "
        "Implement RealEHService once a supported, permitted channel exists."
    )

    async def connect(self, server_ref: str, *, max_players: int | None = None) -> None:
        raise IntegrationUnavailable(self.MESSAGE)

    async def disconnect(self, server_ref: str) -> None:
        raise IntegrationUnavailable(self.MESSAGE)

    async def get_connection_status(self, server_ref: str) -> ConnectionStatus:
        return ConnectionStatus("unavailable", self.MESSAGE)

    async def get_server_info(self, server_ref: str) -> ServerInfo:
        raise IntegrationUnavailable(self.MESSAGE)

    async def get_player_count(self, server_ref: str) -> int:
        raise IntegrationUnavailable(self.MESSAGE)

    async def send_broadcast(self, server_ref: str, kind: str, message: str) -> DeliveryResult:
        raise IntegrationUnavailable(self.MESSAGE)

    async def get_pending_broadcasts(self, server_ref: str) -> list[dict]:
        raise IntegrationUnavailable(self.MESSAGE)

    async def get_broadcast_history(self, server_ref: str, limit: int = 50) -> list[dict]:
        raise IntegrationUnavailable(self.MESSAGE)


@dataclass
class _MockServer:
    connected: bool = False
    outage: bool = False
    player_count: int = 0
    max_players: int = 40


class MockEHService(EHService):
    mode = "mock"

    def __init__(self) -> None:
        self._servers: dict[str, _MockServer] = {}
        self._history: dict[str, list[dict]] = {}

    def _get(self, ref: str) -> _MockServer:
        return self._servers.setdefault(ref, _MockServer())

    def _require_online(self, ref: str) -> _MockServer:
        s = self._get(ref)
        if not s.connected or s.outage:
            raise ServerOffline("Mock server is offline")
        return s

    async def connect(self, server_ref: str, *, max_players: int | None = None) -> None:
        s = self._get(server_ref)
        if s.outage:
            raise ConnectionFailed("Simulated outage in progress")
        s.connected = True
        if max_players:
            s.max_players = max_players

    async def disconnect(self, server_ref: str) -> None:
        s = self._get(server_ref)
        s.connected = False
        s.player_count = 0

    async def get_connection_status(self, server_ref: str) -> ConnectionStatus:
        s = self._get(server_ref)
        if s.outage:
            return ConnectionStatus("disconnected", "Simulated outage")
        if s.connected:
            return ConnectionStatus("connected", "Mock integration (simulated)")
        return ConnectionStatus("disconnected")

    async def get_server_info(self, server_ref: str) -> ServerInfo:
        s = self._require_online(server_ref)
        return ServerInfo(online=True, player_count=s.player_count, max_players=s.max_players)

    async def get_player_count(self, server_ref: str) -> int:
        return self._require_online(server_ref).player_count

    async def send_broadcast(self, server_ref: str, kind: str, message: str) -> DeliveryResult:
        self._require_online(server_ref)
        ref = uuid.uuid4().hex
        self._history.setdefault(server_ref, []).append(
            {"reference": ref, "type": kind, "message": message, "at": datetime.now(timezone.utc).isoformat()}
        )
        return DeliveryResult(True, "Simulated delivery by the mock integration", ref)

    async def get_pending_broadcasts(self, server_ref: str) -> list[dict]:
        return []

    async def get_broadcast_history(self, server_ref: str, limit: int = 50) -> list[dict]:
        return list(reversed(self._history.get(server_ref, [])))[:limit]

    def simulate_outage(self, ref: str, outage: bool) -> None:
        self._get(ref).outage = outage

    def set_player_count(self, ref: str, count: int) -> None:
        s = self._get(ref)
        s.player_count = min(count, s.max_players)


class EHProvider:
    def __init__(self, settings: Settings) -> None:
        self.production = settings.is_production
        self.service: EHService = MockEHService() if settings.eh_mode == "mock" else RealEHService()

    @property
    def mock_enabled(self) -> bool:
        return isinstance(self.service, MockEHService)

    def set_mock(self, enabled: bool) -> None:
        if self.production:
            raise PermissionError("Mock EH service cannot be enabled in production")
        if enabled and not self.mock_enabled:
            self.service = MockEHService()
        elif not enabled and self.mock_enabled:
            self.service = RealEHService()

    def describe(self) -> dict:
        if self.mock_enabled:
            return {
                "status": "ok",
                "mode": "mock",
                "detail": "Mock service active. Simulated only; nothing is sent to Emergency Hamburg.",
                "mockAvailable": not self.production,
            }
        return {
            "status": "unavailable",
            "mode": "real",
            "detail": RealEHService.MESSAGE,
            "mockAvailable": not self.production,
        }
