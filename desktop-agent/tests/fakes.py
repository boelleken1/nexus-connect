from nexus_agent.platform.base import ClipboardError, GameWindow


class FakePlatform:
    name = "fake"

    def __init__(self, game: bool = True) -> None:
        self.window = GameWindow(1001, "Roblox", 4242, "RobloxPlayerBeta.exe") if game else None
        self.clipboard: str | None = "my own clipboard text"
        self.focus_ok = True
        self.fail_clipboard = False
        self.hotkeys: list[list[str]] = []
        self.pastes = 0
<<<<<<< HEAD
        self.pasted: list = []
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        self.paste_ok = True
        self.focus_calls = 0
        self.set_calls: list[str] = []

    def is_supported(self) -> bool:
        return True

    def find_game(self):
        return self.window

<<<<<<< HEAD
    def roblox_running(self) -> bool:
        return self.window is not None

=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    def focus(self, window) -> bool:
        self.focus_calls += 1
        return self.focus_ok

    def get_clipboard(self):
        return self.clipboard

    def set_clipboard(self, text: str) -> None:
        if self.fail_clipboard:
            raise ClipboardError("clipboard is locked by another program")
        self.set_calls.append(text)
        self.clipboard = text

    def clear_clipboard(self) -> None:
        self.clipboard = None

    def press_hotkey(self, parts) -> bool:
        self.hotkeys.append(list(parts))
        return True

<<<<<<< HEAD
    def press_enter(self) -> bool:
        self.enters = getattr(self, 'enters', 0) + 1
        return True

    def paste(self) -> bool:
        self.pastes += 1
        self.pasted.append(self.clipboard)
=======
    def paste(self) -> bool:
        self.pastes += 1
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        return self.paste_ok


class FakeUi:
    def __init__(self) -> None:
        self.countdowns: list = []
        self.readies: list = []
        self.notes: list[tuple[str, str]] = []
        self.states: list[str] = []
        self.countdown_open = False
        self.ready_open = False
        self.remaining: list[float] = []
        self.on_cancel = None
        self.on_confirm = None
        self.on_discard = None
        self.auto = {}

    def show_countdown(self, view, on_cancel) -> None:
        self.countdowns.append(view)
        self.countdown_open = True
        self.on_cancel = on_cancel
        hook = self.auto.get("countdown")
        if hook:
            hook(self)

    def update_countdown(self, remaining: float) -> None:
        self.remaining.append(remaining)

    def close_countdown(self) -> None:
        self.countdown_open = False

    def show_ready(self, view, on_confirm, on_discard) -> None:
        self.readies.append(view)
        self.ready_open = True
        self.on_confirm = on_confirm
        self.on_discard = on_discard
        hook = self.auto.get("ready")
        if hook:
            hook(self)

    def close_ready(self) -> None:
        self.ready_open = False

    def notify(self, text: str, tone: str = "info") -> None:
        self.notes.append((tone, text))

    def set_connection(self, state: str, detail: str = "") -> None:
        self.states.append(state)
