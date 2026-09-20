"""HTTP credential context; authentication remains in the configured identity adapter."""

from gpu_platform.application.request_credential import request_credential


class RequestCredential:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        credential = None
        if scope["type"] == "http":
            values = [v for k, v in scope.get("headers", []) if k.lower() == b"authorization"]
            if len(values) == 1 and values[0].startswith(b"Bearer ") and len(values[0]) <= 4096:
                try:
                    credential = values[0][7:].decode("ascii")
                except UnicodeDecodeError:
                    pass
        state = request_credential.set(credential)
        try:
            await self.app(scope, receive, send)
        finally:
            request_credential.reset(state)
