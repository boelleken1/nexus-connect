import base64
import os
import sys
from pathlib import Path

from nexus_agent.config import config_dir

NAME = "device.key"
ENTROPY = b"nexus-connect-agent"


def _blob(data: bytes):
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buffer = ctypes.create_string_buffer(data, len(data))
    return Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char))), buffer


def _windows(data: bytes, protect: bool) -> bytes:
    import ctypes

    source, keep_source = _blob(data)
    entropy, keep_entropy = _blob(ENTROPY)
    out = type(source)()
    crypt = ctypes.windll.crypt32
    call = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    ok = call(ctypes.byref(source), None, ctypes.byref(entropy), None, None, 0, ctypes.byref(out))
    if not ok:
        raise OSError("DPAPI call failed")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)
        del keep_source, keep_entropy


def _path(directory: Path | None) -> Path:
    return (directory or config_dir()) / NAME


def save_key(key: str, directory: Path | None = None) -> bool:
    target = _path(directory)
    try:
        raw = key.encode("utf-8")
        data = _windows(raw, True) if sys.platform == "win32" else raw
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(".tmp")
        temp.write_text(base64.b64encode(data).decode("ascii"), encoding="ascii")
        if sys.platform != "win32":
            os.chmod(temp, 0o600)
        os.replace(temp, target)
        return True
    except Exception:
        return False


def load_key(directory: Path | None = None) -> str:
    try:
        data = base64.b64decode(_path(directory).read_text(encoding="ascii"))
        raw = _windows(data, False) if sys.platform == "win32" else data
        return raw.decode("utf-8")
    except Exception:
        return ""


def clear_key(directory: Path | None = None) -> None:
    try:
        _path(directory).unlink()
    except OSError:
        pass
