from dataclasses import dataclass


class ProviderError(Exception):
    pass


@dataclass(frozen=True)
class Identity:
    provider: str
    subject: str
    email: str | None
    email_verified: bool
    nonce: str | None
    name: str | None
    handle: str | None = None
