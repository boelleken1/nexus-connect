_bridge = None


def register(bridge) -> None:
    global _bridge
    _bridge = bridge


def get():
    return _bridge
