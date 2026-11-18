"""Read the pinned API approval and the current executor ServiceAccount."""

from datetime import UTC, datetime

from gpu_platform_contracts.serving_placements import ServingPlacementProfile


def check(condition):
    if not condition:
        raise ValueError("OriginalNativeExecutionNotCurrent")


class ExecutionCurrent:
    """Use the existing central and gateway clients and a Kubernetes GET port.

    read_object accepts a fixed API resource path and returns its decoded
    object. Configure it with the operator's existing authenticated client.
    """

    def __init__(self, owner, operator, gateway, read_object, *, generation):
        check(type(generation) is int and generation > 0 and callable(read_object))
        self.owner = owner
        self.operator = operator
        self.gateway = gateway
        self.read_object = read_object
        self.generation = generation

    def __call__(self, placement, executor):
        runtime = placement.runtime
        deployment, project, scope_id, pool = map(
            str,
            (placement.deployment_id, placement.project_id, runtime.scope_id, placement.pool_id),
        )
        check(runtime.issued_at <= datetime.now(UTC) < runtime.expires_at)
        draft = self.owner.serving_deployment(deployment)
        check(
            draft["id"] == deployment
            and draft["state"] == "Draft"
            and draft["revision"] == placement.revision - 1
            and draft["reservation_created"] is False
            and draft["plan"]["revision_sha256"] == runtime.revision_sha256
        )
        scope = self.operator.serving_scope(project, scope_id)
        check(
            scope["scope_id"] == scope_id
            and scope["state"] == "Ready"
            and scope["cluster_uid"] == str(runtime.cluster_uid)
            and scope["executor_service_account"] == executor.name
            and datetime.fromisoformat(scope["expires_at"]) >= runtime.expires_at
        )
        policy = self.operator.user_workload_policy(project, pool)
        check(
            policy["policy_sha256"] == runtime.policy_sha256
            and datetime.fromisoformat(policy["policy"]["expires_at"]) >= runtime.expires_at
        )
        record = self.gateway.user_serving_placement(deployment, str(placement.profile_id))
        check(
            record["state"] == "Approved"
            and record["generation"] == self.generation
            and ServingPlacementProfile.model_validate(record["profile"]) == placement
        )
        namespace = runtime.namespace
        namespace_path = "/api/v1/namespaces/" + namespace.name
        for path, kind, selected in (
            (namespace_path, "Namespace", namespace),
            (namespace_path + "/serviceaccounts/" + executor.name, "ServiceAccount", executor),
        ):
            matches = [
                obj
                for obj in scope["objects"]
                if obj["kind"] == kind and obj["name"] == selected.name
            ]
            check(
                len(matches) == 1
                and matches[0]["state"] == "Ready"
                and matches[0]["observed_uid"] == str(selected.uid)
            )
            resource = self.read_object(path)
            metadata = resource["metadata"]
            check(
                resource["kind"] == kind
                and metadata["name"] == selected.name
                and metadata["uid"] == str(selected.uid)
                and not metadata.get("deletionTimestamp")
            )
            if kind == "ServiceAccount":
                check(metadata["namespace"] == namespace.name)
        check(datetime.now(UTC) < runtime.expires_at)
        return True
