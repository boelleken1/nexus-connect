from typing import Literal

Role = Literal["viewer", "broadcaster", "admin", "owner"]
BroadcastStatus = Literal["pending", "countdown", "prepared", "sent", "failed", "cancelled"]
AgentJobStatus = Literal[
    "queued", "claimed", "countdown", "preparing", "prepared", "confirmed", "cancelled", "failed"
]

AGENT_ACTIVE_STATUSES = ("queued", "claimed", "countdown", "preparing", "prepared")
AGENT_TERMINAL_STATUSES = ("confirmed", "cancelled", "failed")

ROLE_RANK: dict[str, int] = {"viewer": 0, "broadcaster": 1, "admin": 2, "owner": 3}
