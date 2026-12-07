from typing import Literal

Role = Literal["viewer", "broadcaster", "admin", "developer"]
BroadcastType = Literal["announcement", "emergency", "information", "server_notice", "maintenance"]
BroadcastStatus = Literal[
    "draft", "pending", "countdown", "prepared", "sending", "sent", "failed", "cancelled"
]
Delivery = Literal["integration", "agent"]
AgentJobStatus = Literal[
    "queued", "claimed", "countdown", "preparing", "prepared", "confirmed", "cancelled", "failed"
]

AGENT_ACTIVE_STATUSES = ("queued", "claimed", "countdown", "preparing", "prepared")
AGENT_TERMINAL_STATUSES = ("confirmed", "cancelled", "failed")

ROLE_RANK: dict[str, int] = {"viewer": 0, "broadcaster": 1, "admin": 2, "developer": 3}
