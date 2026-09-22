"""Separate source and user clients sharing only the HTTP transport."""

from gpu_platform_client.client import ApiError, Client


class ObservationSourceClient:
    def __init__(self, url, token, **kwargs):
        kwargs["strict_response_limit"] = 131072
        self.client = Client(url, token, **kwargs)

    def append_batch(self, envelope):
        return self.client.request("POST", "/internal/v1/observation-batches", json=envelope)

    def get_receipt(self, session, sequence):
        return self._get(f"/internal/v1/observation-sessions/{session}/receipts/{sequence}")

    def archive_protocol(self):
        return self._get("/internal/v1/observation-archive-protocol")

    def get_archive(self, session, sequence):
        return self._get(f"/internal/v1/observation-sessions/{session}/archive/{sequence}")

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

    def decision(self, session):
        return self.client.request("GET", f"/api/v1/observation-sessions/{session}/decision")

    def raw(self, session, sequence):
        return self.client.request(
            "GET", f"/api/v1/observation-sessions/{session}/batches/{sequence}"
        )

    def retention_plan(self, source):
        return self.client.request("GET", f"/api/v1/observation-sources/{source}/retention-plan")

    def policy(self, source, values, revision, key):
        return self.client.request(
            "PUT",
            f"/api/v1/observation-sources/{source}/policy",
            json=values,
            headers={"If-Match": f'"{revision}"', "Idempotency-Key": key},
        )

    def bind(self, source, values, key):
        return self.client.request(
            "POST",
            f"/api/v1/observation-sources/{source}/bindings",
            json=values,
            headers={"Idempotency-Key": key},
        )

    def revoke_binding(self, source, binding, reason, key):
        return self.client.request(
            "POST",
            f"/api/v1/observation-sources/{source}/bindings:revoke",
            json={"binding_id": binding, "reason": reason},
            headers={"Idempotency-Key": key},
        )

    def bindings(self, session, *, after="00000000-0000-0000-0000-000000000000", limit=50):
        return self.client.request(
            "GET",
            f"/api/v1/observation-sessions/{session}/bindings",
            params={"after": after, "limit": limit},
        )

    def events(self, source, binding, *, after=0, limit=50):
        return self.client.request(
            "GET",
            f"/api/v1/observation-sources/{source}/bindings/{binding}/events",
            params={"after": after, "limit": limit},
        )

    def retain(self, source, envelope, reason, key):
        return self.client.request(
            "POST",
            f"/api/v1/observation-sources/{source}/retained",
            json={"envelope": envelope, "reason": reason},
            headers={"Idempotency-Key": key},
        )

    def retained(self, source, ident):
        return self.client.request("GET", f"/api/v1/observation-sources/{source}/retained/{ident}")

    def archive_status(self, session, sequence):
        return self.client.request(
            "GET", f"/api/v1/observation-sessions/{session}/archive/{sequence}"
        )

    def archive_change(self, session, sequence, action, reason, key, policy_revision=None):
        if action not in {"intent", "verify", "purge"}:
            raise ValueError("InvalidArchiveAction")
        headers = {"Idempotency-Key": key}
        if policy_revision is not None:
            headers["If-Match"] = f'"{policy_revision}"'
        return self.client.request(
            "POST",
            f"/api/v1/observation-sessions/{session}/archive/{sequence}:{action}",
            json={"reason": reason},
            headers=headers,
        )

    def archive_plan(self, session, sequence):
        return self.client.request(
            "GET", f"/api/v1/observation-sessions/{session}/archive/{sequence}/plan"
        )
