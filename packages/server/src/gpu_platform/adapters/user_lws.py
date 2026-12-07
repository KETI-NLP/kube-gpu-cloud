"""Pure two-node LWS compiler. Output is a private execution plan, never launch authority."""

import hashlib
from datetime import datetime, timedelta

from gpu_platform_contracts.planning import DraftError, canonical
from gpu_platform_contracts.serving_command import watchdog_argv
from gpu_platform_contracts.serving_gateway import TLS_ROOT, serving_gateway_binding
from gpu_platform_contracts.serving_resources import claim_references, pod_quantities
from gpu_platform_contracts.user_serving import UserServingDraft, serving_plan
from gpu_platform_contracts.workload_bindings import SecretBinding, StorageBinding, WorkloadBinding
from gpu_platform_contracts.workloads import PolicySnapshot

from gpu_platform.domain.execution_window import MAX_SERVING_WINDOW_MS, MAX_START_WINDOW_MS
from gpu_platform.domain.serving_execution import group_name

OWNER = "gpu-platform.dev/group-attempt"
DIGEST = "gpu-platform.dev/manifest-sha256"
ROLE = "gpu-platform.dev/role"


def require(condition, code):
    if not condition:
        raise DraftError(code, ("binding",))


def literal(value):
    return value.replace("$", "$$")


def pod_resources(spec, binding):
    return pod_quantities(
        binding,
        cpu=spec.resources.cpu_millicores_per_node,
        memory=spec.resources.memory_bytes_per_node,
        gpu=spec.resources.gpu_per_node,
    )


def compile_user_group(group, draft, policy, runtime, *, now, gateway=None):
    d = UserServingDraft.model_validate(draft)
    b = WorkloadBinding.model_validate(runtime)
    s, scope = d.spec, group["binding"]
    ingress = serving_gateway_binding(gateway) if gateway is not None else None
    if ingress:
        require(
            ingress.namespace.name != b.namespace.name and ingress.port == d.options.port,
            "GatewayBindingMismatch",
        )
        require(
            all(
                not (
                    r.mount_path == TLS_ROOT
                    or TLS_ROOT.startswith(r.mount_path + "/")
                    or r.mount_path.startswith(TLS_ROOT + "/")
                )
                for r in s.storage_refs
            ),
            "GatewayTLSPathReserved",
        )
    p = serving_plan(d, policy, now=now)
    require(b.revision_sha256 == p["revision_sha256"], "RevisionBindingMismatch")
    require(
        hashlib.sha256(
            canonical(PolicySnapshot.model_validate(policy).model_dump(mode="json"))
        ).hexdigest()
        == b.policy_sha256,
        "PolicyBindingMismatch",
    )
    require(
        b.issued_at <= now < b.expires_at <= PolicySnapshot.model_validate(policy).expires_at,
        "BindingExpiredOrFuture",
    )
    require(str(b.attempt_id) == str(group["attempt_id"]), "AttemptBindingMismatch")
    require(b.deadline == group["deadline"], "DeadlineBindingMismatch")
    if "start_before" not in group:
        # Bare legacy compiler inputs cannot invent a longer launch allowance.
        require(
            0 < (b.deadline - now).total_seconds() <= min(900, s.max_allocated_seconds + 30),
            "DeadlineExpiredOrUnbounded",
        )
    else:
        start = group["start_before"]
        if type(start) is str:
            try:
                start = datetime.fromisoformat(start)
            except ValueError:
                raise DraftError("DeadlineExpiredOrUnbounded", ("binding",)) from None
        require(
            isinstance(start, datetime)
            and start.tzinfo is not None
            and start.utcoffset() is not None,
            "DeadlineExpiredOrUnbounded",
        )
        # This is the original central grant's deadline, not current mutable pricing.
        require(
            timedelta(0) < start - now <= timedelta(milliseconds=MAX_START_WINDOW_MS)
            and timedelta(0) < b.deadline - start <= timedelta(seconds=s.max_allocated_seconds)
            and timedelta(0) < b.deadline - now <= timedelta(milliseconds=MAX_SERVING_WINDOW_MS),
            "DeadlineExpiredOrUnbounded",
        )
    require(
        b.report_profile is b.checkpoint_profile is b.checkpoint_restore is None,
        "ReportCheckpointBindingUnavailable",
    )
    require(
        str(b.cluster_uid) == scope["cluster_uid"]
        and b.namespace.name == scope["namespace"]
        and str(b.namespace.uid) == scope["namespace_uid"]
        and str(b.scope_id) == scope["scope_id"]
        and b.queue is not None
        and b.queue.name == scope["queue"]
        and str(b.queue.uid) == scope["queue_uid"],
        "ServingScopeBindingMismatch",
    )
    require(
        len(b.nodes) == len(scope["ranks"]) == 2
        and all(
            (n.name, str(n.uid), n.architecture)
            == (r["node_name"], r["node_uid"], r["architecture"])
            for n, r in zip(b.nodes, scope["ranks"], strict=True)
        ),
        "NodeBindingMismatch",
    )
    require(b.gpu_class == s.resources.gpu_class, "GPUClassBindingMismatch")
    require(b.network.profile == s.network_profile, "NetworkBindingMismatch")
    images = {i.architecture: i.reference for i in s.images}
    require(all(n.architecture in images for n in b.nodes), "NodeImageMismatch")
    require(
        {(r.rank, r.storage_id) for r in b.storage}
        == {(n.rank, r.storage_id) for n in b.nodes for r in s.storage_refs},
        "StorageBindingMismatch",
    )
    require(
        {r.secret_id for r in b.secrets} == {r.secret_id for r in s.secret_refs},
        "SecretBindingMismatch",
    )
    claims: dict[str, StorageBinding] = {}
    for ref in b.storage:
        old = claims.setdefault(ref.claim.name, ref)
        require(
            (old.claim, old.volume, old.access_mode) == (ref.claim, ref.volume, ref.access_mode),
            "ConflictingClaimBinding",
        )
        uses = [r for r in b.storage if r.claim.name == ref.claim.name]
        writable = any(
            not r.read_only and r.storage_id in {u.storage_id for u in uses} for r in s.storage_refs
        )
        require(not writable or ref.access_mode != "ReadOnlyMany", "StorageAccessModeMismatch")
        require(
            len({u.rank for u in uses}) == 1
            or ref.access_mode
            in ({"ReadWriteMany"} if writable else {"ReadOnlyMany", "ReadWriteMany"}),
            "StorageMultiNodeConflict",
        )
    secrets = {r.secret_id: r for r in b.secrets}
    secret_names: dict[str, SecretBinding] = {}
    for secret in b.secrets:
        old_secret = secret_names.setdefault(secret.object.name, secret)
        require(
            (old_secret.object, old_secret.resource_version)
            == (secret.object, secret.resource_version),
            "ConflictingSecretBinding",
        )
    storage = {(r.rank, r.storage_id): r for r in b.storage}
    name, labels = group_name(group["id"]), {OWNER: str(group["id"])}
    templates: list[dict] = []
    for node in b.nodes:
        mounts: list[dict[str, str | bool]] = [{"name": "scratch", "mountPath": "/tmp"}]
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
        for i, mount_ref in enumerate(sorted(s.storage_refs, key=lambda r: r.mount_path)):
            volumes.append(
                {
                    "name": f"storage-{i}",
                    "persistentVolumeClaim": {
                        "claimName": storage[node.rank, mount_ref.storage_id].claim.name,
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
        if ingress and node.rank == 0:
            volumes.append(
                {
                    "name": "serving-tls",
                    "secret": {
                        "secretName": ingress.tls_secret.name,
                        "optional": False,
                        "defaultMode": 288,
                        "items": [
                            {"key": key, "path": key} for key in ("tls.crt", "tls.key", "ca.crt")
                        ],
                    },
                }
            )
            mounts.append({"name": "serving-tls", "mountPath": TLS_ROOT, "readOnly": True})
        env = [
            {"name": e.name, "value": literal(e.value)}
            for e in sorted(s.environment, key=lambda e: e.name)
        ]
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
        if ingress and node.rank == 0:
            env.extend(
                {"name": name, "value": value}
                for name, value in (
                    ("GPU_PLATFORM_TLS_CERT", TLS_ROOT + "/tls.crt"),
                    ("GPU_PLATFORM_TLS_KEY", TLS_ROOT + "/tls.key"),
                    ("GPU_PLATFORM_TLS_CA", TLS_ROOT + "/ca.crt"),
                    ("GPU_PLATFORM_TLS_SERVER_NAME", ingress.tls_server_name),
                )
            )
        resources = pod_resources(s, b)
        pod_claims, container_claims = claim_references(b)
        command = watchdog_argv(d, b, node.rank)
        container = {
            "name": "engine",
            "image": images[node.architecture],
            "imagePullPolicy": "IfNotPresent",
            "command": [literal(a) for a in command[:4]],
            "args": [literal(a) for a in command[4:]],
            "workingDir": s.working_directory,
            "env": env,
            "resources": {
                "requests": dict(resources),
                "limits": dict(resources),
                **container_claims,
            },
            "volumeMounts": mounts,
            "securityContext": {
                "privileged": False,
                "allowPrivilegeEscalation": False,
                "readOnlyRootFilesystem": True,
                "capabilities": {"drop": ["ALL"]},
            },
        }
        if node.rank == 0:
            container["readinessProbe"] = {
                "tcpSocket": {"port": d.options.port},
                "periodSeconds": 2,
                "timeoutSeconds": 1,
            }
        templates.append(
            {
                "metadata": {
                    "labels": {**labels, ROLE: "leader" if node.rank == 0 else "worker"},
                    "annotations": {
                        "gpu-platform.dev/revision": p["revision_sha256"],
                        "gpu-platform.dev/deadline": b.deadline.isoformat(),
                    },
                },
                "spec": {
                    **pod_claims,
                    "restartPolicy": "Always",
                    "schedulerName": "volcano",
                    "serviceAccountName": b.service_account.name,
                    "automountServiceAccountToken": False,
                    "enableServiceLinks": False,
                    "hostNetwork": False,
                    "hostPID": False,
                    "hostIPC": False,
                    "terminationGracePeriodSeconds": 5,
                    "nodeSelector": {
                        "kubernetes.io/arch": node.architecture,
                        "kubernetes.io/os": "linux",
                    },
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
                    "containers": [container],
                    "volumes": volumes,
                },
            }
        )
    assert b.queue is not None
    if b.runtime_class is not None:
        for template in templates:
            template["spec"]["runtimeClassName"] = b.runtime_class.object.name
    body: dict = {
        "apiVersion": "leaderworkerset.x-k8s.io/v1",
        "kind": "LeaderWorkerSet",
        "metadata": {
            "name": name,
            "namespace": b.namespace.name,
            "labels": labels,
            "annotations": {
                OWNER: str(group["id"]),
                "scheduling.volcano.sh/queue-name": b.queue.name,
            },
        },
        "spec": {
            "replicas": 1,
            "startupPolicy": "LeaderCreated",
            "leaderWorkerTemplate": {
                "size": 2,
                "restartPolicy": "RecreateGroupOnPodRestart",
                "leaderTemplate": templates[0],
                "workerTemplate": templates[1],
            },
        },
    }
    require(len(canonical(body)) <= 2**20, "CompiledPlanTooLarge")
    body["metadata"]["annotations"][DIGEST] = hashlib.sha256(canonical(body)).hexdigest()
    return body
