

def test_agent_settings_validate_hotkey_and_forward():
    import pytest

    from shell import Shell

    seen = {}
    shell = Shell(type("U", (), {"snapshot": lambda self: {}})(), "1", leave=lambda: None)
    shell.agent_hooks = {"settings": lambda: dict(seen), "apply": lambda values: seen.update(values)}
    saved = shell.set_agent_settings({"panel_hotkey": " F2 ", "auto_paste": True})
    assert saved["panel_hotkey"] == "f2"
    assert saved["auto_paste"] is True
    assert saved["remember_panel"] is True
    with pytest.raises(ValueError):
        shell.set_agent_settings({"panel_hotkey": "enter"})
