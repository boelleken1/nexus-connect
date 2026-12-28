ROBLOX_CLASS = "WINDOWSCLIENT"
KNOWN_PROCESSES = ("robloxplayerbeta.exe", "windows10universal.exe", "robloxplayer.exe", "roblox.exe")


def process_names(configured) -> set[str]:
    return {n.lower() for n in configured} | set(KNOWN_PROCESSES)


<<<<<<< HEAD
UWP_HOSTS = ("applicationframehost.exe",)
NOT_THE_GAME = ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe", "explorer.exe", "robloxstudiobeta.exe", "code.exe", "discord.exe")


=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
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
<<<<<<< HEAD
    if process_l in UWP_HOSTS:
        return needle_l in title_l
    if process_l not in NOT_THE_GAME and title_l == needle_l:
        return True
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    return False


def mentions_roblox(title: str, window_class: str, process: str) -> bool:
    text = f"{title} {process}".lower()
    return "roblox" in text or window_class == ROBLOX_CLASS


HELPER_CLASS_PREFIXES = ("msctfime", "ime", "gdi+", "default ime", "tooltips")
GRACE_SECONDS = 8.0


def rank_process_window(visible: bool, title: str, window_class: str) -> int:
    class_l = (window_class or "").lower()
    if class_l.startswith(HELPER_CLASS_PREFIXES):
        return 0
    score = 1
    if visible:
        score += 4
    if title:
        score += 2
    if "roblox" in (title or "").lower() or window_class == ROBLOX_CLASS:
        score += 8
    return score


class Memory:
    def __init__(self, grace: float = GRACE_SECONDS) -> None:
        self.grace = grace
        self.window = None
        self.seen_at = 0.0

    def update(self, found, now: float, still_running):
        if found is not None:
            self.window = found
            self.seen_at = now
            return found
        if self.window is not None and now - self.seen_at <= self.grace:
            try:
                alive = still_running(self.window)
            except Exception:
                alive = False
            if alive:
                return self.window
        if self.window is not None and now - self.seen_at > self.grace:
            self.window = None
        return None
