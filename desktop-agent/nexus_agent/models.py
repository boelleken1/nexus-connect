import re
from dataclasses import dataclass
from datetime import datetime, timezone

CONTROL = re.compile(r"[\x00-\x1f\x7f\u0085  ]")
MAX_COMMAND = 1000


class InvalidJob(ValueError):
    pass


def validate_command(command: str) -> str:
    if not isinstance(command, str) or not command.strip():
        raise InvalidJob("The command is empty")
    if CONTROL.search(command):
        raise InvalidJob("The command contains line breaks or control characters")
    if len(command) > MAX_COMMAND:
        raise InvalidJob("The command is too long")
    return command


def parse_time(value) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class Job:
    id: str
    broadcast_id: str
    server_id: str
    server_name: str
    type: str
    message: str
    command: str
    status: str
    attempt: int
    countdown_seconds: int
    agent_id: str | None
    hostname: str | None
    countdown_ends_at: datetime | None
    confirm_deadline: datetime | None
    expires_at: datetime | None
    detail: str | None = None

    @classmethod
    def from_api(cls, data: dict) -> "Job":
        if not isinstance(data, dict):
            raise InvalidJob("Malformed job")
        try:
            seconds = int(data.get("countdownSeconds"))
            return cls(
                id=str(data["id"]),
                broadcast_id=str(data["broadcastId"]),
                server_id=str(data["serverId"]),
                server_name=str(data.get("serverName") or "Unknown server")[:80],
                type=str(data.get("type") or ""),
                message=str(data.get("message") or ""),
                command=str(data.get("command")),
                status=str(data["status"]),
                attempt=int(data.get("attempt") or 1),
                countdown_seconds=max(1, min(60, seconds)),
                agent_id=data.get("agentId"),
                hostname=data.get("hostname"),
                countdown_ends_at=parse_time(data.get("countdownEndsAt")),
                confirm_deadline=parse_time(data.get("confirmDeadline")),
                expires_at=parse_time(data.get("expiresAt")),
                detail=str(data["detail"])[:300] if data.get("detail") else None,
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise InvalidJob("Malformed job") from exc
