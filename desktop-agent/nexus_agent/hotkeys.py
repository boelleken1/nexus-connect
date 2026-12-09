import re

MODIFIERS = ("ctrl", "shift", "alt")
NAMED_KEYS = ("tab", "space", "esc", "slash", "semicolon", "backtick", "lbracket", "rbracket")
FORBIDDEN = ("enter", "return", "numpadenter", "win", "windows", "meta", "cmd", "delete", "backspace")
FUNCTION_KEY = re.compile(r"^f([1-9]|1[0-2])$")
MAX_PARTS = 4


class HotkeyError(ValueError):
    pass


def parse_hotkey(text: str) -> list[str]:
    cleaned = (text or "").strip().lower()
    if not cleaned:
        return []
    parts = [p.strip() for p in cleaned.split("+")]
    if any(not p for p in parts) or len(parts) > MAX_PARTS:
        raise HotkeyError("Write a hotkey like ctrl+shift+p")
    for part in parts:
        if part in FORBIDDEN:
            raise HotkeyError(f"'{part}' is not allowed. The agent never presses Enter or runs commands for you")
    *mods, key = parts
    if any(m not in MODIFIERS for m in mods) or len(set(mods)) != len(mods):
        raise HotkeyError("Only ctrl, shift and alt can be combined with a key")
    if key in MODIFIERS:
        raise HotkeyError("A hotkey needs a key as well as modifiers")
    valid = len(key) == 1 and key.isascii() and key.isalnum()
    if not (valid or key in NAMED_KEYS or FUNCTION_KEY.match(key)):
        raise HotkeyError(f"Unsupported key '{key}'")
    return [*mods, key]
