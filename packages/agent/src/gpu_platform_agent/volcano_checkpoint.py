"""Volcano checkpoint composition; legacy DDP compiler and SDK bytes stay frozen."""

from gpu_platform_agent.checkpoint_jobs import binding, validate_execution
from gpu_platform_agent.checkpoint_jobs import verify_storage as legacy_verify_storage
from gpu_platform_agent.checkpoint_reporting import reporting_command
from gpu_platform_agent.journal import ProtocolError


def configure_manifest(config, attempt, result, context):
    """Pure composition. No claim status, permission, or execution authority is asserted."""
    validate_execution(context, config)
    service = result["service"]["spec"]
    service.pop("clusterIP")
    service["type"] = "ClusterIP"
    for rank, job in enumerate(result["ranks"]):
        pod = job["spec"]["template"]["spec"]
        claim: dict = {"claimName": config["checkpoint_storage"]["ranks"][rank]["claim_name"]}
        mount: dict = {"name": "checkpoint", "mountPath": "/checkpoint"}
        if context["mode"] == "restore":
            claim["readOnly"] = True
            mount["readOnly"] = True
        pod["volumes"].append({"name": "checkpoint", "persistentVolumeClaim": claim})
        container = pod["containers"][0]
        container["volumeMounts"].append(mount)
        container["env"] = [
            {
                "name": "GPU_PLATFORM_POD_UID",
                "valueFrom": {"fieldRef": {"apiVersion": "v1", "fieldPath": "metadata.uid"}},
            }
        ]
        container["command"][-1] = reporting_command(
            {
                **context,
                "attempt": attempt,
                "rank": rank,
                "binding_digest": binding(config),
                "rendezvous": f"tcp://gp-{attempt}-rdzv.{config['namespace']}.svc:29500",
            }
        )


class StorageRead:
    def __init__(self, api):
        self.api = api

    def request(self, method, path):
        if method != "GET":
            raise ProtocolError("storage verification is read-only")
        obj = self.api.request(method, path)
        if obj.get("metadata", {}).get("deletionTimestamp"):
            raise ProtocolError("checkpoint storage is deleting")
        return obj


def verify_storage(api, config):
    legacy_verify_storage(StorageRead(api), config)
