from nexus_agent.platform.base import ClipboardError, GameWindow


class UnsupportedPlatform:
    name = "unsupported"

    def is_supported(self) -> bool:
        return False

    def find_game(self) -> GameWindow | None:
        return None

    def roblox_running(self) -> bool:
        return False

    def describe_windows(self) -> list[str]:
        return []

    def focus(self, window: GameWindow) -> bool:
        return False

    def get_clipboard(self) -> str | None:
        return None

    def set_clipboard(self, text: str) -> None:
        raise ClipboardError("The desktop agent only works on Windows 10 and 11")

    def clear_clipboard(self) -> None:
        return None

    def press_hotkey(self, parts: list[str]) -> bool:
        return False

    def paste(self) -> bool:
        return False
