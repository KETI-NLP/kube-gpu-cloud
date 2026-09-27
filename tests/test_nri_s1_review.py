"""Offline S1 candidate surface rejects privilege, socket and accounting expansion."""

import copy
import json
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_s1_manifest import main as render_main
from gpu_platform_agent.nri_s1_manifest import render_candidate
from gpu_platform_agent.nri_s1_review import (
    PILOT_TARGET_FIELDS,
    SYSTEM,
    TRIAL,
    review_candidate,
)
from gpu_platform_evidence import canonical
from test_observation_ingest import registration

from scripts.probe_nri_s1_pilot_target import S1_SCOPE_FIELDS

IMAGE = "registry.example/observer@sha256:" + "a" * 64
CPU_IMAGE = "registry.example/cpu-probe@sha256:" + "b" * 64


def pilot_target(registered):
    scope = registered["registration"]["scope"]
    return {
        "contract": "gpu-platform-nri-s1-pilot-target/v2",
        "context": "pilot-context",
        "server": "https://pilot.invalid/k8s",
        "ca_sha256": "c" * 64,
        "cluster_uid": scope["cluster_uid"],
        "system_namespace": "gpu-source-pilot",
        "system_namespace_uid": str(uuid4()),
        "trial_namespace": "gpu-trial-pilot",
        "trial_namespace_uid": str(uuid4()),
        "node": "h200-pilot-01",
        "node_uid": scope["node_uid"],
        "boot_id": scope["boot_id"],
    }


def test_pilot_renderer_and_readonly_probe_share_exact_target_fields():
    assert PILOT_TARGET_FIELDS == S1_SCOPE_FIELDS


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
            "runAsNonRoot": True,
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
                    "securityContext": {
                        "runAsUser": 10001,
                        "runAsNonRoot": True,
                        "seccompProfile": {"type": "RuntimeDefault"},
                    },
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
    observer["spec"]["selector"] = {"matchLabels": {"app": "boundary-observer1"}}
    observer["spec"]["template"]["metadata"] = {"labels": {"app": "boundary-observer1"}}
    observer_container = observer["spec"]["template"]["spec"]["containers"][0]
    observer_container["command"] = ["/usr/local/bin/gpu-platform-nri-canary"]
    observer_container["args"] = [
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
        "c" * 64,
        "--token-file",
        "/var/run/secrets/kubernetes.io/serviceaccount/token",
        "--node-name",
        "workstation1",
        "--principal",
        "system:serviceaccount:gpu-platform-source-system1:boundary-observer1",
        "--duration-seconds",
        "300",
    ]
    job = object_(
        "Job",
        "cpu-canary1",
        TRIAL,
        spec={
            "activeDeadlineSeconds": 300,
            "template": {
                "spec": {
                    "restartPolicy": "Never",
                    "securityContext": {
                        "runAsUser": 10001,
                        "runAsNonRoot": True,
                        "seccompProfile": {"type": "RuntimeDefault"},
                    },
                    "affinity": observer["spec"]["template"]["spec"]["affinity"],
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
    assert report["namespace_psa_policy_undeclared"] is True
    assert report["hostpath_incompatible_with_baseline_and_restricted"] is True
    assert report["image_artifact_verified"] is False
    assert report["projected_token_readability_verified"] is False
    assert report["host_paths"] == [
        "/run/nri/nri.sock",
        "/var/lib/gpu-platform/boundary-observer/" + registered["registration"]["source_id"],
    ]
    with pytest.raises(ValueError, match="S1ObjectCount"):
        review_candidate(rows, registered, node_name="spark-6bd6")


@pytest.mark.parametrize("namespace", [SYSTEM, TRIAL])
@pytest.mark.parametrize("injection", ["psa", "finalizer"])
def test_candidate_rejects_unreviewed_namespace_policy(namespace, injection):
    _, registered = registration()
    rows = candidate(registered)
    target = next(
        row for row in rows if row["kind"] == "Namespace" and row["metadata"]["name"] == namespace
    )
    if injection == "psa":
        target["metadata"]["labels"] = {"pod-security.kubernetes.io/enforce": "privileged"}
    else:
        target["spec"] = {"finalizers": ["unexpected.example/retain"]}
    with pytest.raises(ValueError, match="S1NamespacePolicyUndeclared"):
        review_candidate(rows, registered, node_name="workstation1")


def test_renderer_matches_reviewed_shape_and_rejects_unpinned_inputs():
    _, registered = registration()
    rows = render_candidate(
        registered, observer_image=IMAGE, cpu_image=CPU_IMAGE, ca_sha256="c" * 64
    )
    assert rows == candidate(registered)
    assert review_candidate(rows, registered, node_name="workstation1")["apply_authorized"] is False
    for field, value in (
        ("observer_image", "observer:latest"),
        ("cpu_image", "cpu:latest"),
        ("ca_sha256", "bad"),
    ):
        options = {"observer_image": IMAGE, "cpu_image": CPU_IMAGE, "ca_sha256": "c" * 64}
        options[field] = value
        with pytest.raises(ValueError):
            render_candidate(registered, **options)


def test_preexisting_pilot_namespaces_render_eight_objects_without_namespace_create():
    _, registered = registration()
    target = pilot_target(registered)
    rows = render_candidate(
        registered,
        observer_image=IMAGE,
        cpu_image=CPU_IMAGE,
        ca_sha256="c" * 64,
        pilot_target=target,
    )
    report = review_candidate(rows, registered, node_name=target["node"], pilot_target=target)
    assert len(rows) == report["top_level_objects"] == 8
    assert not any(row["kind"] == "Namespace" for row in rows)
    assert all(row["kind"] != "Namespace" for row in report["rollback_candidates_without_uids"])
    assert report["preexisting_namespace_uids"] == {
        target["system_namespace"]: target["system_namespace_uid"],
        target["trial_namespace"]: target["trial_namespace_uid"],
    }
    assert report["apply_authorized"] is False
    assert report["namespace_psa_policy_undeclared"] is True
    assert f"namespaces/{target['system_namespace']}:get" in report["required_identity_calls"]
    assert f"namespaces/{target['trial_namespace']}:get" in report["required_identity_calls"]
    by_kind = {row["kind"]: row for row in rows}
    assert by_kind["DaemonSet"]["metadata"]["namespace"] == target["system_namespace"]
    assert by_kind["Job"]["metadata"]["namespace"] == target["trial_namespace"]
    assert by_kind["ClusterRole"]["rules"][0]["resourceNames"] == [target["node"]]
    affinity = by_kind["DaemonSet"]["spec"]["template"]["spec"]["affinity"]
    assert affinity["nodeAffinity"]["requiredDuringSchedulingIgnoredDuringExecution"][
        "nodeSelectorTerms"
    ][0]["matchFields"][0]["values"] == [target["node"]]
    with pytest.raises(ValueError, match="S1ObjectCount"):
        review_candidate(rows, registered, node_name="workstation1")
    with pytest.raises(ValueError, match="S1ObjectCount"):
        review_candidate(
            candidate(registered), registered, node_name=target["node"], pilot_target=target
        )


@pytest.mark.parametrize("field", ["cluster_uid", "node_uid", "boot_id"])
def test_pilot_target_registration_scope_drift_fails_before_render(field):
    _, registered = registration()
    target = pilot_target(registered)
    target[field] = str(uuid4())
    with pytest.raises(ValueError, match="S1PilotRegistrationScopeMismatch"):
        render_candidate(
            registered,
            observer_image=IMAGE,
            cpu_image=CPU_IMAGE,
            ca_sha256="c" * 64,
            pilot_target=target,
        )


@pytest.mark.parametrize(
    "change", ["reserved_namespace", "duplicate_namespace", "bad_uid", "wrong_node"]
)
def test_pilot_target_invalid_scope_fails_before_render(change):
    _, registered = registration()
    target = pilot_target(registered)
    if change == "reserved_namespace":
        target["trial_namespace"] = "kube-system"
    elif change == "duplicate_namespace":
        target["trial_namespace"] = target["system_namespace"]
    elif change == "bad_uid":
        target["system_namespace_uid"] = "not-a-uid"
    else:
        target["node"] = "OTHER_NODE"
    with pytest.raises(ValueError, match="S1PilotTargetInvalid"):
        render_candidate(
            registered,
            observer_image=IMAGE,
            cpu_image=CPU_IMAGE,
            ca_sha256="c" * 64,
            pilot_target=target,
        )


@pytest.mark.parametrize("change", ["node", "namespace", "rbac", "gpu", "hostpath"])
def test_pilot_reviewer_rejects_scope_or_privilege_expansion(change):
    _, registered = registration()
    target = pilot_target(registered)
    rows = render_candidate(
        registered,
        observer_image=IMAGE,
        cpu_image=CPU_IMAGE,
        ca_sha256="c" * 64,
        pilot_target=target,
    )
    by_kind = {row["kind"]: row for row in rows}
    if change == "node":
        by_kind["DaemonSet"]["spec"]["template"]["spec"]["affinity"]["nodeAffinity"][
            "requiredDuringSchedulingIgnoredDuringExecution"
        ]["nodeSelectorTerms"][0]["matchFields"][0]["values"] = ["other-node"]
    elif change == "namespace":
        by_kind["DaemonSet"]["metadata"]["namespace"] = "default"
    elif change == "rbac":
        by_kind["ClusterRole"]["rules"][0]["resourceNames"] = ["other-node"]
    elif change == "gpu":
        by_kind["Job"]["spec"]["template"]["spec"]["containers"][0]["resources"]["requests"][
            "nvidia.com/gpu"
        ] = "1"
    else:
        by_kind["DaemonSet"]["spec"]["template"]["spec"]["volumes"].append(
            {"name": "root", "hostPath": {"path": "/", "type": "Directory"}}
        )
    with pytest.raises(ValueError):
        review_candidate(rows, registered, node_name=target["node"], pilot_target=target)


def test_pilot_render_cli_requires_private_target_and_remains_review_only(tmp_path, capsys):
    _, registered = registration()
    target = pilot_target(registered)
    registration_file = tmp_path / "registration.json"
    registration_file.write_text(json.dumps(registered))
    registration_file.chmod(0o600)
    target_file = tmp_path / "target.json"
    target_file.write_text(json.dumps(target))
    target_file.chmod(0o600)
    args = [
        "--registration-file",
        str(registration_file),
        "--observer-image",
        IMAGE,
        "--cpu-image",
        CPU_IMAGE,
        "--ca-sha256",
        "c" * 64,
        "--pilot-target-file",
        str(target_file),
    ]
    render_main(args)
    bundle = json.loads(capsys.readouterr().out)
    assert bundle["review_only"] is True
    assert bundle["review"]["top_level_objects"] == 8
    assert bundle["review"]["apply_authorized"] is False
    target_file.chmod(0o644)
    with pytest.raises(ValueError, match="PrivateSourceFileRequired"):
        render_main(args)


def test_render_cli_emits_review_bundle_not_apply_list(tmp_path, capsys):
    _, registered = registration()
    path = tmp_path / "registration.json"
    path.write_text(json.dumps(registered))
    path.chmod(0o600)
    render_main(
        [
            "--registration-file",
            str(path),
            "--observer-image",
            IMAGE,
            "--cpu-image",
            CPU_IMAGE,
            "--ca-sha256",
            "c" * 64,
        ]
    )
    bundle = json.loads(capsys.readouterr().out)
    assert bundle["review_only"] is True
    assert bundle["objects"] == candidate(registered)
    assert bundle["review"]["apply_authorized"] is False
    path.chmod(0o644)
    with pytest.raises(ValueError, match="PrivateSourceFileRequired"):
        render_main(
            [
                "--registration-file",
                str(path),
                "--observer-image",
                IMAGE,
                "--cpu-image",
                CPU_IMAGE,
                "--ca-sha256",
                "c" * 64,
            ]
        )


@pytest.mark.parametrize(
    "change",
    ["command", "api_server", "ca", "node_arg", "principal_arg", "extra_env", "selector"],
)
def test_candidate_rejects_execution_boundary_changes(change):
    _, registered = registration()
    rows = candidate(registered)
    ds = next(row for row in rows if row["kind"] == "DaemonSet")
    pod = ds["spec"]["template"]["spec"]
    container = pod["containers"][0]
    if change == "command":
        container["command"] = ["/bin/sh"]
    elif change == "api_server":
        container["args"][7] = "https://other.example"
    elif change == "ca":
        container["args"][11] = "not-pinned"
    elif change == "node_arg":
        container["args"][15] = "spark-6bd6"
    elif change == "principal_arg":
        container["args"][17] = "system:serviceaccount:other:boundary-observer1"
    elif change == "extra_env":
        container["env"] = [{"name": "LEAK", "value": "x"}]
    else:
        ds["spec"]["selector"] = {"matchLabels": {"app": "other"}}
    with pytest.raises(ValueError, match="S1ExecutionBoundary|S1SelectorBoundary"):
        review_candidate(rows, registered, node_name="workstation1")


def test_pilot_candidate_pins_canary_identity_to_the_target():
    _, registered = registration()
    target = pilot_target(registered)
    rows = render_candidate(
        registered,
        observer_image=IMAGE,
        cpu_image=CPU_IMAGE,
        ca_sha256=target["ca_sha256"],
        pilot_target=target,
    )
    observer = next(row for row in rows if row["kind"] == "DaemonSet")
    args = observer["spec"]["template"]["spec"]["containers"][0]["args"]
    assert args[args.index("--node-name") + 1] == target["node"]
    assert args[args.index("--principal") + 1] == (
        "system:serviceaccount:gpu-source-pilot:boundary-observer1"
    )


@pytest.mark.parametrize("field", ["pod_uid", "container_uid", "non_root"])
def test_candidate_requires_one_non_root_projected_token_owner(field):
    _, registered = registration()
    rows = candidate(registered)
    pod = next(row for row in rows if row["kind"] == "DaemonSet")["spec"]["template"]["spec"]
    if field == "pod_uid":
        pod["securityContext"]["runAsUser"] = 0
    elif field == "container_uid":
        pod["containers"][0]["securityContext"]["runAsUser"] = 0
    else:
        pod["containers"][0]["securityContext"]["runAsNonRoot"] = False
    with pytest.raises(ValueError, match="S1PodBoundary|S1ContainerBoundary"):
        review_candidate(rows, registered, node_name="workstation1")


@pytest.mark.parametrize("kind", ["DaemonSet", "Job"])
@pytest.mark.parametrize("change", ["missing", "unconfined"])
def test_candidate_requires_runtime_default_seccomp_for_every_pod(kind, change):
    _, registered = registration()
    rows = candidate(registered)
    pod = next(row for row in rows if row["kind"] == kind)["spec"]["template"]["spec"]
    if change == "missing":
        pod["securityContext"].pop("seccompProfile")
    else:
        pod["securityContext"]["seccompProfile"] = {"type": "Unconfined"}
    with pytest.raises(ValueError, match="S1PodBoundary"):
        review_candidate(rows, registered, node_name="workstation1")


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
        "job_other_node",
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
    elif change == "job_other_node":
        by_kind["Job"]["spec"]["template"]["spec"]["affinity"] = {}
    else:
        by_kind["Job"]["spec"]["template"]["spec"]["volumes"] = [
            {"name": "host", "hostPath": {"path": "/etc", "type": "Directory"}}
        ]
    with pytest.raises(ValueError):
        review_candidate(rows, registered, node_name="workstation1")
