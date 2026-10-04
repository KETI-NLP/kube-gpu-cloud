"""Deterministic suspended Job/Volcano compiler. No API calls or executable authority."""

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime

from gpu_platform_contracts.planning import DraftError, canonical, plan_workload, revision_document
from gpu_platform_contracts.workload_bindings import SecretBinding, StorageBinding, WorkloadBinding
from gpu_platform_contracts.workloads import PolicySnapshot, WorkloadSpec

LABEL = "gpu-platform.dev/attempt"
RANK = "gpu-platform.dev/node-rank"
SCOPE = "gpu-platform.dev/workload-scope"
HASH = "gpu-platform.dev/spec-hash"
GROUP = "scheduling.k8s.io/group-name"
QUEUE = "scheduling.volcano.sh/queue-name"


def fingerprint(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def policy_digest(policy):
    return fingerprint(PolicySnapshot.model_validate(policy).model_dump(mode="json"))


def literal(value):
    # Kubelet expands $(NAME) in command/args and literal env values, even without a shell.
    return value.replace("$", "$$")


def require(condition, code):
    if not condition:
        raise DraftError(code, ("binding",))


@dataclass(frozen=True)
class CompiledWorkload:
    raw: bytes

    @property
    def body(self):
        return json.loads(self.raw)

    @property
    def sha256(self):
        return hashlib.sha256(self.raw).hexdigest()

    def summary(self):
        b = self.body
        return {
            "state": b["state"],
            "sha256": self.sha256,
            "revision_sha256": b["revision_sha256"],
            "objects": [{"kind": o["kind"], "name": o["metadata"]["name"]} for o in b["objects"]],
            "execution_enabled": False,
            "reservation_created": False,
            "dependencies_verified": False,
        }


def compile_workload(spec, policy, binding, *, now=None):
    now = now or datetime.now(UTC)
    require(now.tzinfo is not None and now.utcoffset() is not None, "AwareTimeRequired")
    s, p, b = (
        WorkloadSpec.model_validate(spec),
        PolicySnapshot.model_validate(policy),
        WorkloadBinding.model_validate(binding),
    )
    plan = plan_workload(s, p, now=now)
    require(s.adapter in {"container-v1", "torchrun-v1"}, "CompilerCapabilityUnavailable")
    require(b.runtime_class is None, "ServingRuntimeClassBindingUnavailable")
    if s.adapter == "torchrun-v1":
        names = {e.name for e in s.environment} | {r.environment_name for r in s.secret_refs}
        require(
            all(not name.startswith("PET_") and name != "PYTHON_EXEC" for name in names),
            "LauncherEnvironmentReserved",
        )
    require(
        (
            s.checkpoint.mode == "none"
            and b.checkpoint_profile is None
            and b.checkpoint_restore is None
            or s.checkpoint.mode == "sdk-v1"
            and b.checkpoint_profile == "user-checkpoint-v1"
            and s.adapter == "torchrun-v1"
            and s.resources.nodes == 2
        )
        and (
            (s.reporting.mode == "none" and b.report_profile is None)
            or (
                s.reporting.mode == "sdk-v1"
                and s.adapter == "torchrun-v1"
                and s.resources.nodes == 2
                and b.report_profile == "user-training-report-v1"
            )
        ),
        "ReportCheckpointBindingUnavailable",
    )
    require(
        plan["revision_sha256"] == b.revision_sha256 and policy_digest(p) == b.policy_sha256,
        "RevisionPolicyMismatch",
    )
    require(b.issued_at <= now < b.expires_at <= p.expires_at, "BindingExpiredOrFuture")
    require(
        (b.deadline - b.issued_at).total_seconds() <= s.max_allocated_seconds,
        "DeadlineExceedsLimit",
    )
    remaining = int((b.deadline - now).total_seconds())
    require(remaining >= 1, "DeadlineExpired")
    require(len(b.nodes) == s.resources.nodes, "NodeCountMismatch")
    require(b.gpu_class == s.resources.gpu_class, "GPUClassBindingMismatch")
    require(b.network.profile == s.network_profile, "NetworkBindingMismatch")
    require((s.adapter == "torchrun-v1") == (b.queue is not None), "QueueBindingMismatch")
    images = {i.architecture: i.reference for i in s.images}
    require(all(n.architecture in images for n in b.nodes), "NodeImageMismatch")
    required_storage = {(n.rank, r.storage_id) for n in b.nodes for r in s.storage_refs}
    require(
        {(r.rank, r.storage_id) for r in b.storage} == required_storage, "StorageBindingMismatch"
    )
    require(
        {r.secret_id for r in b.secrets} == {r.secret_id for r in s.secret_refs},
        "SecretBindingMismatch",
    )
    require(
        all(
            not (r.mount_path == "/tmp" or r.mount_path.startswith("/tmp/")) for r in s.storage_refs
        ),
        "ScratchMountConflict",
    )
    normalized = revision_document(s)
    require(
        (len(canonical(normalized)) + 8192) * len(b.nodes) <= 16 * 1024 * 1024,
        "CompiledPlanBudgetExceeded",
    )
    by_claim: dict[str, StorageBinding] = {}
    claim_ranks: dict[str, set[int]] = {}
    claim_writable: dict[str, bool] = {}
    writable_ids = {r.storage_id for r in s.storage_refs if not r.read_only}
    for ref in b.storage:
        old = by_claim.setdefault(ref.claim.name, ref)
        require(
            (old.claim, old.volume, old.access_mode) == (ref.claim, ref.volume, ref.access_mode),
            "ConflictingClaimBinding",
        )
        claim_ranks.setdefault(ref.claim.name, set()).add(ref.rank)
        claim_writable[ref.claim.name] = (
            claim_writable.get(ref.claim.name, False) or ref.storage_id in writable_ids
        )
    for name, ref in by_claim.items():
        used, writable = claim_ranks[name], claim_writable[name]
        require(not writable or ref.access_mode != "ReadOnlyMany", "StorageAccessModeMismatch")
        require(
            len(used) == 1
            or ref.access_mode
            in ({"ReadWriteMany"} if writable else {"ReadOnlyMany", "ReadWriteMany"}),
            "StorageMultiNodeConflict",
        )
    by_secret: dict[str, SecretBinding] = {}
    for secret in b.secrets:
        old_secret = by_secret.setdefault(secret.object.name, secret)
        require(
            (old_secret.object, old_secret.resource_version)
            == (secret.object, secret.resource_version),
            "ConflictingSecretBinding",
        )
    prefix = "uw-" + b.attempt_id.hex
    labels = {LABEL: str(b.attempt_id)}

    def meta(name):
        return {"name": name, "namespace": b.namespace.name, "labels": dict(labels)}

    def seal(obj):
        obj["metadata"].setdefault("annotations", {})[HASH] = fingerprint(obj)
        return obj

    peer = {"podSelector": {"matchLabels": labels}}
    dns = [
        {"ipBlock": {"cidr": str(ip) + ("/32" if ip.version == 4 else "/128")}}
        for ip in b.network.dns_addresses
    ]
    objects = [
        seal(
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "NetworkPolicy",
                "metadata": meta(prefix + "-net"),
                "spec": {
                    "podSelector": {"matchLabels": labels},
                    "policyTypes": ["Ingress", "Egress"],
                    "ingress": [{"from": [peer]}],
                    "egress": [
                        {"to": [peer]},
                        {
                            "to": dns,
                            "ports": [{"protocol": proto, "port": 53} for proto in ("UDP", "TCP")],
                        },
                    ],
                },
            }
        )
    ]
    if b.queue:
        total = plan["resources"]
        resources = {"cpu": f"{total['cpu_millicores']}m", "memory": str(total["memory_bytes"])}
        if b.gpu_resource:
            resources[b.gpu_resource] = str(total["gpu"])
        objects.append(
            seal(
                {
                    "apiVersion": "scheduling.volcano.sh/v1beta1",
                    "kind": "PodGroup",
                    "metadata": meta(prefix),
                    "spec": {
                        "minMember": s.resources.nodes,
                        "queue": b.queue.name,
                        "minResources": resources,
                    },
                }
            )
        )
        objects.append(
            seal(
                {
                    "apiVersion": "v1",
                    "kind": "Service",
                    "metadata": meta(prefix + "-rdzv"),
                    "spec": {
                        "type": "ClusterIP",
                        "publishNotReadyAddresses": True,
                        "selector": {**labels, RANK: "0"},
                        "ports": [
                            {"name": "rdzv", "protocol": "TCP", "port": 29500, "targetPort": 29500}
                        ],
                    },
                }
            )
        )
    secrets = {r.secret_id: r for r in b.secrets}
    storage = {(r.rank, r.storage_id): r for r in b.storage}
    for node in b.nodes:
        volumes = [
            {
                "name": "scratch",
                "emptyDir": {
                    "medium": "Memory",
                    "sizeLimit": str(
                        max(1, min(134217728, s.resources.memory_bytes_per_node // 8))
                    ),
                },
            }
        ]
        mounts: list[dict[str, str | bool]] = [{"name": "scratch", "mountPath": "/tmp"}]
        for i, mount_ref in enumerate(sorted(s.storage_refs, key=lambda r: r.mount_path)):
            resolved = storage[node.rank, mount_ref.storage_id]
            volumes.append(
                {
                    "name": f"storage-{i}",
                    "persistentVolumeClaim": {
                        "claimName": resolved.claim.name,
                        "readOnly": mount_ref.read_only,
                    },
                }
            )
            mounts.append(
                {
                    "name": f"storage-{i}",
                    "mountPath": mount_ref.mount_path,
                    "readOnly": mount_ref.read_only,
                }
            )
        env = [{"name": e["name"], "value": literal(e["value"])} for e in normalized["environment"]]
        env.extend(
            {
                "name": r.environment_name,
                "valueFrom": {
                    "secretKeyRef": {
                        "name": secrets[r.secret_id].object.name,
                        "key": r.key,
                        "optional": False,
                    }
                },
            }
            for r in sorted(s.secret_refs, key=lambda r: r.environment_name)
        )
        if b.report_profile:
            env.extend(
                [
                    {"name": "GPU_PLATFORM_ATTEMPT_ID", "value": str(b.attempt_id)},
                    {"name": "GPU_PLATFORM_NODE_RANK", "value": str(node.rank)},
                    {"name": "GPU_PLATFORM_REPORT_PROFILE", "value": b.report_profile},
                    {
                        "name": "GPU_PLATFORM_POD_UID",
                        "valueFrom": {
                            "fieldRef": {"apiVersion": "v1", "fieldPath": "metadata.uid"}
                        },
                    },
                ]
            )
        if b.checkpoint_profile:
            from gpu_platform_agent.user_checkpoints import checkpoint_environment

            env.extend(checkpoint_environment(s, b, node.rank))
        argv = list(s.argv)
        if b.queue:
            argv = [
                "torchrun",
                "--nnodes",
                str(s.resources.nodes),
                "--nproc-per-node",
                str(s.resources.processes_per_node),
                "--node-rank",
                str(node.rank),
                "--master-addr",
                f"{prefix}-rdzv.{b.namespace.name}.svc",
                "--master-port",
                "29500",
                "--rdzv-backend",
                "static",
                "--rdzv-endpoint",
                f"{prefix}-rdzv.{b.namespace.name}.svc:29500",
                "--rdzv-id",
                str(b.attempt_id),
                "--max-restarts",
                "0",
                "--",
                *argv,
            ]
        requests = {
            "cpu": f"{s.resources.cpu_millicores_per_node}m",
            "memory": str(s.resources.memory_bytes_per_node),
        }
        if b.gpu_resource:
            requests[b.gpu_resource] = str(s.resources.gpu_per_node)
        annotations = {
            "gpu-platform.dev/deadline": b.deadline.isoformat(),
            "gpu-platform.dev/revision": b.revision_sha256,
        }
        if b.queue:
            annotations.update({GROUP: prefix, QUEUE: b.queue.name})
        pod = {
            "restartPolicy": "Never",
            "schedulerName": "volcano" if b.queue else "default-scheduler",
            "serviceAccountName": b.service_account.name,
            "automountServiceAccountToken": False,
            "enableServiceLinks": False,
            "hostNetwork": False,
            "hostPID": False,
            "hostIPC": False,
            "terminationGracePeriodSeconds": 5,
            "nodeSelector": {"kubernetes.io/arch": node.architecture, "kubernetes.io/os": "linux"},
            "affinity": {
                "nodeAffinity": {
                    "requiredDuringSchedulingIgnoredDuringExecution": {
                        "nodeSelectorTerms": [
                            {
                                "matchFields": [
                                    {
                                        "key": "metadata.name",
                                        "operator": "In",
                                        "values": [node.name],
                                    }
                                ]
                            }
                        ]
                    }
                }
            },
            "securityContext": {
                "runAsNonRoot": True,
                "runAsUser": b.run_as_user,
                "runAsGroup": b.run_as_group,
                "fsGroup": b.run_as_group,
                "seccompProfile": {"type": "RuntimeDefault"},
            },
            "containers": [
                {
                    "name": "workload",
                    "image": images[node.architecture],
                    "imagePullPolicy": "IfNotPresent",
                    "command": [literal(argv[0])],
                    "args": [literal(a) for a in argv[1:]],
                    "workingDir": s.working_directory,
                    "env": env,
                    "resources": {"requests": dict(requests), "limits": dict(requests)},
                    "volumeMounts": mounts,
                    "securityContext": {
                        "privileged": False,
                        "allowPrivilegeEscalation": False,
                        "readOnlyRootFilesystem": True,
                        "capabilities": {"drop": ["ALL"]},
                    },
                }
            ],
            "volumes": volumes,
        }
        objects.append(
            seal(
                {
                    "apiVersion": "batch/v1",
                    "kind": "Job",
                    "metadata": meta(f"{prefix}-r{node.rank}"),
                    "spec": {
                        "suspend": True,
                        "parallelism": 1,
                        "completions": 1,
                        "backoffLimit": 0,
                        "podReplacementPolicy": "Failed",
                        "activeDeadlineSeconds": remaining,
                        "template": {
                            "metadata": {
                                "labels": {**labels, RANK: str(node.rank)},
                                "annotations": annotations,
                                "finalizers": ["gpu-platform.dev/terminal-evidence"],
                            },
                            "spec": pod,
                        },
                    },
                }
            )
        )
    body = {
        "contract": "compiled-user-workload-v1",
        "state": "CompiledSuspendedNotAdmitted",
        "revision_sha256": b.revision_sha256,
        "compiled_at": now.isoformat(),
        "binding": b.model_dump(
            mode="json",
            exclude={
                k
                for k in ("report_profile", "checkpoint_profile", "checkpoint_restore")
                if getattr(b, k) is None
            },
        ),
        "objects": objects,
        "execution_enabled": False,
        "reservation_created": False,
    }
    raw = canonical(body)
    require(len(raw) <= 16 * 1024 * 1024, "CompiledPlanTooLarge")
    return CompiledWorkload(raw)


def validate_compiled(plan, spec, policy, binding, *, now=None):
    now = now or datetime.now(UTC)
    body = plan.body
    compiled_at = datetime.fromisoformat(body["compiled_at"])
    b = WorkloadBinding.model_validate(binding)
    require(b.issued_at <= compiled_at <= now < b.expires_at, "CompiledPlanExpired")
    expected = compile_workload(spec, policy, b, now=compiled_at)
    require(plan.raw == expected.raw, "CompiledPlanMismatch")
