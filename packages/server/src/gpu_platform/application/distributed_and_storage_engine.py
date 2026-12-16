"""v4.36.0 Track B & C: Multi-Node Distributed Training, DCGM XID Hardware Self-Healing,
Resumable Chunked & S3 Presigned Volume Transfers, and Hard Multi-Tenancy K8s Isolation.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import threading
import urllib.parse
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_DIST_JOBS = "v4_36_distributed_jobs"
_NS_XID_EVENTS = "v4_36_dcgm_xid_events"
_NS_CHUNK_UPLOADS = "v4_36_chunked_uploads"
_NS_TEAM_ISOLATION = "v4_36_team_k8s_isolation"

# NVIDIA DCGM XID Severity Catalog
FATAL_XID_CODES: dict[int, str] = {
    48: "Double-Bit ECC Error (DBE) — uncorrectable GPU memory corruption",
    63: "ECC Page Retirement / Row Remapping recording event",
    64: "ECC Row Remapping Failure — GPU must be drained/replaced",
    74: "NVLink Error — fabric link down or CRC threshold exceeded",
    79: "GPU Has Fallen Off the Bus — PCIe/power hardware failure",
    94: "Contained ECC Error — running CUDA context terminated",
    95: "Uncontained ECC Error — node reboot / GPU reset required",
}

DEGRADED_XID_CODES: dict[int, str] = {
    13: "Graphics Engine Exception (possible user kernel bug or memory fault)",
    31: "GPU Memory Page Fault (MMU fault)",
    43: "GPU Stopped Processing",
    45: "Preemptive Cleanup due to previous errors",
    62: "Internal Microcontroller Halt",
}


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _k8s_slug(raw: str, *, prefix: str = "gp", max_len: int = 48) -> str:
    cleaned = re.sub(r"[^a-z0-9-]+", "-", str(raw or "").lower()).strip("-")
    if not cleaned:
        cleaned = uuid4().hex[:8]
    out = f"{prefix}-{cleaned}" if prefix else cleaned
    return out[:max_len].rstrip("-")


def classify_xid_code(xid_code: int) -> dict[str, Any]:
    if xid_code in FATAL_XID_CODES:
        return {
            "xid_code": xid_code,
            "severity": "fatal",
            "auto_drain_recommended": True,
            "description": FATAL_XID_CODES[xid_code],
        }
    if xid_code in DEGRADED_XID_CODES:
        return {
            "xid_code": xid_code,
            "severity": "degraded",
            "auto_drain_recommended": False,
            "description": DEGRADED_XID_CODES[xid_code],
        }
    return {
        "xid_code": xid_code,
        "severity": "info",
        "auto_drain_recommended": False,
        "description": f"NVIDIA XID {xid_code} event",
    }


def build_distributed_training_manifests(
    *,
    job_id: str,
    name: str,
    namespace: str,
    backend: str,
    framework: str,
    image: str,
    nnodes: int,
    gpus_per_node: int,
    cpus_per_node: int,
    memory_gib: int,
    entrypoint: str,
    interconnect: str = "ethernet",
    checkpoint_pvc: str | None = None,
    max_restarts: int = 3,
    exclude_nodes: list[str] | None = None,
    grant_code: str | None = None,
) -> dict[str, Any]:
    """Generate multi-node PyTorchJob, VolcanoJob, or native K8s IndexedJob + Headless Service."""
    k8s_name = _k8s_slug(name, prefix="dist")
    rdzv_host = f"{k8s_name}-0.{k8s_name}-headless.{namespace}.svc.cluster.local"
    use_ib = interconnect.strip().lower() in {"infiniband", "ib", "roce", "rdma"}

    env_vars: list[dict[str, Any]] = [
        {"name": "NCCL_DEBUG", "value": "INFO"},
        {"name": "NCCL_IB_DISABLE", "value": "0" if use_ib else "1"},
        {"name": "TORCH_NCCL_ASYNC_ERROR_HANDLING", "value": "1"},
        {"name": "TORCH_DISTRIBUTED_DEBUG", "value": "OFF"},
        {"name": "GPU_PLATFORM_DIST_JOB_ID", "value": job_id},
        {"name": "GPU_PLATFORM_FRAMEWORK", "value": framework},
        {"name": "OMP_NUM_THREADS", "value": str(max(1, cpus_per_node // max(1, gpus_per_node)))},
    ]
    if grant_code:
        env_vars.append({"name": "GPU_PLATFORM_GRANT_CODE", "value": grant_code})

    ckpt_flag = " --resume_from_checkpoint=/checkpoints/latest" if checkpoint_pvc else ""
    if framework == "deepspeed_zero3":
        launch_cmd = (
            f"deepspeed --num_nodes={nnodes} --num_gpus={gpus_per_node} "
            f"--master_addr={rdzv_host} --master_port=29500 {entrypoint}{ckpt_flag}"
        )
    else:
        launch_cmd = (
            f"torchrun --nnodes={nnodes} --nproc_per_node={gpus_per_node} "
            f"--rdzv_id={job_id} --rdzv_backend=c10d --rdzv_endpoint={rdzv_host}:29500 "
            f"--max_restarts={max_restarts} {entrypoint}{ckpt_flag}"
        )

    vol_mounts: list[dict[str, Any]] = [{"name": "dshm", "mountPath": "/dev/shm"}]
    volumes: list[dict[str, Any]] = [
        {"name": "dshm", "emptyDir": {"medium": "Memory", "sizeLimit": "16Gi"}}
    ]
    if checkpoint_pvc:
        vol_mounts.append({"name": "checkpoints", "mountPath": "/checkpoints"})
        volumes.append(
            {"name": "checkpoints", "persistentVolumeClaim": {"claimName": checkpoint_pvc}}
        )

    resources: dict[str, Any] = {
        "requests": {"cpu": str(cpus_per_node), "memory": f"{memory_gib}Gi"},
        "limits": {"cpu": str(cpus_per_node), "memory": f"{memory_gib}Gi"},
    }
    if gpus_per_node > 0:
        resources["requests"]["nvidia.com/gpu"] = str(gpus_per_node)
        resources["limits"]["nvidia.com/gpu"] = str(gpus_per_node)

    pod_spec: dict[str, Any] = {
        "restartPolicy": "OnFailure",
        "containers": [
            {
                "name": "pytorch",
                "image": image,
                "command": ["bash", "-lc", launch_cmd],
                "env": env_vars,
                "ports": [{"containerPort": 29500, "name": "rdzv"}],
                "resources": resources,
                "volumeMounts": vol_mounts,
            }
        ],
        "volumes": volumes,
    }
    if exclude_nodes:
        pod_spec["affinity"] = {
            "nodeAffinity": {
                "requiredDuringSchedulingIgnoredDuringExecution": {
                    "nodeSelectorTerms": [
                        {
                            "matchExpressions": [
                                {
                                    "key": "kubernetes.io/hostname",
                                    "operator": "NotIn",
                                    "values": list(exclude_nodes),
                                }
                            ]
                        }
                    ]
                }
            }
        }

    headless_svc = {
        "apiVersion": "v1",
        "kind": "Service",
        "metadata": {"name": f"{k8s_name}-headless", "namespace": namespace},
        "spec": {
            "clusterIP": "None",
            "selector": {"gpu-platform.keti.re.kr/dist-job": job_id},
            "ports": [{"name": "rdzv", "port": 29500, "targetPort": 29500}],
        },
    }

    labels = {
        "app.kubernetes.io/managed-by": "kube-gpu-cloud",
        "gpu-platform.keti.re.kr/dist-job": job_id,
        "gpu-platform.keti.re.kr/framework": framework,
    }

    b = backend.strip().lower()
    if b == "pytorchjob":
        workload: dict[str, Any] = {
            "apiVersion": "kubeflow.org/v1",
            "kind": "PyTorchJob",
            "metadata": {"name": k8s_name, "namespace": namespace, "labels": labels},
            "spec": {
                "elasticPolicy": {
                    "rdzvBackend": "c10d",
                    "minReplicas": max(1, nnodes - 1) if nnodes > 1 else 1,
                    "maxReplicas": nnodes,
                    "maxRestarts": max_restarts,
                },
                "pytorchReplicaSpecs": {
                    "Master": {
                        "replicas": 1,
                        "restartPolicy": "OnFailure",
                        "template": {"metadata": {"labels": labels}, "spec": pod_spec},
                    },
                    **(
                        {
                            "Worker": {
                                "replicas": nnodes - 1,
                                "restartPolicy": "OnFailure",
                                "template": {"metadata": {"labels": labels}, "spec": pod_spec},
                            }
                        }
                        if nnodes > 1
                        else {}
                    ),
                },
            },
        }
    elif b == "volcano":
        workload = {
            "apiVersion": "batch.volcano.sh/v1alpha1",
            "kind": "Job",
            "metadata": {"name": k8s_name, "namespace": namespace, "labels": labels},
            "spec": {
                "minAvailable": nnodes,
                "schedulerName": "volcano",
                "maxRetry": max_restarts,
                "plugins": {"env": [], "svc": []},
                "tasks": [
                    {
                        "replicas": nnodes,
                        "name": "worker",
                        "template": {"metadata": {"labels": labels}, "spec": pod_spec},
                    }
                ],
            },
        }
    else:
        # Native Kubernetes Indexed Job — works on ANY Kubernetes >= 1.24 cluster without CRDs!
        workload = {
            "apiVersion": "batch/v1",
            "kind": "Job",
            "metadata": {"name": k8s_name, "namespace": namespace, "labels": labels},
            "spec": {
                "completionMode": "Indexed",
                "completions": nnodes,
                "parallelism": nnodes,
                "backoffLimit": max_restarts,
                "template": {
                    "metadata": {"labels": labels},
                    "spec": {**pod_spec, "subdomain": f"{k8s_name}-headless"},
                },
            },
        }

    return {
        "k8s_name": k8s_name,
        "backend": b,
        "rdzv_endpoint": f"{rdzv_host}:29500",
        "launch_command": launch_cmd,
        "headless_service": headless_svc,
        "workload": workload,
    }


def generate_sigv4_presigned_url(
    *,
    endpoint: str,
    bucket: str,
    object_key: str,
    method: str = "PUT",
    access_key: str = "AKIA-DEMO",
    secret_key: str = "demo-secret",
    region: str = "us-east-1",
    expires_seconds: int = 3600,
) -> dict[str, Any]:
    """Generate a standards-compliant AWS SigV4 presigned URL (works with AWS S3, MinIO, R2, GCS S3)."""
    m = method.strip().upper()
    if m not in {"GET", "PUT"}:
        raise ValueError("method must be GET or PUT")
    now = datetime.now(UTC)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    ep = endpoint.rstrip("/")
    parsed = urllib.parse.urlparse(ep)
    host = parsed.netloc or "s3.amazonaws.com"
    clean_key = object_key.lstrip("/")
    canonical_uri = (
        f"/{urllib.parse.quote(bucket.strip('/'))}/{urllib.parse.quote(clean_key, safe='/')}"
    )
    scope = f"{date_stamp}/{region}/s3/aws4_request"

    query_params = {
        "X-Amz-Algorithm": "AWS4-HMAC-SHA256",
        "X-Amz-Credential": f"{access_key}/{scope}",
        "X-Amz-Date": amz_date,
        "X-Amz-Expires": str(max(60, min(86400, int(expires_seconds)))),
        "X-Amz-SignedHeaders": "host",
    }
    canonical_qs = "&".join(
        f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(v, safe='')}"
        for k, v in sorted(query_params.items())
    )
    canonical_request = "\n".join(
        [m, canonical_uri, canonical_qs, f"host:{host}\n", "host", "UNSIGNED-PAYLOAD"]
    )
    string_to_sign = "\n".join(
        [
            "AWS4-HMAC-SHA256",
            amz_date,
            scope,
            hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
        ]
    )

    def _hmac(key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

    k_date = _hmac(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _hmac(k_date, region)
    k_service = _hmac(k_region, "s3")
    k_signing = _hmac(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    url = f"{ep}{canonical_uri}?{canonical_qs}&X-Amz-Signature={signature}"
    return {
        "method": m,
        "url": url,
        "expires_seconds": int(query_params["X-Amz-Expires"]),
        "amz_date": amz_date,
        "bucket": bucket,
        "object_key": clean_key,
    }


def build_hard_multi_tenancy_bundle(
    *,
    team_id: str,
    max_gpus: int = 8,
    max_cpu_cores: int = 64,
    max_memory_gib: int = 256,
    max_storage_gib: int = 2000,
    max_pvcs: int = 20,
    pod_security_level: str = "baseline",
    control_plane_namespace: str = "gpu-platform",
) -> dict[str, Any]:
    """Generate a 4-object Hard Multi-Tenancy K8s Bundle: Namespace + NetworkPolicy + ResourceQuota + LimitRange."""
    ns_name = _k8s_slug(team_id, prefix="gp-team", max_len=52)
    pss = (
        pod_security_level
        if pod_security_level in {"restricted", "baseline", "privileged"}
        else "baseline"
    )
    common_labels = {
        "app.kubernetes.io/managed-by": "kube-gpu-cloud",
        "gpu-platform.keti.re.kr/team": _k8s_slug(team_id, prefix="", max_len=48),
        "pod-security.kubernetes.io/enforce": pss,
        "pod-security.kubernetes.io/warn": "restricted",
    }

    namespace_manifest = {
        "apiVersion": "v1",
        "kind": "Namespace",
        "metadata": {"name": ns_name, "labels": common_labels},
    }

    network_policy = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicy",
        "metadata": {
            "name": "deny-cross-tenant-ingress",
            "namespace": ns_name,
            "labels": common_labels,
        },
        "spec": {
            "podSelector": {},
            "policyTypes": ["Ingress", "Egress"],
            "ingress": [
                # Allow intra-team pod communication (required for multi-node NCCL/torchrun!)
                {"from": [{"podSelector": {}}]},
                # Allow Control Plane API / Prometheus scraping
                {
                    "from": [
                        {
                            "namespaceSelector": {
                                "matchLabels": {
                                    "kubernetes.io/metadata.name": control_plane_namespace
                                }
                            }
                        }
                    ]
                },
            ],
            "egress": [
                # Intra-team pods + kube-dns + external HTTPS (Git/HuggingFace/Registry)
                {"to": [{"podSelector": {}}]},
                {"ports": [{"protocol": "UDP", "port": 53}, {"protocol": "TCP", "port": 53}]},
                {"ports": [{"protocol": "TCP", "port": 443}, {"protocol": "TCP", "port": 80}]},
            ],
        },
    }

    resource_quota = {
        "apiVersion": "v1",
        "kind": "ResourceQuota",
        "metadata": {"name": "team-compute-quota", "namespace": ns_name, "labels": common_labels},
        "spec": {
            "hard": {
                "requests.nvidia.com/gpu": str(max(0, int(max_gpus))),
                "limits.nvidia.com/gpu": str(max(0, int(max_gpus))),
                "requests.cpu": str(max(1, int(max_cpu_cores))),
                "requests.memory": f"{max(1, int(max_memory_gib))}Gi",
                "requests.storage": f"{max(1, int(max_storage_gib))}Gi",
                "persistentvolumeclaims": str(max(1, int(max_pvcs))),
            }
        },
    }

    limit_range = {
        "apiVersion": "v1",
        "kind": "LimitRange",
        "metadata": {"name": "team-default-limits", "namespace": ns_name, "labels": common_labels},
        "spec": {
            "limits": [
                {
                    "type": "Container",
                    "default": {"cpu": "4", "memory": "16Gi"},
                    "defaultRequest": {"cpu": "1", "memory": "2Gi"},
                }
            ]
        },
    }

    return {
        "team_id": team_id,
        "namespace": ns_name,
        "pod_security_level": pss,
        "manifests": {
            "namespace": namespace_manifest,
            "network_policy": network_policy,
            "resource_quota": resource_quota,
            "limit_range": limit_range,
        },
    }


class DistributedAndStorageEngine:
    """Manages Multi-Node Distributed Jobs, DCGM XID Self-Healing, Chunked Uploads & Hard Multi-Tenancy."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._store: PlatformStateStore = state_store or MemoryStateStore()
        self._lock = threading.RLock()

    # ── 1) Multi-Node Distributed Training ──────────────────────────────

    def create_distributed_job(
        self,
        *,
        tenant_id: str,
        owner: str,
        name: str,
        cluster_id: str = "in-cluster-local",
        namespace: str = "default",
        backend: str = "pytorchjob",
        framework: str = "torchrun_fsdp",
        image: str = "nvcr.io/nvidia/pytorch:24.10-py3",
        nnodes: int = 2,
        gpus_per_node: int = 4,
        cpus_per_node: int = 16,
        memory_gib: int = 128,
        entrypoint: str = "train.py --epochs 3",
        interconnect: str = "ethernet",
        checkpoint_pvc: str | None = None,
        max_restarts: int = 3,
        grant_code: str | None = None,
        dry_run: bool = True,
        cluster_registry: Any = None,
    ) -> dict[str, Any]:
        if nnodes < 1 or nnodes > 256:
            raise ValueError("nnodes must be between 1 and 256")
        if gpus_per_node < 0 or gpus_per_node > 16:
            raise ValueError("gpus_per_node must be between 0 and 16")
        if backend.strip().lower() not in {"pytorchjob", "volcano", "indexed_job"}:
            raise ValueError("backend must be one of 'pytorchjob', 'volcano', 'indexed_job'")

        job_id = f"djob_{uuid4().hex[:10]}"
        mf = build_distributed_training_manifests(
            job_id=job_id,
            name=name or job_id,
            namespace=namespace,
            backend=backend,
            framework=framework,
            image=image,
            nnodes=nnodes,
            gpus_per_node=gpus_per_node,
            cpus_per_node=cpus_per_node,
            memory_gib=memory_gib,
            entrypoint=entrypoint,
            interconnect=interconnect,
            checkpoint_pvc=checkpoint_pvc,
            max_restarts=max_restarts,
            grant_code=grant_code,
        )

        k8s_apply_status = "dry_run_manifest_ready"
        launched_live = False
        if (
            not dry_run
            and cluster_registry is not None
            and hasattr(cluster_registry, "k8s_request")
        ):
            try:
                sc_svc, _ = cluster_registry.k8s_request(
                    tenant_id,
                    cluster_id,
                    "POST",
                    f"/api/v1/namespaces/{namespace}/services",
                    mf["headless_service"],
                )
                b = backend.strip().lower()
                if b == "pytorchjob":
                    path = f"/apis/kubeflow.org/v1/namespaces/{namespace}/pytorchjobs"
                elif b == "volcano":
                    path = f"/apis/batch.volcano.sh/v1alpha1/namespaces/{namespace}/jobs"
                else:
                    path = f"/apis/batch/v1/namespaces/{namespace}/jobs"
                sc_wl, _ = cluster_registry.k8s_request(
                    tenant_id, cluster_id, "POST", path, mf["workload"]
                )
                if 200 <= sc_wl < 300:
                    launched_live = True
                    k8s_apply_status = f"applied_live_http_{sc_wl}"
                elif b != "indexed_job" and sc_wl == 404:
                    # CRD not installed -> automatic fallback to native K8s Indexed Job!
                    fb_mf = build_distributed_training_manifests(
                        job_id=job_id,
                        name=name or job_id,
                        namespace=namespace,
                        backend="indexed_job",
                        framework=framework,
                        image=image,
                        nnodes=nnodes,
                        gpus_per_node=gpus_per_node,
                        cpus_per_node=cpus_per_node,
                        memory_gib=memory_gib,
                        entrypoint=entrypoint,
                        interconnect=interconnect,
                        checkpoint_pvc=checkpoint_pvc,
                        max_restarts=max_restarts,
                        grant_code=grant_code,
                    )
                    sc_fb, _ = cluster_registry.k8s_request(
                        tenant_id,
                        cluster_id,
                        "POST",
                        f"/apis/batch/v1/namespaces/{namespace}/jobs",
                        fb_mf["workload"],
                    )
                    mf = fb_mf
                    launched_live = 200 <= sc_fb < 300
                    k8s_apply_status = f"crd_absent_fallback_indexed_job_http_{sc_fb}"
                else:
                    k8s_apply_status = f"k8s_svc_{sc_svc}_wl_{sc_wl}"
            except Exception as exc:
                k8s_apply_status = f"k8s_apply_error:{str(exc)[:100]}"

        rec = {
            "id": job_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "name": name or job_id,
            "cluster_id": cluster_id,
            "namespace": namespace,
            "backend": mf["backend"],
            "framework": framework,
            "image": image,
            "nnodes": nnodes,
            "gpus_per_node": gpus_per_node,
            "total_gpus": nnodes * gpus_per_node,
            "cpus_per_node": cpus_per_node,
            "memory_gib": memory_gib,
            "entrypoint": entrypoint,
            "interconnect": interconnect,
            "checkpoint_pvc": checkpoint_pvc,
            "max_restarts": max_restarts,
            "restart_generation": 0,
            "exclude_nodes": [],
            "grant_code": grant_code,
            "status": "Running" if launched_live else "ManifestReady",
            "launched_live": launched_live,
            "k8s_apply_status": k8s_apply_status,
            "rdzv_endpoint": mf["rdzv_endpoint"],
            "launch_command": mf["launch_command"],
            "manifests": mf,
            "created_at": _now_iso(),
            "updated_at": _now_iso(),
        }
        with self._lock:
            self._store.put(_NS_DIST_JOBS, job_id, rec, tenant_id=tenant_id)
        return rec

    def list_distributed_jobs(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_DIST_JOBS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def failover_distributed_job(
        self,
        *,
        tenant_id: str,
        job_id: str,
        failed_node: str,
        reason: str = "Node fault detected",
    ) -> dict[str, Any]:
        with self._lock:
            rec = self._store.get(_NS_DIST_JOBS, job_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Distributed job '{job_id}' not found")
            gen = int(rec.get("restart_generation") or 0) + 1
            if gen > int(rec.get("max_restarts") or 3):
                rec["status"] = "FailedMaxRestarts"
                rec["updated_at"] = _now_iso()
                self._store.put(_NS_DIST_JOBS, job_id, rec, tenant_id=tenant_id)
                return rec
            excl = sorted(set(list(rec.get("exclude_nodes") or []) + [failed_node]))
            rec["restart_generation"] = gen
            rec["exclude_nodes"] = excl
            rec["status"] = "ElasticResuming"
            rec["last_failover_reason"] = reason
            rec["manifests"] = build_distributed_training_manifests(
                job_id=job_id,
                name=str(rec["name"]),
                namespace=str(rec["namespace"]),
                backend=str(rec["backend"]),
                framework=str(rec["framework"]),
                image=str(rec["image"]),
                nnodes=int(rec["nnodes"]),
                gpus_per_node=int(rec["gpus_per_node"]),
                cpus_per_node=int(rec["cpus_per_node"]),
                memory_gib=int(rec["memory_gib"]),
                entrypoint=str(rec["entrypoint"]),
                interconnect=str(rec["interconnect"]),
                checkpoint_pvc=rec.get("checkpoint_pvc"),
                max_restarts=int(rec["max_restarts"]),
                exclude_nodes=excl,
                grant_code=rec.get("grant_code"),
            )
            rec["updated_at"] = _now_iso()
            self._store.put(_NS_DIST_JOBS, job_id, rec, tenant_id=tenant_id)
            return dict(rec)

    # ── 2) DCGM XID Hardware Self-Healing ───────────────────────────────

    def record_and_heal_xid_event(
        self,
        *,
        tenant_id: str,
        cluster_id: str,
        node_name: str,
        gpu_index: int,
        xid_code: int,
        auto_heal: bool = True,
        actor: str = "dcgm-monitor",
        admin_ops_manager: Any = None,
        cluster_registry: Any = None,
        scheduler_engine: Any = None,
        node_governance_manager: Any = None,
        alert_dispatcher: Any = None,
    ) -> dict[str, Any]:
        cls_info = classify_xid_code(int(xid_code))
        event_id = f"xid_{uuid4().hex[:10]}"
        heal_receipt: dict[str, Any] | None = None
        requeued_jobs: list[str] = []
        alerts_sent = 0

        if auto_heal and cls_info["severity"] == "fatal" and admin_ops_manager is not None:
            heal_receipt = admin_ops_manager.set_node_maintenance(
                tenant_id=tenant_id,
                cluster_id=cluster_id,
                node_name=node_name,
                action="safe_drain",
                reason=f"DCGM XID {xid_code} ({cls_info['description']})",
                actor=actor,
                cluster_registry=cluster_registry,
                scheduler_engine=scheduler_engine,
                node_governance_manager=node_governance_manager,
            )
            # Automatically re-queue checkpoint-evacuated jobs excluding the faulty node!
            if scheduler_engine is not None and heal_receipt:
                for jid in list(heal_receipt.get("evacuated_job_ids") or []):
                    with scheduler_engine._lock:
                        doc = scheduler_engine._store.get("v2_3_priority_queue", jid)
                        if doc is not None and doc.get("tenant_id") == tenant_id:
                            doc["state"] = "Queued"
                            excl = list(doc.get("exclude_nodes") or [])
                            if node_name not in excl:
                                excl.append(node_name)
                            doc["exclude_nodes"] = excl
                            doc["xid_auto_requeued_from"] = node_name
                            scheduler_engine._store.put(
                                "v2_3_priority_queue", jid, doc, tenant_id=tenant_id
                            )
                            requeued_jobs.append(jid)

            if alert_dispatcher is not None:
                dlvs = alert_dispatcher.dispatch(
                    tenant_id=tenant_id,
                    event_type="dcgm_xid_self_heal",
                    severity="critical",
                    title=f"DCGM XID {xid_code} Self-Heal on {node_name} (GPU {gpu_index})",
                    message=f"{cls_info['description']} — Node cordoned & drained; {len(requeued_jobs)} job(s) re-queued.",
                    metadata={
                        "cluster_id": cluster_id,
                        "node": node_name,
                        "gpu_index": gpu_index,
                        "xid": xid_code,
                    },
                    dry_run=False,
                )
                alerts_sent = len(dlvs)

        rec = {
            "id": event_id,
            "tenant_id": tenant_id,
            "cluster_id": cluster_id,
            "node_name": node_name,
            "gpu_index": int(gpu_index),
            "xid_code": int(xid_code),
            "severity": cls_info["severity"],
            "description": cls_info["description"],
            "auto_healed": bool(heal_receipt is not None),
            "maintenance_receipt": heal_receipt,
            "requeued_job_ids": requeued_jobs,
            "alerts_sent": alerts_sent,
            "reported_by": actor,
            "created_at": _now_iso(),
        }
        with self._lock:
            self._store.put(_NS_XID_EVENTS, event_id, rec, tenant_id=tenant_id)
        return rec

    def list_xid_events(self, tenant_id: str, *, limit: int = 30) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_XID_EVENTS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows[: max(1, min(100, int(limit)))]

    # ── 3) Resumable Chunked Large Volume Upload ────────────────────────

    def init_chunked_upload(
        self,
        *,
        tenant_id: str,
        volume_id: str,
        rel_path: str,
        total_size_bytes: int,
        chunk_size_bytes: int = 65536,
        actor: str = "system",
    ) -> dict[str, Any]:
        if total_size_bytes <= 0:
            raise ValueError("total_size_bytes must be > 0")
        csize = max(1024, min(16 * 1024 * 1024, int(chunk_size_bytes)))
        total_chunks = max(1, (total_size_bytes + csize - 1) // csize)
        uid = f"upl_{uuid4().hex[:12]}"
        rec = {
            "upload_id": uid,
            "tenant_id": tenant_id,
            "volume_id": volume_id,
            "path": rel_path.strip("/"),
            "total_size_bytes": int(total_size_bytes),
            "chunk_size_bytes": csize,
            "total_chunks": total_chunks,
            "received_chunks": {},
            "status": "InProgress",
            "created_by": actor,
            "created_at": _now_iso(),
        }
        with self._lock:
            self._store.put(_NS_CHUNK_UPLOADS, uid, rec, tenant_id=tenant_id)
        return rec

    def put_chunk(
        self,
        *,
        tenant_id: str,
        volume_id: str,
        upload_id: str,
        index: int,
        chunk_bytes: bytes,
        expected_sha256: str | None = None,
    ) -> dict[str, Any]:
        actual_sha = hashlib.sha256(chunk_bytes).hexdigest()
        if expected_sha256 and expected_sha256.strip().lower() != actual_sha:
            raise ValueError("Chunk SHA-256 checksum mismatch")
        with self._lock:
            rec = self._store.get(_NS_CHUNK_UPLOADS, upload_id)
            if (
                rec is None
                or rec.get("tenant_id") != tenant_id
                or rec.get("volume_id") != volume_id
            ):
                raise KeyError(f"Upload session '{upload_id}' not found")
            if index < 0 or index >= int(rec["total_chunks"]):
                raise ValueError(
                    f"Chunk index {index} out of range (0..{int(rec['total_chunks']) - 1})"
                )
            chunks = dict(rec.get("received_chunks") or {})
            chunks[str(index)] = {
                "size_bytes": len(chunk_bytes),
                "sha256": actual_sha,
                "data_b64": base64.b64encode(chunk_bytes).decode("ascii"),
            }
            rec["received_chunks"] = chunks
            self._store.put(_NS_CHUNK_UPLOADS, upload_id, rec, tenant_id=tenant_id)
            return {
                "upload_id": upload_id,
                "index": index,
                "size_bytes": len(chunk_bytes),
                "sha256": actual_sha,
                "received_count": len(chunks),
                "total_chunks": int(rec["total_chunks"]),
            }

    def complete_chunked_upload(
        self,
        *,
        tenant_id: str,
        volume_id: str,
        upload_id: str,
        actor: str = "system",
        vol_files_mgr: Any = None,
    ) -> dict[str, Any]:
        with self._lock:
            rec = self._store.get(_NS_CHUNK_UPLOADS, upload_id)
            if (
                rec is None
                or rec.get("tenant_id") != tenant_id
                or rec.get("volume_id") != volume_id
            ):
                raise KeyError(f"Upload session '{upload_id}' not found")
            total = int(rec["total_chunks"])
            chunks = dict(rec.get("received_chunks") or {})
            missing = [i for i in range(total) if str(i) not in chunks]
            if missing:
                raise ValueError(f"Missing chunk(s): {missing[:10]}")
            assembled = bytearray()
            for i in range(total):
                assembled.extend(base64.b64decode(chunks[str(i)]["data_b64"]))
            final_bytes = bytes(assembled)
            final_sha = hashlib.sha256(final_bytes).hexdigest()
            rec["status"] = "Completed"
            rec["final_size_bytes"] = len(final_bytes)
            rec["final_sha256"] = final_sha
            rec["completed_at"] = _now_iso()
            rec["received_chunks"] = {}  # Free chunk staging buffer
            self._store.put(_NS_CHUNK_UPLOADS, upload_id, rec, tenant_id=tenant_id)

        if vol_files_mgr is not None and len(final_bytes) <= 512 * 1024:
            vol_files_mgr.put_file(
                tenant_id=tenant_id,
                volume_id=volume_id,
                rel_path=str(rec["path"]),
                content_bytes=final_bytes,
                content_type="application/octet-stream",
                actor=actor,
            )

        return {
            "upload_id": upload_id,
            "volume_id": volume_id,
            "path": rec["path"],
            "status": "Completed",
            "size_bytes": len(final_bytes),
            "sha256": final_sha,
        }

    # ── 4) Hard Multi-Tenancy K8s Isolation ─────────────────────────────

    def provision_team_isolation(
        self,
        *,
        tenant_id: str,
        team_id: str,
        cluster_id: str = "in-cluster-local",
        max_gpus: int = 8,
        max_cpu_cores: int = 64,
        max_memory_gib: int = 256,
        max_storage_gib: int = 2000,
        max_pvcs: int = 20,
        pod_security_level: str = "baseline",
        apply_live: bool = False,
        actor: str = "admin",
        cluster_registry: Any = None,
    ) -> dict[str, Any]:
        bundle = build_hard_multi_tenancy_bundle(
            team_id=team_id,
            max_gpus=max_gpus,
            max_cpu_cores=max_cpu_cores,
            max_memory_gib=max_memory_gib,
            max_storage_gib=max_storage_gib,
            max_pvcs=max_pvcs,
            pod_security_level=pod_security_level,
        )
        ns = bundle["namespace"]
        applied: dict[str, str] = {}
        if apply_live and cluster_registry is not None and hasattr(cluster_registry, "k8s_request"):
            steps = [
                ("namespace", "/api/v1/namespaces", bundle["manifests"]["namespace"]),
                (
                    "network_policy",
                    f"/apis/networking.k8s.io/v1/namespaces/{ns}/networkpolicies",
                    bundle["manifests"]["network_policy"],
                ),
                (
                    "resource_quota",
                    f"/api/v1/namespaces/{ns}/resourcequotas",
                    bundle["manifests"]["resource_quota"],
                ),
                (
                    "limit_range",
                    f"/api/v1/namespaces/{ns}/limitranges",
                    bundle["manifests"]["limit_range"],
                ),
            ]
            for label, path, obj in steps:
                try:
                    sc, _ = cluster_registry.k8s_request(tenant_id, cluster_id, "POST", path, obj)
                    applied[label] = f"http_{sc}"
                except Exception as exc:
                    applied[label] = f"error:{str(exc)[:80]}"
        else:
            applied = {
                k: "manifest_ready"
                for k in ("namespace", "network_policy", "resource_quota", "limit_range")
            }

        rec = {
            "tenant_id": tenant_id,
            "team_id": team_id,
            "cluster_id": cluster_id,
            "namespace": ns,
            "pod_security_level": bundle["pod_security_level"],
            "quotas": {
                "max_gpus": max_gpus,
                "max_cpu_cores": max_cpu_cores,
                "max_memory_gib": max_memory_gib,
                "max_storage_gib": max_storage_gib,
                "max_pvcs": max_pvcs,
            },
            "applied_status": applied,
            "manifests": bundle["manifests"],
            "updated_by": actor,
            "updated_at": _now_iso(),
        }
        with self._lock:
            self._store.put(_NS_TEAM_ISOLATION, f"{tenant_id}::{team_id}", rec, tenant_id=tenant_id)
        return rec

    def get_team_isolation(self, tenant_id: str, team_id: str) -> dict[str, Any] | None:
        rec = self._store.get(_NS_TEAM_ISOLATION, f"{tenant_id}::{team_id}")
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        return dict(rec)


def register_distributed_and_storage_routes(
    app,
    uow,
    run,
    token,
    *,
    state_store: PlatformStateStore | None = None,
):
    eng = DistributedAndStorageEngine(state_store=state_store)
    app.state.distributed_storage_engine = eng

    def _auth(authorization: str | None, *, scope: str = "monitoring:read") -> tuple[str, str]:
        return authenticate_actor_or_api_key(
            uow,
            run,
            token,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope=scope,
        )

    def _check_vol(
        tid: str, vol_id: str, actor: str
    ) -> tuple[dict[str, Any] | None, JSONResponse | None]:
        vmgr = getattr(app.state, "volume_manager", None)
        if vmgr is None:
            return None, JSONResponse(
                status_code=503, content={"error": "VolumeManagerUnavailable"}
            )
        vol = vmgr.get_volume(tid, vol_id)
        if vol is None:
            return None, JSONResponse(
                status_code=404, content={"error": f"Volume '{vol_id}' not found"}
            )
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=actor,
                user_account_manager=getattr(app.state, "user_account_manager", None),
            )
            if gr_mgr
            else {"is_admin": True}
        )
        owner = str(vol.get("owner") or vol.get("created_by") or "")
        if not eff.get("is_admin") and owner and owner != actor:
            return None, JSONResponse(status_code=403, content={"error": "VolumeAccessDenied"})
        return vol, None

    # ── 1) Multi-Node Distributed Training Routes ───────────────────────

    @app.get("/api/v1/distributed/jobs", include_in_schema=False)
    def list_distributed_jobs_route(authorization: str | None = Header(default=None)):
        tid, _actor = _auth(authorization, scope="monitoring:read")
        items = eng.list_distributed_jobs(tid)
        return {"count": len(items), "jobs": items}

    @app.post("/api/v1/distributed/jobs", include_in_schema=False)
    async def create_distributed_job_route(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="workloads:submit")
        body = await request.json()
        try:
            rec = eng.create_distributed_job(
                tenant_id=tid,
                owner=actor,
                name=str(body.get("name") or "distributed-train"),
                cluster_id=str(body.get("cluster_id") or "in-cluster-local"),
                namespace=str(body.get("namespace") or "default"),
                backend=str(body.get("backend") or "pytorchjob"),
                framework=str(body.get("framework") or "torchrun_fsdp"),
                image=str(body.get("image") or "nvcr.io/nvidia/pytorch:24.10-py3"),
                nnodes=int(body.get("nnodes") or 2),
                gpus_per_node=int(
                    body.get("gpus_per_node") if body.get("gpus_per_node") is not None else 4
                ),
                cpus_per_node=int(body.get("cpus_per_node") or 16),
                memory_gib=int(body.get("memory_gib") or 128),
                entrypoint=str(body.get("entrypoint") or "train.py"),
                interconnect=str(body.get("interconnect") or "ethernet"),
                checkpoint_pvc=body.get("checkpoint_pvc"),
                max_restarts=int(body.get("max_restarts") or 3),
                grant_code=body.get("grant_code"),
                dry_run=bool(body.get("dry_run", True)),
                cluster_registry=getattr(app.state, "cluster_registry", None),
            )
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        return JSONResponse(status_code=201, content=rec)

    @app.post("/api/v1/distributed/jobs/{job_id}/failover", include_in_schema=False)
    async def failover_distributed_job_route(
        job_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, _actor = _auth(authorization, scope="workloads:submit")
        body = await request.json()
        try:
            return eng.failover_distributed_job(
                tenant_id=tid,
                job_id=job_id,
                failed_node=str(body.get("failed_node") or "unknown-node"),
                reason=str(body.get("reason") or "Node fault failover"),
            )
        except KeyError as exc:
            return JSONResponse(status_code=404, content={"error": str(exc)})

    # ── 2) DCGM XID Hardware Self-Healing Routes ────────────────────────

    @app.get("/api/v1/ops/xid-events", include_in_schema=False)
    def list_xid_events_route(
        limit: int = Query(default=30),
        authorization: str | None = Header(default=None),
    ):
        tid, _actor = _auth(authorization, scope="monitoring:read")
        items = eng.list_xid_events(tid, limit=limit)
        return {"count": len(items), "events": items}

    @app.post("/api/v1/ops/xid-events", include_in_schema=False)
    async def report_xid_event_route(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="ops:admin")
        body = await request.json()
        rec = eng.record_and_heal_xid_event(
            tenant_id=tid,
            cluster_id=str(body.get("cluster_id") or "in-cluster-local"),
            node_name=str(body.get("node_name") or ""),
            gpu_index=int(body.get("gpu_index") or 0),
            xid_code=int(body.get("xid_code") or 0),
            auto_heal=bool(body.get("auto_heal", True)),
            actor=actor,
            admin_ops_manager=getattr(app.state, "admin_ops_stability_manager", None),
            cluster_registry=getattr(app.state, "cluster_registry", None),
            scheduler_engine=getattr(app.state, "scheduler_engine", None),
            node_governance_manager=getattr(app.state, "node_governance_manager", None),
            alert_dispatcher=getattr(app.state, "outbound_alert_dispatcher", None),
        )
        return JSONResponse(status_code=201, content=rec)

    # ── 3) Resumable Chunked Upload & S3 Presigned Transfer Routes ──────

    @app.post("/api/v1/volumes/{vol_id}/uploads/init", include_in_schema=False)
    async def init_chunked_upload_route(
        vol_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="workloads:submit")
        vol, err = _check_vol(tid, vol_id, actor)
        if err is not None:
            return err
        assert vol is not None
        body = await request.json()
        try:
            rec = eng.init_chunked_upload(
                tenant_id=tid,
                volume_id=str(vol.get("id") or vol_id),
                rel_path=str(body.get("path") or ""),
                total_size_bytes=int(body.get("total_size_bytes") or 0),
                chunk_size_bytes=int(body.get("chunk_size_bytes") or 65536),
                actor=actor,
            )
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        return JSONResponse(status_code=201, content=rec)

    @app.put("/api/v1/volumes/{vol_id}/uploads/{upload_id}/chunk", include_in_schema=False)
    async def put_upload_chunk_route(
        vol_id: str,
        upload_id: str,
        request: Request,
        index: int = Query(...),
        sha256: str | None = Query(default=None),
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="workloads:submit")
        vol, err = _check_vol(tid, vol_id, actor)
        if err is not None:
            return err
        assert vol is not None
        raw = await request.body()
        try:
            return eng.put_chunk(
                tenant_id=tid,
                volume_id=str(vol.get("id") or vol_id),
                upload_id=upload_id,
                index=index,
                chunk_bytes=raw,
                expected_sha256=sha256,
            )
        except KeyError as exc:
            return JSONResponse(status_code=404, content={"error": str(exc)})
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})

    @app.post("/api/v1/volumes/{vol_id}/uploads/{upload_id}/complete", include_in_schema=False)
    def complete_upload_route(
        vol_id: str,
        upload_id: str,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="workloads:submit")
        vol, err = _check_vol(tid, vol_id, actor)
        if err is not None:
            return err
        assert vol is not None
        try:
            return eng.complete_chunked_upload(
                tenant_id=tid,
                volume_id=str(vol.get("id") or vol_id),
                upload_id=upload_id,
                actor=actor,
                vol_files_mgr=getattr(app.state, "volume_file_browser_manager", None),
            )
        except KeyError as exc:
            return JSONResponse(status_code=404, content={"error": str(exc)})
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})

    @app.post("/api/v1/volumes/{vol_id}/presigned-url", include_in_schema=False)
    async def volume_presigned_url_route(
        vol_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="workloads:submit")
        vol, err = _check_vol(tid, vol_id, actor)
        if err is not None:
            return err
        assert vol is not None
        body = await request.json()
        obj_key = str(body.get("path") or body.get("object_key") or "").strip().lstrip("/")
        if not obj_key:
            return JSONResponse(status_code=400, content={"error": "path / object_key is required"})
        method = str(body.get("method") or "PUT").upper()
        expires = int(body.get("expires_seconds") or 3600)

        endpoint = str(vol.get("endpoint_url") or "https://s3.amazonaws.com")
        bucket_uri = str(vol.get("bucket_uri") or f"s3://{vol.get('name', 'gpu-datasets')}")
        bucket = bucket_uri.replace("s3://", "").split("/", 1)[0] or "gpu-datasets"

        try:
            presigned = generate_sigv4_presigned_url(
                endpoint=endpoint,
                bucket=bucket,
                object_key=obj_key,
                method=method,
                expires_seconds=expires,
            )
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})

        pvc_gateway_pod = {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {
                "name": _k8s_slug(f"vol-gw-{vol.get('name', vol_id)}", prefix="gp"),
                "namespace": str(vol.get("namespace") or "default"),
            },
            "spec": {
                "restartPolicy": "Never",
                "containers": [
                    {
                        "name": "transfer-gateway",
                        "image": "alpine/curl:8.11.1",
                        "command": ["sh", "-lc", "sleep 3600"],
                        "volumeMounts": [{"name": "target-pvc", "mountPath": "/data"}],
                    }
                ],
                "volumes": [
                    {
                        "name": "target-pvc",
                        "persistentVolumeClaim": {
                            "claimName": str(vol.get("k8s_pvc_name") or vol.get("name") or vol_id)
                        },
                    }
                ],
            },
        }
        return {
            "volume_id": str(vol.get("id") or vol_id),
            "tier": vol.get("tier", "pvc_managed"),
            "presigned": presigned,
            "pvc_gateway_pod_manifest": pvc_gateway_pod,
        }

    # ── 4) Hard Multi-Tenancy K8s Isolation Routes ──────────────────────

    @app.get("/api/v1/teams/{team_id}/k8s-isolation", include_in_schema=False)
    def get_team_isolation_route(
        team_id: str,
        authorization: str | None = Header(default=None),
    ):
        tid, _actor = _auth(authorization, scope="monitoring:read")
        rec = eng.get_team_isolation(tid, team_id)
        if rec is None:
            return JSONResponse(
                status_code=404,
                content={"error": f"No K8s isolation policy found for team '{team_id}'"},
            )
        return rec

    @app.post("/api/v1/teams/{team_id}/k8s-isolation", include_in_schema=False)
    async def provision_team_isolation_route(
        team_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="ops:admin")
        try:
            body = await request.json()
        except Exception:
            body = {}
        rec = eng.provision_team_isolation(
            tenant_id=tid,
            team_id=team_id,
            cluster_id=str(body.get("cluster_id") or "in-cluster-local"),
            max_gpus=int(body.get("max_gpus") if body.get("max_gpus") is not None else 8),
            max_cpu_cores=int(body.get("max_cpu_cores") or 64),
            max_memory_gib=int(body.get("max_memory_gib") or 256),
            max_storage_gib=int(body.get("max_storage_gib") or 2000),
            max_pvcs=int(body.get("max_pvcs") or 20),
            pod_security_level=str(body.get("pod_security_level") or "baseline"),
            apply_live=bool(body.get("apply_live", False)),
            actor=actor,
            cluster_registry=getattr(app.state, "cluster_registry", None),
        )
        return JSONResponse(status_code=201, content=rec)

    return eng
