"""Offline S1 candidate surface rejects privilege, socket and accounting expansion."""

import copy

import pytest
from gpu_platform_agent.nri_s1_review import SYSTEM, TRIAL, review_candidate
from gpu_platform_evidence import canonical
from test_observation_ingest import registration

IMAGE = "registry.example/observer@sha256:" + "a" * 64
CPU_IMAGE = "registry.example/cpu-probe@sha256:" + "b" * 64


def object_(kind, name, namespace=None, **rest):
    group = (
        "rbac.authorization.k8s.io/v1"
        if "Role" in kind
        else "apps/v1"
        if kind == "DaemonSet"
        else "batch/v1"
        if kind == "Job"
        else "v1"
    )
    metadata = {"name": name}
    if namespace:
        metadata["namespace"] = namespace
    return {"apiVersion": group, "kind": kind, "metadata": metadata, **rest}


def container(image, mounts=None):
    body = {
        "name": "main",
        "image": image,
        "imagePullPolicy": "IfNotPresent",
        "securityContext": {
            "privileged": False,
            "allowPrivilegeEscalation": False,
            "readOnlyRootFilesystem": True,
            "capabilities": {"drop": ["ALL"]},
            "runAsUser": 10001,
        },
        "resources": {
            "requests": {"cpu": "100m", "memory": "128Mi"},
            "limits": {"cpu": "500m", "memory": "256Mi"},
        },
    }
    if mounts is not None:
        body["volumeMounts"] = mounts
    return body


def candidate(registered):
    journal = "/var/lib/gpu-platform/boundary-observer/" + registered["registration"]["source_id"]
    subject = [{"kind": "ServiceAccount", "name": "boundary-observer1", "namespace": SYSTEM}]

    def role_ref(kind, name):
        return {"apiGroup": "rbac.authorization.k8s.io", "kind": kind, "name": name}

    observer = object_(
        "DaemonSet",
        "boundary-observer1",
        SYSTEM,
        spec={
            "template": {
                "spec": {
                    "serviceAccountName": "boundary-observer1",
                    "automountServiceAccountToken": True,
                    "hostNetwork": False,
                    "hostPID": False,
                    "hostIPC": False,
                    "affinity": {
                        "nodeAffinity": {
                            "requiredDuringSchedulingIgnoredDuringExecution": {
                                "nodeSelectorTerms": [
                                    {
                                        "matchFields": [
                                            {
                                                "key": "metadata.name",
                                                "operator": "In",
                                                "values": ["workstation1"],
                                            }
                                        ]
                                    }
                                ]
                            }
                        }
                    },
                    "volumes": [
                        {
                            "name": "socket",
                            "hostPath": {"path": "/run/nri/nri.sock", "type": "Socket"},
                        },
                        {"name": "journal", "hostPath": {"path": journal, "type": "Directory"}},
                    ],
                    "containers": [
                        container(
                            IMAGE,
                            [
                                {
                                    "name": "socket",
                                    "mountPath": "/run/nri/nri.sock",
                                    "readOnly": True,
                                },
                                {"name": "journal", "mountPath": journal, "readOnly": False},
                            ],
                        )
                    ],
                }
            }
        },
    )
    job = object_(
        "Job",
        "cpu-canary1",
        TRIAL,
        spec={
            "activeDeadlineSeconds": 300,
            "template": {
                "spec": {
                    "restartPolicy": "Never",
                    "schedulingGates": [{"name": "gpu-platform.dev/source-ready"}],
                    "automountServiceAccountToken": False,
                    "containers": [container(CPU_IMAGE)],
                }
            },
        },
    )
    return [
        object_("Namespace", SYSTEM),
        object_("Namespace", TRIAL),
        object_("ServiceAccount", "boundary-observer1", SYSTEM),
        object_(
            "ConfigMap",
            "boundary-observer-config1",
            SYSTEM,
            immutable=True,
            data={"registration.json": canonical(registered).decode()},
        ),
        observer,
        object_(
            "Role",
            "trial-pods1",
            TRIAL,
            rules=[{"apiGroups": [""], "resources": ["pods"], "verbs": ["get", "list", "watch"]}],
        ),
        object_(
            "RoleBinding",
            "trial-pods1",
            TRIAL,
            subjects=subject,
            roleRef=role_ref("Role", "trial-pods1"),
        ),
        object_(
            "ClusterRole",
            "boundary-observer-scope1",
            rules=[
                {
                    "apiGroups": [""],
                    "resources": ["nodes"],
                    "resourceNames": ["workstation1"],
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
        ),
        object_(
            "ClusterRoleBinding",
            "boundary-observer-scope1",
            subjects=subject,
            roleRef=role_ref("ClusterRole", "boundary-observer-scope1"),
        ),
        job,
    ]


def test_candidate_reports_exact_surface_without_authorizing_apply():
    _, registered = registration()
    rows = candidate(registered)
    report = review_candidate(rows, registered, node_name="workstation1")
    assert report["top_level_objects"] == 10
    assert len(report["rollback_candidates_without_uids"]) == 10
    assert report["apply_authorized"] is False and report["uid_guarded_rollback_ready"] is False
    assert report["pod_security_admission_review_required"] is True
    assert report["image_artifact_verified"] is False
    assert report["host_paths"] == [
        "/run/nri/nri.sock",
        "/var/lib/gpu-platform/boundary-observer/" + registered["registration"]["source_id"],
    ]
    with pytest.raises(ValueError, match="S1ObjectCount"):
        review_candidate(rows, registered, node_name="spark-6bd6")


@pytest.mark.parametrize(
    "change",
    [
        "extra_object",
        "other_namespace",
        "mutable_config",
        "wrong_api_version",
        "mutable_image",
        "extra_hostpath",
        "extra_mount",
        "privileged",
        "host_network",
        "other_node",
        "broad_rbac",
        "gpu_job",
        "other_gpu_job",
        "ungated_job",
        "job_hostpath",
    ],
)
def test_candidate_rejects_scope_or_privilege_expansion(change):
    _, registered = registration()
    rows = candidate(registered)
    by_kind = {row["kind"]: row for row in rows}
    if change == "extra_object":
        rows.append(copy.deepcopy(rows[0]))
    elif change == "other_namespace":
        by_kind["DaemonSet"]["metadata"]["namespace"] = "kube-system"
    elif change == "mutable_config":
        by_kind["ConfigMap"]["immutable"] = False
    elif change == "wrong_api_version":
        by_kind["DaemonSet"]["apiVersion"] = "extensions/v1beta1"
    elif change == "mutable_image":
        by_kind["DaemonSet"]["spec"]["template"]["spec"]["containers"][0]["image"] = (
            "observer:latest"
        )
    elif change == "extra_hostpath":
        by_kind["DaemonSet"]["spec"]["template"]["spec"]["volumes"].append(
            {"name": "root", "hostPath": {"path": "/", "type": "Directory"}}
        )
    elif change == "extra_mount":
        by_kind["DaemonSet"]["spec"]["template"]["spec"]["containers"][0]["volumeMounts"].append(
            {"name": "other", "mountPath": "/host", "readOnly": True}
        )
    elif change == "privileged":
        by_kind["DaemonSet"]["spec"]["template"]["spec"]["containers"][0]["securityContext"][
            "privileged"
        ] = True
    elif change == "host_network":
        by_kind["DaemonSet"]["spec"]["template"]["spec"]["hostNetwork"] = True
    elif change == "other_node":
        by_kind["DaemonSet"]["spec"]["template"]["spec"]["affinity"]["nodeAffinity"][
            "requiredDuringSchedulingIgnoredDuringExecution"
        ]["nodeSelectorTerms"][0]["matchFields"][0]["values"] = ["spark-6bd6"]
    elif change == "broad_rbac":
        by_kind["ClusterRole"]["rules"][0]["verbs"] = ["get", "update"]
    elif change == "gpu_job":
        by_kind["Job"]["spec"]["template"]["spec"]["containers"][0]["resources"]["requests"][
            "nvidia.com/gpu"
        ] = "1"
    elif change == "other_gpu_job":
        by_kind["Job"]["spec"]["template"]["spec"]["containers"][0]["resources"]["requests"][
            "example.com/gpu"
        ] = "1"
    elif change == "ungated_job":
        by_kind["Job"]["spec"]["template"]["spec"]["schedulingGates"] = []
    else:
        by_kind["Job"]["spec"]["template"]["spec"]["volumes"] = [
            {"name": "host", "hostPath": {"path": "/etc", "type": "Directory"}}
        ]
    with pytest.raises(ValueError):
        review_candidate(rows, registered, node_name="workstation1")
