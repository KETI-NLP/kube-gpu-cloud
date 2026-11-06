"""Header-only ASGI middleware: no response buffering or background body readers."""


class PrivateHeaders:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        private = scope["type"] == "http" and (
            path.startswith(
                (
                    "/kubernetes/",
                    "/api/v1/user-workload",
                    "/api/v1/observation-",
                    "/internal/v1/observation-",
                    "/internal/v1/runtime-program:",
                    "/internal/v1/runtime-member:",
                    "/internal/v1/runtime-permissions:",
                    "/internal/v1/runtime-settlement:",
                    "/internal/v1/incident-driver-inputs/",
                    "/internal/v1/incident-pre-native-inputs/",
                    "/api/v1/principals",
                    "/api/v1/access-issuer",
                    "/api/v1/access-probe",
                    "/api/v1/cluster-access-leases/",
                    "/api/v1/cluster-issuer",
                    "/api/v1/cluster-reader",
                    "/api/v1/reader-provider",
                    "/api/v1/serving-deployments/",
                    "/api/v1/user-serving-deployments/",
                )
            )
            or path.endswith(":credential")
        )

        async def headers(message):
            if private and message["type"] == "http.response.start":
                message = {
                    **message,
                    "headers": [
                        (k, v)
                        for k, v in message.get("headers", [])
                        if k.lower() not in {b"cache-control", b"pragma"}
                    ]
                    + [(b"cache-control", b"no-store"), (b"pragma", b"no-cache")],
                }
            await send(message)

        await self.app(scope, receive, headers)
