import ipaddress
from urllib.parse import urlsplit


class UrlError(ValueError):
    pass


def is_local_host(host: str) -> bool:
    host = host.strip("[]").lower()
    if host == "localhost" or host.endswith(".local") or host.endswith(".lan"):
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return "." not in host
    return address.is_loopback or address.is_private or address.is_link_local


def normalize_server_url(raw: str, allow_insecure: bool = False) -> str:
    text = (raw or "").strip()
    if not text:
        raise UrlError("Enter the Nexus Connect server address")
    if "://" not in text:
        probe = urlsplit("//" + text)
        scheme = "http" if probe.hostname and is_local_host(probe.hostname) else "https"
        text = f"{scheme}://{text}"
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https"):
        raise UrlError("The server address must start with http:// or https://")
    if not parts.hostname:
        raise UrlError("The server address has no host name")
    if parts.username or parts.password:
        raise UrlError("Do not put a username or password in the server address")
    try:
        parts.port
    except ValueError:
        raise UrlError("The server address has an invalid port")
    if parts.scheme == "http" and not (allow_insecure or is_local_host(parts.hostname)):
        raise UrlError("Use https:// for servers outside your local network")
    return f"{parts.scheme}://{parts.netloc}"


def agent_socket_url(base_url: str) -> str:
    parts = urlsplit(base_url)
    scheme = "wss" if parts.scheme == "https" else "ws"
    return f"{scheme}://{parts.netloc}/ws/agent"
