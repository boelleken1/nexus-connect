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
<<<<<<< HEAD
    handle: str | None = None
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
