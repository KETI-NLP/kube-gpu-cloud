"""Request-local credential bridge for the existing hashed-credential identity port.

Only the identity adapter consumes this value. Machine credentials still use their
own repositories and audiences. Never log or persist the raw request credential.
"""

from contextvars import ContextVar

request_credential: ContextVar[str | None] = ContextVar("request_credential", default=None)
