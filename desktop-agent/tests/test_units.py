import json
import sys

import pytest

from nexus_agent.config import AgentConfig, load_config, save_config
from nexus_agent.hotkeys import HotkeyError, parse_hotkey
from nexus_agent.models import InvalidJob, Job, validate_command
from nexus_agent.platform import create_platform
from nexus_agent.urls import UrlError, agent_socket_url, normalize_server_url


def test_https_enforced_for_public_hosts():
    assert normalize_server_url("nexus.example.com") == "https://nexus.example.com"
    assert normalize_server_url("localhost:8080") == "http://localhost:8080"
    assert normalize_server_url("192.168.1.20:8080") == "http://192.168.1.20:8080"
    with pytest.raises(UrlError):
        normalize_server_url("http://nexus.example.com")
    with pytest.raises(UrlError):
        normalize_server_url("https://user:pw@nexus.example.com")
    with pytest.raises(UrlError):
        normalize_server_url("ftp://nexus.example.com")
    assert agent_socket_url("https://a.example") == "wss://a.example/ws/agent"
    assert agent_socket_url("http://localhost:8000") == "ws://localhost:8000/ws/agent"


def test_hotkeys_never_allow_enter_or_windows_key():
    assert parse_hotkey("") == []
    assert parse_hotkey("Ctrl+Shift+P") == ["ctrl", "shift", "p"]
    assert parse_hotkey("f6") == ["f6"]
    for bad in ("enter", "ctrl+enter", "win+r", "ctrl+delete", "ctrl+ctrl+p", "ctrl", "a+b+c+d+e", "ctrl+%"):
        with pytest.raises(HotkeyError):
            parse_hotkey(bad)


def test_command_validation_rejects_multiline_and_empty():
    assert validate_command("CMD hello") == "CMD hello"
    for bad in ("", "   ", "a\nb", "a\rb", "a\x00b", "x" * 1001):
        with pytest.raises(InvalidJob):
            validate_command(bad)


def test_job_parsing_clamps_countdown_and_rejects_garbage():
    base = {"id": "b:1", "broadcastId": "b", "status": "queued", "command": "CMD x", "countdownSeconds": 999}
    assert Job.from_api(base).countdown_seconds == 60
    with pytest.raises(InvalidJob):
        Job.from_api({"id": "x"})
    with pytest.raises(InvalidJob):
        Job.from_api("nope")


def test_config_roundtrip_sanitizes(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"server_url": "http://localhost:8000", "agent_id": "bad id!", "game_process_names": ["../evil.exe", "RobloxPlayerBeta.exe"], "auto_paste": "yes", "unknown": 1}))
    config = load_config(path)
    assert config.agent_id != "bad id!" and len(config.agent_id) >= 8
    assert config.game_process_names == ["RobloxPlayerBeta.exe"]
    assert config.auto_paste is True
    again = load_config(path)
    assert again.agent_id == config.agent_id
    assert AgentConfig().auto_paste is False and AgentConfig().panel_hotkey == ""
    save_config(config, path)


@pytest.mark.skipif(sys.platform == "win32", reason="Linux import check")
def test_windows_module_imports_and_platform_is_unsupported_off_windows():
    import nexus_agent.platform.windows as windows

    assert windows.SCAN_CODES["ctrl"] == 0x1D
    platform = create_platform(AgentConfig())
    assert platform.is_supported() is False
    assert platform.find_game() is None
    with pytest.raises(Exception):
        platform.set_clipboard("x")
    with pytest.raises(RuntimeError):
        windows.WindowsPlatform(AgentConfig())


def test_roblox_detection_covers_store_hidden_and_browser_cases():
    from nexus_agent.detect import is_roblox_window, mentions_roblox

    names = ["RobloxPlayerBeta.exe"]
    assert is_roblox_window("Roblox", "WINDOWSCLIENT", "RobloxPlayerBeta.exe", names, "Roblox")
    assert is_roblox_window("Roblox", "Anything", "RobloxPlayerBeta.exe", names, "Roblox")
    assert is_roblox_window("Roblox", "ApplicationFrameWindow", "Windows10Universal.exe", names, "Roblox")
    assert is_roblox_window("Emergency Hamburg", "WINDOWSCLIENT", "", names, "Roblox")
    assert is_roblox_window("Roblox", "Chrome_WidgetWin_1", "", names, "Roblox")
    assert not is_roblox_window("Roblox - Google Chrome", "Chrome_WidgetWin_1", "chrome.exe", names, "Roblox")
    assert not is_roblox_window("Roblox - Google Chrome", "Chrome_WidgetWin_1", "", names, "Roblox")
<<<<<<< HEAD
    assert is_roblox_window("Roblox", "ApplicationFrameWindow", "ApplicationFrameHost.exe", names, "Roblox")
    assert is_roblox_window("Roblox", "SomeClass", "SomethingElse.exe", names, "Roblox")
    assert not is_roblox_window("Roblox", "Chrome_WidgetWin_1", "chrome.exe", names, "Roblox")
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    assert not is_roblox_window("Notepad", "Notepad", "notepad.exe", names, "Roblox")
    assert not is_roblox_window("", "Static", "RobloxPlayerBeta.exe", names, "Roblox")
    assert mentions_roblox("Roblox - Google Chrome", "x", "chrome.exe")
    assert not mentions_roblox("Notepad", "Notepad", "notepad.exe")


def test_roblox_is_kept_for_a_short_grace_period_when_one_scan_misses_it():
    from nexus_agent.detect import Memory, rank_process_window
    from nexus_agent.platform.base import GameWindow

    window = GameWindow(10, "Roblox", 99, "RobloxPlayerBeta.exe")
    memory = Memory(grace=8.0)
    assert memory.update(window, 100.0, lambda w: True) is window
    assert memory.update(None, 103.0, lambda w: True) is window
    assert memory.update(None, 103.5, lambda w: False) is None
    assert memory.update(window, 104.0, lambda w: True) is window
    assert memory.update(None, 113.0, lambda w: True) is None
    assert memory.update(None, 114.0, lambda w: True) is None
    assert rank_process_window(True, "Roblox", "WINDOWSCLIENT") > rank_process_window(True, "", "SomethingElse")
    assert rank_process_window(True, "x", "MSCTFIME UI") == 0
