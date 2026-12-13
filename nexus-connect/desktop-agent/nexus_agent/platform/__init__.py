import sys

from nexus_agent.platform.base import ClipboardError, GamePlatform, GameWindow


def create_platform(config) -> GamePlatform:
    if sys.platform == "win32":
        from nexus_agent.platform.windows import WindowsPlatform

        return WindowsPlatform(config)
    from nexus_agent.platform.stub import UnsupportedPlatform

    return UnsupportedPlatform()


__all__ = ["ClipboardError", "GamePlatform", "GameWindow", "create_platform"]
