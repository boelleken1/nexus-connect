from typing import Literal

<<<<<<< HEAD
Role = Literal["user", "owner"]
=======
Role = Literal["viewer", "broadcaster", "admin", "owner"]
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
BroadcastStatus = Literal["pending", "countdown", "prepared", "sent", "failed", "cancelled"]
AgentJobStatus = Literal[
    "queued", "claimed", "countdown", "preparing", "prepared", "confirmed", "cancelled", "failed"
]

AGENT_ACTIVE_STATUSES = ("queued", "claimed", "countdown", "preparing", "prepared")
AGENT_TERMINAL_STATUSES = ("confirmed", "cancelled", "failed")

<<<<<<< HEAD
ROLE_RANK: dict[str, int] = {"user": 0, "owner": 1}


def normalize_role(value) -> str:
    if value in ("owner", "developer"):
        return "owner"
    return "user"
=======
ROLE_RANK: dict[str, int] = {"viewer": 0, "broadcaster": 1, "admin": 2, "owner": 3}
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
