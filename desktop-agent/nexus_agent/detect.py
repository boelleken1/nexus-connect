ROBLOX_CLASS = "WINDOWSCLIENT"
KNOWN_PROCESSES = ("robloxplayerbeta.exe", "windows10universal.exe", "robloxplayer.exe", "roblox.exe")


def process_names(configured) -> set[str]:
    return {n.lower() for n in configured} | set(KNOWN_PROCESSES)


def is_roblox_window(title: str, window_class: str, process: str, configured_names, needle: str) -> bool:
    title_l = (title or "").lower()
    needle_l = (needle or "roblox").lower()
    if not title_l and window_class != ROBLOX_CLASS:
        return False
    if window_class == ROBLOX_CLASS:
        return True
    process_l = (process or "").lower()
    if process_l in process_names(configured_names):
        return needle_l in title_l
    if not process_l:
        return title_l == needle_l
    return False


def mentions_roblox(title: str, window_class: str, process: str) -> bool:
    text = f"{title} {process}".lower()
    return "roblox" in text or window_class == ROBLOX_CLASS
