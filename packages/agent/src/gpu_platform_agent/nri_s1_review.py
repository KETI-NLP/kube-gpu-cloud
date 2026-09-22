"""Offline critical-surface review of an S1 candidate, never an apply decision."""

import re

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import check, registration

SYSTEM = "gpu-platform-source-system1"
TRIAL = "gpu-platform-source-trial1"
KINDS = {
    "Namespace": 2,
    "ServiceAccount": 1,
    "ConfigMap": 1,
    "DaemonSet": 1,
    "Role": 1,
    "RoleBinding": 1,
    "ClusterRole": 1,
    "ClusterRoleBinding": 1,
    "Job": 1,
}
VERSIONS = {
    "Namespace": "v1",
    "ServiceAccount": "v1",
    "ConfigMap": "v1",
    "DaemonSet": "apps/v1",
    "Role": "rbac.authorization.k8s.io/v1",
    "RoleBinding": "rbac.authorization.k8s.io/v1",
    "ClusterRole": "rbac.authorization.k8s.io/v1",
    "ClusterRoleBinding": "rbac.authorization.k8s.io/v1",
    "Job": "batch/v1",
}
IMAGE = r"[a-zA-Z0-9./:_-]+@sha256:[a-f0-9]{64}"


def _one(rows, kind):
    found = [row for row in rows if row["kind"] == kind]
    check(len(found) == 1, "S1ObjectCount")
    return found[0]


def _metadata(row, namespace):
    metadata = row["metadata"]
    check(
        metadata.get("namespace") == namespace
        and isinstance(metadata.get("name"), str)
        and re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,251}", metadata["name"]) is not None,
        "S1ObjectScope",
    )
    return metadata["name"]


def _pod(spec, service_account):
    check(
        spec.get("serviceAccountName") == service_account
        and spec.get("securityContext") == {"runAsUser": 10001, "runAsNonRoot": True}
        and spec.get("hostNetwork", False) is False
        and spec.get("hostPID", False) is False
        and spec.get("hostIPC", False) is False
        and not spec.get("initContainers")
        and not spec.get("ephemeralContainers")
        and len(spec["containers"]) == 1,
        "S1PodBoundary",
    )
    container = spec["containers"][0]
    check(
        re.fullmatch(IMAGE, container["image"]) is not None
        and container.get("imagePullPolicy") == "IfNotPresent"
        and container["securityContext"].get("privileged") is False
        and container["securityContext"].get("allowPrivilegeEscalation") is False
        and container["securityContext"].get("readOnlyRootFilesystem") is True
        and container["securityContext"].get("capabilities", {}).get("drop") == ["ALL"]
        and container["securityContext"].get("runAsUser") == 10001
        and container["securityContext"].get("runAsNonRoot") is True,
        "S1ContainerBoundary",
    )
    resources = container["resources"]
    check(
        resources
        == {
            "requests": {"cpu": "100m", "memory": "128Mi"},
            "limits": {"cpu": "500m", "memory": "256Mi"},
        },
        "S1ResourceBoundary",
    )
    return container


def review_candidate(items, registered, *, node_name):
    """Reject obvious privilege/scope expansion; always return an unapproved review."""
    registration(registered)
    check(
        type(items) is list and len(items) == 10 and node_name == "workstation1",
        "S1ObjectCount",
    )
    check(
        {kind: sum(row["kind"] == kind for row in items) for kind in KINDS} == KINDS
        and all(
            row["kind"] in KINDS and row["apiVersion"] == VERSIONS[row["kind"]] for row in items
        ),
        "S1ObjectCount",
    )
    namespaces = [row["metadata"]["name"] for row in items if row["kind"] == "Namespace"]
    check(set(namespaces) == {SYSTEM, TRIAL}, "S1ObjectScope")
    check(
        all(
            row
            == {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {"name": row["metadata"]["name"]},
            }
            for row in items
            if row["kind"] == "Namespace"
        ),
        "S1NamespacePolicyUndeclared",
    )
    account = _one(items, "ServiceAccount")
    sa_name = _metadata(account, SYSTEM)
    check(sa_name == "boundary-observer1", "S1ObjectScope")
    cm = _one(items, "ConfigMap")
    check(_metadata(cm, SYSTEM) == "boundary-observer-config1", "S1ObjectScope")
    check(
        cm.get("immutable") is True
        and cm.get("data") == {"registration.json": canonical(registered).decode()},
        "S1RegistrationConfig",
    )
    ds = _one(items, "DaemonSet")
    check(_metadata(ds, SYSTEM) == "boundary-observer1", "S1ObjectScope")
    check(
        ds["spec"].get("selector") == {"matchLabels": {"app": "boundary-observer1"}}
        and ds["spec"]["template"].get("metadata") == {"labels": {"app": "boundary-observer1"}},
        "S1SelectorBoundary",
    )
    pod = ds["spec"]["template"]["spec"]
    observer = _pod(pod, sa_name)
    check(pod.get("automountServiceAccountToken") is True, "S1IdentityTokenRequired")
    terms = pod["affinity"]["nodeAffinity"]["requiredDuringSchedulingIgnoredDuringExecution"][
        "nodeSelectorTerms"
    ]
    check(
        terms
        == [{"matchFields": [{"key": "metadata.name", "operator": "In", "values": [node_name]}]}],
        "S1NodeAffinity",
    )
    journal = "/var/lib/gpu-platform/boundary-observer/" + registered["registration"]["source_id"]
    paths = {
        volume["name"]: volume["hostPath"] for volume in pod["volumes"] if "hostPath" in volume
    }
    check(
        len(pod["volumes"]) == len(paths) == 2
        and {tuple(value[k] for k in ("path", "type")) for value in paths.values()}
        == {("/run/nri/nri.sock", "Socket"), (journal, "Directory")},
        "S1HostPathBoundary",
    )
    mounts = {mount["name"]: mount for mount in observer["volumeMounts"]}
    check(
        len(observer["volumeMounts"]) == len(mounts) == 2
        and all(
            mounts[name].get("mountPath") == value["path"]
            and mounts[name].get("readOnly") is (value["type"] == "Socket")
            for name, value in paths.items()
        ),
        "S1MountBoundary",
    )
    args = observer.get("args")
    check(
        observer.get("command") == ["/usr/local/bin/gpu-platform-nri-canary"]
        and type(args) is list
        and len(args) == 16
        and args[:12]
        == [
            "--registration-file",
            journal + "/registration.json",
            "--key-file",
            journal + "/private.key",
            "--outbox-directory",
            journal + "/outbox",
            "--api-server",
            "https://kubernetes.default.svc",
            "--ca-file",
            "/var/run/secrets/kubernetes.io/serviceaccount/ca.crt",
            "--ca-sha256",
            args[11],
        ]
        and re.fullmatch(r"[a-f0-9]{64}", args[11]) is not None
        and args[12:]
        == [
            "--token-file",
            "/var/run/secrets/kubernetes.io/serviceaccount/token",
            "--duration-seconds",
            "300",
        ]
        and not any(observer.get(field) for field in ("env", "envFrom", "lifecycle", "ports")),
        "S1ExecutionBoundary",
    )
    role = _one(items, "Role")
    role_name = _metadata(role, TRIAL)
    check(
        role_name == "trial-pods1"
        and role["rules"]
        == [{"apiGroups": [""], "resources": ["pods"], "verbs": ["get", "list", "watch"]}],
        "S1RBACBoundary",
    )
    cr = _one(items, "ClusterRole")
    cr_name = _metadata(cr, None)
    check(
        cr_name == "boundary-observer-scope1"
        and cr["rules"]
        == [
            {
                "apiGroups": [""],
                "resources": ["nodes"],
                "resourceNames": [node_name],
                "verbs": ["get"],
            },
            {
                "apiGroups": [""],
                "resources": ["namespaces"],
                "resourceNames": ["kube-system"],
                "verbs": ["get"],
            },
            {
                "apiGroups": ["authentication.k8s.io"],
                "resources": ["selfsubjectreviews"],
                "verbs": ["create"],
            },
        ],
        "S1RBACBoundary",
    )
    subject = [{"kind": "ServiceAccount", "name": sa_name, "namespace": SYSTEM}]
    for kind, namespace, target in (
        ("RoleBinding", TRIAL, role_name),
        ("ClusterRoleBinding", None, cr_name),
    ):
        binding = _one(items, kind)
        check(_metadata(binding, namespace) == target, "S1ObjectScope")
        check(
            binding["subjects"] == subject
            and binding["roleRef"]
            == {
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "Role" if kind == "RoleBinding" else "ClusterRole",
                "name": target,
            },
            "S1RBACBoundary",
        )
    job = _one(items, "Job")
    check(_metadata(job, TRIAL) == "cpu-canary1", "S1ObjectScope")
    job_spec = job["spec"]
    job_pod = job_spec["template"]["spec"]
    check(
        type(job_spec.get("activeDeadlineSeconds")) is int
        and 0 < job_spec["activeDeadlineSeconds"] <= 300
        and job_pod.get("restartPolicy") == "Never"
        and job_pod.get("affinity") == pod.get("affinity")
        and job_pod.get("schedulingGates") == [{"name": "gpu-platform.dev/source-ready"}]
        and job_pod.get("serviceAccountName", "default") == "default"
        and job_pod.get("automountServiceAccountToken") is False
        and not job_pod.get("volumes"),
        "S1JobBoundary",
    )
    _pod(job_pod, job_pod.get("serviceAccountName"))
    return {
        "manifest_digest": digest(items),
        "top_level_objects": 10,
        "host_paths": ["/run/nri/nri.sock", journal],
        "required_identity_calls": [
            "selfsubjectreviews:create",
            "namespaces/kube-system:get",
            f"nodes/{node_name}:get",
        ],
        "rollback_candidates_without_uids": [
            {
                "kind": row["kind"],
                "namespace": row["metadata"].get("namespace"),
                "name": row["metadata"]["name"],
            }
            for row in items
        ],
        "apply_authorized": False,
        "uid_guarded_rollback_ready": False,
        "host_journal_precreate_required": True,
        "pod_security_admission_review_required": True,
        "namespace_psa_policy_undeclared": True,
        "hostpath_incompatible_with_baseline_and_restricted": True,
        "image_artifact_verified": False,
        "socket_permissions_verified": False,
        "projected_token_readability_verified": False,
    }
