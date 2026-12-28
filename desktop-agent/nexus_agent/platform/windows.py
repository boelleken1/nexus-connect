import ctypes
import os
import sys
import time
from ctypes import wintypes

from nexus_agent.detect import is_roblox_window, mentions_roblox, process_names, rank_process_window
from nexus_agent.platform.base import ClipboardError, GameWindow

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SW_RESTORE = 9
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
MAPVK_VK_TO_VSC = 0

SCAN_CODES = {
    "ctrl": 0x1D,
    "shift": 0x2A,
    "alt": 0x38,
    "tab": 0x0F,
    "space": 0x39,
    "esc": 0x01,
    "slash": 0x35,
    "semicolon": 0x27,
    "backtick": 0x29,
    "lbracket": 0x1A,
    "rbracket": 0x1B,
}
SCAN_V = 0x2F
CLIPBOARD_RETRIES = 12
CLIPBOARD_RETRY_DELAY = 0.05


TH32CS_SNAPPROCESS = 0x2
INVALID_HANDLE = ctypes.c_void_p(-1).value


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", INPUT_UNION)]


class _Win32:
    def __init__(self) -> None:
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        u, k = self.user32, self.kernel32

        self.enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        u.EnumWindows.argtypes = [self.enum_proc, wintypes.LPARAM]
        u.EnumWindows.restype = wintypes.BOOL
        u.IsWindowVisible.argtypes = [wintypes.HWND]
        u.IsWindowVisible.restype = wintypes.BOOL
        u.IsWindow.argtypes = [wintypes.HWND]
        u.IsWindow.restype = wintypes.BOOL
        u.IsIconic.argtypes = [wintypes.HWND]
        u.IsIconic.restype = wintypes.BOOL
        u.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        u.GetWindowTextLengthW.restype = ctypes.c_int
        u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.GetWindowTextW.restype = ctypes.c_int
        u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.GetClassNameW.restype = ctypes.c_int
        u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        u.GetWindowThreadProcessId.restype = wintypes.DWORD
        u.GetForegroundWindow.argtypes = []
        u.GetForegroundWindow.restype = wintypes.HWND
        u.SetForegroundWindow.argtypes = [wintypes.HWND]
        u.SetForegroundWindow.restype = wintypes.BOOL
        u.BringWindowToTop.argtypes = [wintypes.HWND]
        u.BringWindowToTop.restype = wintypes.BOOL
        u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        u.ShowWindow.restype = wintypes.BOOL
        u.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
        u.AttachThreadInput.restype = wintypes.BOOL
        u.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
        u.SendInput.restype = wintypes.UINT
        u.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
        u.MapVirtualKeyW.restype = wintypes.UINT
        u.OpenClipboard.argtypes = [wintypes.HWND]
        u.OpenClipboard.restype = wintypes.BOOL
        u.CloseClipboard.argtypes = []
        u.CloseClipboard.restype = wintypes.BOOL
        u.EmptyClipboard.argtypes = []
        u.EmptyClipboard.restype = wintypes.BOOL
        u.GetClipboardData.argtypes = [wintypes.UINT]
        u.GetClipboardData.restype = ctypes.c_void_p
        u.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
        u.SetClipboardData.restype = ctypes.c_void_p
        u.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
        u.IsClipboardFormatAvailable.restype = wintypes.BOOL
        u.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
        u.RegisterClipboardFormatW.restype = wintypes.UINT

        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.OpenProcess.restype = wintypes.HANDLE
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        k.CloseHandle.restype = wintypes.BOOL
        k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        k.QueryFullProcessImageNameW.restype = wintypes.BOOL
        k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        k.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        k.Process32FirstW.restype = wintypes.BOOL
        k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        k.Process32NextW.restype = wintypes.BOOL
        k.GetCurrentThreadId.argtypes = []
        k.GetCurrentThreadId.restype = wintypes.DWORD
        k.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
        k.GlobalAlloc.restype = ctypes.c_void_p
        k.GlobalLock.argtypes = [ctypes.c_void_p]
        k.GlobalLock.restype = ctypes.c_void_p
        k.GlobalUnlock.argtypes = [ctypes.c_void_p]
        k.GlobalUnlock.restype = wintypes.BOOL
        k.GlobalFree.argtypes = [ctypes.c_void_p]
        k.GlobalFree.restype = ctypes.c_void_p


class WindowsPlatform:
    name = "windows"

    def __init__(self, config) -> None:
        if sys.platform != "win32":
            raise RuntimeError("WindowsPlatform can only be used on Windows")
        self._config = config
        self._w = _Win32()

    def is_supported(self) -> bool:
        return sys.platform == "win32"

    def _title(self, hwnd) -> str:
        u = self._w.user32
        length = u.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return ""
        buffer = ctypes.create_unicode_buffer(length + 1)
        u.GetWindowTextW(hwnd, buffer, length + 1)
        return buffer.value

    def _process(self, pid: int) -> str:
        k = self._w.kernel32
        handle = k.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return ""
        try:
            size = wintypes.DWORD(1024)
            buffer = ctypes.create_unicode_buffer(size.value)
            if not k.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                return ""
            return os.path.basename(buffer.value)
        finally:
            k.CloseHandle(handle)

    def _class(self, hwnd) -> str:
        buffer = ctypes.create_unicode_buffer(256)
        self._w.user32.GetClassNameW(hwnd, buffer, 256)
        return buffer.value

    def _snapshot_names(self) -> dict[int, str]:
        k = self._w.kernel32
        names: dict[int, str] = {}
        snapshot = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if not snapshot or int(snapshot) == INVALID_HANDLE:
            return names
        try:
            entry = PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
            more = k.Process32FirstW(snapshot, ctypes.byref(entry))
            while more:
                names[int(entry.th32ProcessID)] = entry.szExeFile
                more = k.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            k.CloseHandle(snapshot)
        return names

    def _scan(self) -> list[tuple[GameWindow, str, bool]]:
        u = self._w.user32
        needle = self._config.game_title_contains or "Roblox"
        configured = self._config.game_process_names
        rows: list[tuple[GameWindow, str, bool]] = []
        snapshot: dict[int, str] | None = None

        def visit(hwnd, _lparam):
            nonlocal snapshot
            try:
                if not u.IsWindowVisible(hwnd):
                    return True
                title = self._title(hwnd)
                window_class = self._class(hwnd)
                if not title and window_class != "WINDOWSCLIENT":
                    return True
                pid = wintypes.DWORD(0)
                u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                process = self._process(pid.value)
                if not process:
                    if snapshot is None:
                        snapshot = self._snapshot_names()
                    process = snapshot.get(int(pid.value), "")
                window = GameWindow(int(hwnd or 0), title, int(pid.value), process or "")
                rows.append((window, window_class, is_roblox_window(title, window_class, process, configured, needle)))
            except Exception:
                return True
            return True

        callback = self._w.enum_proc(visit)
        u.EnumWindows(callback, 0)
        return rows

    def _by_process(self) -> GameWindow | None:
        u = self._w.user32
        known = process_names(self._config.game_process_names)
        snapshot = self._snapshot_names()
        roblox_pids = {pid for pid, name in snapshot.items() if name.lower() in known}
        if not roblox_pids:
            return None
        best: tuple[int, GameWindow] | None = None

        def visit(hwnd, _lparam):
            nonlocal best
            try:
                pid = wintypes.DWORD(0)
                u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if int(pid.value) not in roblox_pids:
                    return True
                rank = rank_process_window(bool(u.IsWindowVisible(hwnd)), self._title(hwnd), self._class(hwnd))
                if rank <= 0:
                    return True
                window = GameWindow(int(hwnd or 0), self._title(hwnd), int(pid.value), snapshot.get(int(pid.value), ""))
                if best is None or rank > best[0]:
                    best = (rank, window)
            except Exception:
                return True
            return True

        callback = self._w.enum_proc(visit)
        u.EnumWindows(callback, 0)
        if best is not None and best[0] >= 5:
            return best[1]
        return None

    def still_running(self, window: GameWindow) -> bool:
        return self._still_game(window)

    def find_game(self) -> GameWindow | None:
        found = [w for w, _cls, ok in self._scan() if ok]
        if not found:
            try:
                return self._by_process()
            except Exception:
                return None
        foreground = int(self._w.user32.GetForegroundWindow() or 0)
        for window in found:
            if window.handle == foreground:
                return window
        return found[0]

<<<<<<< HEAD
    def roblox_running(self) -> bool:
        wanted = process_names(self._config.game_process_names)
        try:
            names = {name.lower() for name in self._snapshot_names().values()}
        except Exception:
            names = set()
        if names & wanted:
            return True
        try:
            return self.find_game() is not None
        except Exception:
            return False

=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    def describe_windows(self) -> list[str]:
        lines = []
        for window, window_class, ok in self._scan():
            if ok or mentions_roblox(window.title, window_class, window.process):
                lines.append(f"{'MATCH' if ok else 'seen '}  title='{window.title}'  class={window_class}  program={window.process or 'unknown'}")
        return lines

    def _still_game(self, window: GameWindow) -> bool:
        u = self._w.user32
        hwnd = wintypes.HWND(window.handle)
        if not u.IsWindow(hwnd):
            return False
        pid = wintypes.DWORD(0)
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return int(pid.value) == window.pid

    def _foreground_is(self, window: GameWindow) -> bool:
        return int(self._w.user32.GetForegroundWindow() or 0) == window.handle

    def focus(self, window: GameWindow) -> bool:
        u, k = self._w.user32, self._w.kernel32
        if not self._still_game(window):
            return False
        hwnd = wintypes.HWND(window.handle)
        if u.IsIconic(hwnd):
            u.ShowWindow(hwnd, SW_RESTORE)
        u.SetForegroundWindow(hwnd)
        if not self._foreground_is(window):
            foreground = u.GetForegroundWindow()
            other = u.GetWindowThreadProcessId(foreground, None) if foreground else 0
            ours = k.GetCurrentThreadId()
            attached = bool(other) and other != ours and u.AttachThreadInput(ours, other, True)
            try:
                u.BringWindowToTop(hwnd)
                u.SetForegroundWindow(hwnd)
            finally:
                if attached:
                    u.AttachThreadInput(ours, other, False)
        time.sleep(0.15)
        return self._foreground_is(window)

    def _open_clipboard(self) -> None:
        u = self._w.user32
        for _ in range(CLIPBOARD_RETRIES):
            if u.OpenClipboard(None):
                return
            time.sleep(CLIPBOARD_RETRY_DELAY)
        raise ClipboardError("Windows clipboard is busy. Close the app that is using it and try again")

    def _hint_format(self, name: str, value: int | None) -> None:
        u, k = self._w.user32, self._w.kernel32
        fmt = u.RegisterClipboardFormatW(name)
        if not fmt:
            return
        handle = k.GlobalAlloc(GMEM_MOVEABLE, 4)
        if not handle:
            return
        pointer = k.GlobalLock(handle)
        if not pointer:
            k.GlobalFree(handle)
            return
        ctypes.c_uint32.from_address(pointer).value = value or 0
        k.GlobalUnlock(handle)
        if not u.SetClipboardData(fmt, handle):
            k.GlobalFree(handle)

    def set_clipboard(self, text: str) -> None:
        u, k = self._w.user32, self._w.kernel32
        data = text.encode("utf-16-le") + b"\x00\x00"
        self._open_clipboard()
        try:
            if not u.EmptyClipboard():
                raise ClipboardError("Could not clear the Windows clipboard")
            handle = k.GlobalAlloc(GMEM_MOVEABLE, len(data))
            if not handle:
                raise ClipboardError("Not enough memory to use the clipboard")
            pointer = k.GlobalLock(handle)
            if not pointer:
                k.GlobalFree(handle)
                raise ClipboardError("Could not lock clipboard memory")
            ctypes.memmove(pointer, data, len(data))
            k.GlobalUnlock(handle)
            if not u.SetClipboardData(CF_UNICODETEXT, handle):
                k.GlobalFree(handle)
                raise ClipboardError("Windows refused the clipboard update")
            for hint in ("CanIncludeInClipboardHistory", "CanUploadToCloudClipboard"):
                self._hint_format(hint, 0)
            self._hint_format("ExcludeClipboardContentFromMonitorProcessing", 0)
        finally:
            u.CloseClipboard()

    def get_clipboard(self) -> str | None:
        u, k = self._w.user32, self._w.kernel32
        if not u.IsClipboardFormatAvailable(CF_UNICODETEXT):
            return None
        try:
            self._open_clipboard()
        except ClipboardError:
            return None
        try:
            handle = u.GetClipboardData(CF_UNICODETEXT)
            if not handle:
                return None
            pointer = k.GlobalLock(handle)
            if not pointer:
                return None
            try:
                return ctypes.wstring_at(pointer)
            finally:
                k.GlobalUnlock(handle)
        finally:
            u.CloseClipboard()

    def clear_clipboard(self) -> None:
        u = self._w.user32
        try:
            self._open_clipboard()
        except ClipboardError:
            return
        try:
            u.EmptyClipboard()
        finally:
            u.CloseClipboard()

    def _scan(self, key: str) -> int | None:
        if key in SCAN_CODES:
            return SCAN_CODES[key]
        if len(key) == 1:
            scan = self._w.user32.MapVirtualKeyW(ord(key.upper()), MAPVK_VK_TO_VSC)
            return scan or None
        if key.startswith("f") and key[1:].isdigit():
            scan = self._w.user32.MapVirtualKeyW(0x70 + int(key[1:]) - 1, MAPVK_VK_TO_VSC)
            return scan or None
        return None

    def _send_scan(self, scan: int, up: bool) -> bool:
        flags = KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0)
        item = INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(0, scan, flags, 0, None))
        return self._w.user32.SendInput(1, ctypes.byref(item), ctypes.sizeof(INPUT)) == 1

    def _chord(self, scans: list[int]) -> bool:
        pressed: list[int] = []
        ok = True
        try:
            for scan in scans:
                ok = self._send_scan(scan, False) and ok
                pressed.append(scan)
                time.sleep(0.02)
        finally:
            for scan in reversed(pressed):
                ok = self._send_scan(scan, True) and ok
                time.sleep(0.02)
        return ok

    def press_hotkey(self, parts: list[str]) -> bool:
        scans = [self._scan(p) for p in parts]
        if not parts or any(s is None for s in scans):
            return False
        return self._chord([s for s in scans if s is not None])

<<<<<<< HEAD
    def press_enter(self) -> bool:
        return self._chord([0x1C])

=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    def paste(self) -> bool:
        return self._chord([SCAN_CODES["ctrl"], SCAN_V])
