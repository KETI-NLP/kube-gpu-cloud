"""Separate source and user clients sharing only the HTTP transport."""

from gpu_platform_client.client import ApiError, Client


class ObservationSourceClient:
    def __init__(self, url, token, **kwargs):
        self.client = Client(url, token, **kwargs)

    def append_batch(self, envelope):
        return self.client.request("POST", "/internal/v1/observation-batches", json=envelope)

    def get_receipt(self, session, sequence):
        return self._get(f"/internal/v1/observation-sessions/{session}/receipts/{sequence}")

    def list_sessions(self):
        return self.client.request("GET", "/internal/v1/observation-sessions")

    def get_session(self, session):
        return self._get(f"/internal/v1/observation-sessions/{session}")

    def _get(self, path):
        try:
            return self.client.request("GET", path)
        except ApiError as error:
            if error.status == 404:
                return None
            raise

    def close(self):
        self.client.close()


class ObservationClient:
    def __init__(self, client):
        self.client = client

    def register(self, values, revision, key):
        return self.client.request(
            "POST",
            "/api/v1/observation-sources",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def revoke(self, source, revision, reason, key):
        return self.client.request(
            "POST",
            f"/api/v1/observation-sources/{source}:revoke",
            json={"reason": reason},
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def get_session(self, session):
        return self.client.request("GET", f"/api/v1/observation-sessions/{session}")

    def get_receipt(self, session, sequence):
        return self.client.request(
            "GET", f"/api/v1/observation-sessions/{session}/receipts/{sequence}"
        )
