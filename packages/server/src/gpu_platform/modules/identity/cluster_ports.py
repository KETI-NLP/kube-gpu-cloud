from typing import Protocol

CLUSTER_AUDIENCE = "gpu-platform:cluster-reader:v1"


def reader_matches(lease, binding):
    central = lease.get("serving_group_id") is not None
    if central != (binding.get("contract") == "restricted-serving-reader-v1"):
        return False
    keys: tuple[str, ...] = ("cluster_uid", "namespace", "namespace_uid")
    keys += (
        ("project_id", "serving_group_id", "serving_lws_uid")
        if central
        else ("agent_id", "source_id")
    )
    return all(str(lease.get(k)) == binding.get(k) for k in keys)


class ClusterSessionRepository(Protocol):
    def get(self, tenant_id, lease_id) -> dict | None: ...
    def start(self, actor, lease, provider, issuer, revision) -> dict: ...
    def finish(self, row, state, error) -> dict: ...
    def event(self, actor, row, reason) -> None: ...
    def issue(self, row, token_hash) -> dict: ...
    def credential(self, token_hash) -> dict: ...
