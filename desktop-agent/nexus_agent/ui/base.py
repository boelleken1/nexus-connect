from dataclasses import dataclass
from typing import Callable, Protocol


@dataclass(frozen=True)
class CountdownView:
    job_id: str
    server_name: str
    message: str
    command: str
    total_seconds: int
    game_title: str


@dataclass(frozen=True)
class ReadyView:
    job_id: str
    server_name: str
    command: str
    focused: bool
    pasted: bool
    deadline_seconds: int
    game_title: str


class AgentUi(Protocol):
    def show_countdown(self, view: CountdownView, on_cancel: Callable[[], None]) -> None: ...

    def update_countdown(self, remaining: float) -> None: ...

    def close_countdown(self) -> None: ...

    def show_ready(self, view: ReadyView, on_confirm: Callable[[], None], on_discard: Callable[[], None]) -> None: ...

    def close_ready(self) -> None: ...

    def notify(self, text: str, tone: str = "info") -> None: ...

    def set_connection(self, state: str, detail: str = "") -> None: ...
