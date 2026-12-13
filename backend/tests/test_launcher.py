import importlib.util
import sys
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("nexus_launcher", Path(__file__).resolve().parents[2] / "standalone" / "launcher.py")
launcher = importlib.util.module_from_spec(SPEC)
sys.modules["nexus_launcher"] = launcher
SPEC.loader.exec_module(launcher)


def test_join_url_is_normalised():
    assert launcher.clean_join_url("https://nexus.example.com/") == "https://nexus.example.com"
    assert launcher.clean_join_url("nexus.example.com") == "https://nexus.example.com"
    assert launcher.clean_join_url("192.168.1.5:8080") == "http://192.168.1.5:8080"


@pytest.mark.parametrize("bad", ["", "ftp://x.com", "https://user:pw@x.com", "javascript:alert(1)"])
def test_join_url_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        launcher.clean_join_url(bad)


def test_shell_config_roundtrip(tmp_path):
    assert launcher.load_shell(tmp_path) == {}
    launcher.save_shell(tmp_path, {"mode": "join", "url": "https://a.b"})
    assert launcher.load_shell(tmp_path) == {"mode": "join", "url": "https://a.b"}


def test_app_window_uses_marker_and_private_profile(tmp_path, monkeypatch):
    fake = tmp_path / "browser"
    fake.write_text("")
    monkeypatch.setenv("NEXUS_SHELL_BROWSER", str(fake))
    seen = {}
    monkeypatch.setattr(launcher.subprocess, "Popen", lambda cmd, **k: seen.setdefault("cmd", cmd))
    assert launcher.open_app_window("https://a.b", tmp_path)
    joined = " ".join(seen["cmd"])
    assert "--app=https://a.b" in joined and "NexusConnectApp/" in joined and "shell-profile" in joined


def test_app_window_reports_missing_browser(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher, "find_shell_browser", lambda: None)
    assert launcher.open_app_window("https://a.b", tmp_path) is False
