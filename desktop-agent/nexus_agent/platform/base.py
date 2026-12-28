from dataclasses import dataclass
from typing import Protocol, runtime_checkable


class ClipboardError(Exception):
    pass


@dataclass(frozen=True)
class GameWindow:
    handle: int
    title: str
    pid: int
    process: str


@runtime_checkable
class GamePlatform(Protocol):
    name: str

    def is_supported(self) -> bool: ...

    def find_game(self) -> GameWindow | None: ...

    def roblox_running(self) -> bool: ...

    def focus(self, window: GameWindow) -> bool: ...

    def get_clipboard(self) -> str | None: ...

    def set_clipboard(self, text: str) -> None: ...

    def clear_clipboard(self) -> None: ...

    def press_hotkey(self, parts: list[str]) -> bool: ...

    def paste(self) -> bool: ...

    def press_enter(self) -> bool: ...
