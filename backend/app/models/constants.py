from typing import Literal

Role = Literal["user", "owner"]
BroadcastStatus = Literal["pending", "countdown", "prepared", "sent", "failed", "cancelled"]
AgentJobStatus = Literal[
    "queued", "claimed", "countdown", "preparing", "prepared", "confirmed", "cancelled", "failed"
]

AGENT_ACTIVE_STATUSES = ("queued", "claimed", "countdown", "preparing", "prepared")
AGENT_TERMINAL_STATUSES = ("confirmed", "cancelled", "failed")

ROLE_RANK: dict[str, int] = {"user": 0, "owner": 1}


def normalize_role(value) -> str:
    if value in ("owner", "developer"):
        return "owner"
    return "user"
