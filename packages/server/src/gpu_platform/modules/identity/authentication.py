"""Future provider boundary. No verifier is implemented or enabled by this declaration."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class VerifiedIdentity:
    issuer: str
    subject: str
    audience: tuple[str, ...]
    expires_at: datetime
    # Claims are not central roles and never grant policy_admin directly.


class CredentialVerifier(Protocol):
    def verify(self, credential: str) -> VerifiedIdentity:
        """Verify token type/signature/issuer/audience/expiry; fail closed via Problem.

        Implementations must not return unverified claims, persist raw tokens, or
        silently fall back to local authentication on provider/key errors.
        Token exchange/session binding and central mapping are separate use cases.
        """
        ...
