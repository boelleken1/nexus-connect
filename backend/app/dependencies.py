from fastapi import Request


def get_hub(request: Request):
    return request.app.state.hub


def get_broadcasts(request: Request):
    return request.app.state.broadcasts


def get_agents(request: Request):
    return request.app.state.agents


def get_agent_hub(request: Request):
    return request.app.state.agent_hub


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None
