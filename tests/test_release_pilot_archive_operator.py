import copy
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_prepare_release_pilot_archive import apply_patch_to_snapshot
from test_release_pilot_kubernetes_bundle import arguments, load
from test_release_pilot_kubernetes_bundle import manifest as _manifest

from scripts import run_release_pilot_archive_operator as operator
from scripts.release_pilot_kubernetes_bundle import observation_archive_pvc, render

manifest = _manifest


@pytest.fixture
def prepared(tmp_path, manifest):
    args = arguments(tmp_path, manifest)
    render(args)
    secret = load(tmp_path / "bundle/20-migrate.json")["items"][0]
    deployments = [
        v for v in load(tmp_path / "bundle/50-runtime.json")["items"] if v["kind"] == "Deployment"
    ]
    store_id = str(uuid4())
    pvc = observation_archive_pvc(args.namespace, store_id)
    for obj in (secret, pvc, *deployments):
        obj["metadata"].update(uid=str(uuid4()), resourceVersion="123", generation=1)
    for deployment in deployments:
        deployment["spec"]["template"]["metadata"].setdefault("annotations", {})[
            "gpu-platform.dev/release-manifest-sha256"
        ] = "a" * 64
    pvc["spec"]["volumeName"] = "pvc-" + pvc["metadata"]["uid"]
    pvc["status"] = {"phase": "Bound", "capacity": {"storage": "1Gi"}}
    sc = {
        "apiVersion": "storage.k8s.io/v1",
        "kind": "StorageClass",
        "metadata": {"name": "longhorn", "uid": str(uuid4()), "resourceVersion": "42"},
        "provisioner": "driver.longhorn.io",
        "reclaimPolicy": "Delete",
        "parameters": {"fixture": "1"},
    }
    pv = {
        "apiVersion": "v1",
        "kind": "PersistentVolume",
        "metadata": {
            "name": pvc["spec"]["volumeName"],
            "uid": str(uuid4()),
            "resourceVersion": "43",
        },
        "status": {"phase": "Bound"},
        "spec": {
            "storageClassName": "longhorn",
            "volumeMode": "Filesystem",
            "accessModes": ["ReadWriteOnce"],
            "capacity": {"storage": "1Gi"},
            "persistentVolumeReclaimPolicy": "Delete",
            "csi": {"driver": "driver.longhorn.io", "volumeHandle": pvc["spec"]["volumeName"]},
            "claimRef": {
                "apiVersion": "v1",
                "kind": "PersistentVolumeClaim",
                "name": pvc["metadata"]["name"],
                "namespace": args.namespace,
                "uid": pvc["metadata"]["uid"],
            },
        },
    }
    target = {
        "cluster_uid": str(uuid4()),
        "namespace": args.namespace,
        "namespace_uid": str(uuid4()),
        "node": "workstation1",
        "node_uid": str(uuid4()),
        "node_boot_id": str(uuid4()),
        "context": "fixture",
        "expected_subject": "operator",
        "runtime_image_id": "sha256:" + "b" * 64,
    }
    plan = operator.prepare_plan(target, secret, deployments, pvc, sc, pv, store_id)
    directory = tmp_path / "operator"
    operator.write_plan(directory, plan)
    kubeconfig = directory / "kubeconfig"
    kubeconfig.write_bytes(b"private-fixture-kubeconfig")
    kubeconfig.chmod(0o600)
    fake = FakeKubernetes(plan)
    return SimpleNamespace(plan=plan, directory=directory, kubeconfig=kubeconfig, fake=fake)


class FakeKubernetes:
    def __init__(self, value):
        self.value = copy.deepcopy(value)
        self.target = copy.deepcopy(value["target"])
        self.secret = copy.deepcopy(value["secret"])
        self.deployments = copy.deepcopy(value["deployments"])
        self.pvc, self.sc, self.pv = (
            copy.deepcopy(value[k]) for k in ("pvc", "storage_class", "pv")
        )
        self.subject = "operator"
        self.allowed = True
        self.effects = []
        self.dry_runs = []
        self.after_effect = None
        self.lose_effect = None
        self.race = None
        self.pod_mutator = None
        self.rs_mutator = None
        self.partial_list = False
        self.readiness = True

    def rs(self, name):
        deployment = self.deployments[name]
        rs = {
            "metadata": {
                "name": name + "-rs",
                "namespace": self.target["namespace"],
                "uid": deployment["metadata"]["uid"] + "-rs",
                "ownerReferences": [
                    {
                        "apiVersion": "apps/v1",
                        "kind": "Deployment",
                        "controller": True,
                        "name": name,
                        "uid": deployment["metadata"]["uid"],
                    }
                ],
            },
            "spec": {"template": copy.deepcopy(deployment["spec"]["template"])},
        }
        if self.rs_mutator:
            self.rs_mutator(rs)
        return rs

    def pod(self, name):
        deployment = self.deployments[name]
        spec = copy.deepcopy(deployment["spec"]["template"]["spec"])
        pod = {
            "metadata": {
                "name": name + "-pod",
                "namespace": self.target["namespace"],
                "uid": deployment["metadata"]["uid"] + "-pod",
                "annotations": copy.deepcopy(
                    deployment["spec"]["template"]["metadata"].get("annotations", {})
                ),
                "ownerReferences": [
                    {
                        "apiVersion": "apps/v1",
                        "kind": "ReplicaSet",
                        "controller": True,
                        "name": name + "-rs",
                        "uid": self.rs(name)["metadata"]["uid"],
                    }
                ],
            },
            "spec": spec,
            "status": {
                "phase": "Running",
                "containerStatuses": [
                    {
                        "name": c["name"],
                        "ready": True,
                        "restartCount": 0,
                        "imageID": self.target["runtime_image_id"],
                    }
                    for c in spec.get("containers", [])
                ],
                "initContainerStatuses": [
                    {
                        "name": c["name"],
                        "restartCount": 0,
                        "imageID": self.target["runtime_image_id"],
                        "state": {"terminated": {"exitCode": 0}},
                    }
                    for c in spec.get("initContainers", [])
                ],
            },
        }
        if self.pod_mutator:
            self.pod_mutator(pod)
        return pod

    def get(self, path):
        ns = self.target["namespace"]
        if path == "/api/v1/namespaces/kube-system":
            return {"metadata": {"uid": self.target["cluster_uid"]}}
        if path == f"/api/v1/namespaces/{ns}":
            return {"metadata": {"uid": self.target["namespace_uid"]}}
        if path == "/api/v1/nodes/workstation1":
            return {
                "metadata": {"uid": self.target["node_uid"]},
                "status": {
                    "nodeInfo": {"bootID": self.target["node_boot_id"]},
                    "conditions": [{"type": "Ready", "status": "True"}],
                },
            }
        if "/secrets/" in path:
            return self.secret
        if "/persistentvolumeclaims/" in path:
            return self.pvc
        if "/storageclasses/" in path:
            return self.sc
        if "/persistentvolumes/" in path:
            return self.pv
        if "/deployments/" in path:
            row = copy.deepcopy(self.deployments[path.rsplit("/", 1)[1]])
            row["status"] = {
                "observedGeneration": row["metadata"]["generation"],
                "updatedReplicas": 1,
                "readyReplicas": int(self.readiness),
                "availableReplicas": int(self.readiness),
            }
            return row
        if "/replicasets/" in path:
            return self.rs(path.rsplit("/", 1)[1].removesuffix("-rs"))
        if "/pods?" in path:
            component = path.split("%3D")[-1]
            name = next(n for n, c in operator.runtime.DEPLOYMENTS.items() if c == component)
            return {
                "apiVersion": "v1",
                "kind": "PodList",
                "metadata": {
                    "resourceVersion": "234",
                    "continue": "more" if self.partial_list else "",
                },
                "items": [self.pod(name)],
            }
        raise AssertionError("unexpected read")

    def __call__(self, args, *, input=None, **kwargs):
        if "whoami" in args:
            value = {"status": {"userInfo": {"username": self.subject}}}
            return SimpleNamespace(returncode=0, stdout=canonical(value), stderr=b"")
        if "can-i" in args:
            return SimpleNamespace(
                returncode=0, stdout=b"yes\n" if self.allowed else b"no\n", stderr=b""
            )
        if "--raw" in args:
            return SimpleNamespace(returncode=0, stdout=canonical(self.get(args[-1])), stderr=b"")
        assert "patch" in args and "--patch-file=/dev/stdin" in args
        resource = args[args.index("patch") + 1]
        step = "secret" if resource.startswith("secret/") else "api"
        current = self.secret if step == "secret" else self.deployments[operator.archive.API_NAME]
        dry = "--dry-run=server" in args
        if not dry and self.race:
            self.race(current)
        try:
            desired = apply_patch_to_snapshot(current, json.loads(input))
        except ValueError:
            return SimpleNamespace(
                returncode=1, stdout=b"", stderr=b"private server CAS diagnostic"
            )
        if dry:
            self.dry_runs.append(step)
        else:
            desired["metadata"]["resourceVersion"] = str(
                int(current["metadata"]["resourceVersion"]) + 1
            )
            desired["metadata"]["generation"] += 1
            if step == "secret":
                self.secret = desired
            else:
                self.deployments[operator.archive.API_NAME] = desired
            self.effects.append(step)
            if self.after_effect:
                self.after_effect(step)
            if self.lose_effect == step:
                self.lose_effect = None
                raise subprocess.TimeoutExpired(args, 20)
        return SimpleNamespace(returncode=0, stdout=(resource + "\n").encode(), stderr=b"")


def execute(prepared, step):
    return operator.execute(
        prepared.directory,
        prepared.plan["plan_sha256"],
        prepared.kubeconfig,
        step,
        runner=prepared.fake,
    )


def test_install_replay_and_template_readiness_preserve_workers_credentials_and_storage(prepared):
    p = prepared
    workers = {
        n: digest(d) for n, d in p.fake.deployments.items() if n != operator.archive.API_NAME
    }
    storage = digest([p.fake.pvc, p.fake.sc, p.fake.pv])
    assert execute(p, "inspect")["states"] == {"secret": "original", "api": "original"}
    assert execute(p, "dry-run")["patched"] == []
    assert p.fake.effects == []
    result = execute(p, "install")
    assert result["patched"] == ["secret", "api"]
    assert result["states"] == {"secret": "desired", "api": "desired"}
    assert execute(p, "install")["patched"] == []
    proof = execute(p, "verify-runtime")
    assert len(proof["ready"]) == 4
    assert proof["archive_restart_readback_accepted"] is False
    assert proof["storage_ownership_verified"] is False
    assert proof["gpu_release_authority"] is False
    assert workers == {
        n: digest(d) for n, d in p.fake.deployments.items() if n != operator.archive.API_NAME
    }
    assert storage == digest([p.fake.pvc, p.fake.sc, p.fake.pv])
    assert all(
        p.fake.secret["data"][k] == v
        for k, v in p.plan["secret"]["data"].items()
        if k != "config.json"
    )


def test_native_kubernetes_omits_archive_readonly_false_without_changing_mount(prepared):
    p = prepared

    def native_encode(step):
        if step == "api":
            product = next(
                c
                for c in p.fake.deployments[operator.archive.API_NAME]["spec"]["template"]["spec"][
                    "containers"
                ]
                if c["name"] == "product"
            )
            mount = next(m for m in product["volumeMounts"] if m["name"] == "observation-archive")
            assert mount.pop("readOnly") is False

    p.fake.after_effect = native_encode
    assert execute(p, "install")["states"] == {"secret": "desired", "api": "desired"}
    assert execute(p, "install")["patched"] == []
    assert len(execute(p, "verify-runtime")["ready"]) == 4
    assert p.fake.effects == ["secret", "api"]


def test_admission_added_pod_metadata_does_not_replace_expected_archive_marker(prepared):
    p = prepared
    execute(p, "install")
    p.fake.pod_mutator = lambda pod: pod["metadata"]["annotations"].update(
        {"cni.fixture/ip": "192.0.2.1"}
    )
    assert len(execute(p, "verify-runtime")["ready"]) == 4
    p.fake.pod_mutator = lambda pod: pod["metadata"]["annotations"].update(
        {"gpu-platform.dev/archive-store-id": str(uuid4())}
    )
    with pytest.raises(ValueError, match="TemplateDrift"):
        execute(p, "verify-runtime")


def test_pod_owner_uid_change_between_ready_and_template_readback_is_rejected(prepared):
    p = prepared
    execute(p, "install")
    reads = 0

    def change_after_ready(pod):
        nonlocal reads
        reads += 1
        if reads == 2:
            pod["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())

    p.fake.pod_mutator = change_after_ready
    with pytest.raises(ValueError, match="TemplateDrift"):
        execute(p, "verify-runtime")


@pytest.mark.parametrize("effect", ["secret", "api"])
def test_response_loss_then_reopen_reconciles_exact_desired_without_second_patch(prepared, effect):
    p = prepared
    p.fake.lose_effect = effect
    with pytest.raises(ValueError, match="OutcomeUnknown"):
        execute(p, "install")
    assert p.fake.effects == (["secret"] if effect == "secret" else ["secret", "api"])
    result = execute(p, "install")
    assert result["states"] == {"secret": "desired", "api": "desired"}
    assert p.fake.effects == ["secret", "api"]


def test_process_exit_after_secret_commit_reopens_same_private_plan_and_intent(prepared):
    p = prepared
    state_path = p.directory / "interrupted-state.json"
    child = """
import json, os, sys
from pathlib import Path
from gpu_platform_evidence import canonical
from test_release_pilot_archive_operator import FakeKubernetes
from scripts import run_release_pilot_archive_operator as operator
directory, kubeconfig, state_path = map(Path, sys.argv[1:])
value = json.loads((directory / 'operator.private.json').read_bytes())
fake = FakeKubernetes(value)
def interrupted(step):
    operator._write_new(state_path, canonical({'secret':fake.secret,'deployments':fake.deployments}), 0o600)
    operator.shared._fsync_directory(directory)
    os._exit(77)
fake.after_effect = interrupted
operator.execute(directory, value['plan_sha256'], kubeconfig, 'install', runner=fake)
"""
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(
            (
                str(Path.cwd()),
                str(Path.cwd() / "tests"),
                *(path for path in os.environ.get("PYTHONPATH", "").split(os.pathsep) if path),
            )
        ),
    }
    result = subprocess.run(
        [sys.executable, "-c", child, str(p.directory), str(p.kubeconfig), str(state_path)],
        env=env,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 77
    state = json.loads(state_path.read_bytes())
    p.fake.secret, p.fake.deployments = state["secret"], state["deployments"]
    assert execute(p, "install")["patched"] == ["api"]
    assert p.fake.effects == ["api"]


@pytest.mark.parametrize(
    "fault",
    [
        "subject",
        "permission",
        "cluster",
        "namespace",
        "boot",
        "node",
        "pvc-uid",
        "pv-uid",
        "pv-claim",
        "pv-handle",
        "sc-uid",
        "sc-parameters",
        "pvc-unbound",
        "pvc-capacity",
        "pvc-deleting",
        "secret",
        "api",
        "worker",
    ],
)
def test_current_drift_or_revocation_prevents_effects(prepared, fault):
    p = prepared
    if fault == "subject":
        p.fake.subject = "another"
    elif fault == "permission":
        p.fake.allowed = False
    elif fault in {"cluster", "namespace", "boot", "node"}:
        key = {
            "cluster": "cluster_uid",
            "namespace": "namespace_uid",
            "boot": "node_boot_id",
            "node": "node_uid",
        }[fault]
        p.fake.target[key] = str(uuid4())
    elif fault.endswith("-uid"):
        {"pvc-uid": p.fake.pvc, "pv-uid": p.fake.pv, "sc-uid": p.fake.sc}[fault]["metadata"][
            "uid"
        ] = str(uuid4())
    elif fault == "pv-claim":
        p.fake.pv["spec"]["claimRef"]["uid"] = str(uuid4())
    elif fault == "pv-handle":
        p.fake.pv["spec"]["csi"]["volumeHandle"] = "foreign"
    elif fault == "sc-parameters":
        p.fake.sc["parameters"]["fixture"] = "other"
    elif fault == "pvc-unbound":
        p.fake.pvc["status"]["phase"] = "Pending"
    elif fault == "pvc-capacity":
        p.fake.pvc["status"]["capacity"]["storage"] = "5Gi"
    elif fault == "pvc-deleting":
        p.fake.pvc["metadata"]["deletionTimestamp"] = "2026-10-02T00:00:00Z"
    elif fault == "secret":
        p.fake.secret["data"]["cursor.secret"] = "foreign"
    else:
        name = operator.archive.API_NAME if fault == "api" else "gpu-platform-worker"
        p.fake.deployments[name]["spec"]["replicas"] = 0
    with pytest.raises(ValueError):
        execute(p, "install")
    assert p.fake.effects == []


def test_permission_revoked_after_first_patch_preserves_partial_state_and_resumes(prepared):
    p = prepared
    p.fake.after_effect = lambda _: setattr(p.fake, "allowed", False)
    with pytest.raises(ValueError, match="AccessDenied"):
        execute(p, "install")
    assert p.fake.effects == ["secret"]
    p.fake.after_effect = None
    p.fake.allowed = True
    assert execute(p, "install")["patched"] == ["api"]


@pytest.mark.parametrize("field", ["uid", "resourceVersion", "body"])
def test_patch_cas_race_never_overwrites_changed_current_object(prepared, field):
    p = prepared

    def race(obj):
        if field == "body":
            obj["data"]["foreign"] = "present"
        else:
            obj["metadata"][field] = str(uuid4()) if field == "uid" else "999"

    p.fake.race = race
    with pytest.raises(ValueError, match="OutcomeUnknown"):
        execute(p, "install")
    assert p.fake.effects == []


def test_intent_fsync_failure_has_no_effect_and_same_plan_can_resume(prepared, monkeypatch):
    p = prepared
    real = operator.shared._fsync_directory
    monkeypatch.setattr(
        operator.shared,
        "_fsync_directory",
        lambda _: (_ for _ in ()).throw(OSError("fixture ENOSPC")),
    )
    with pytest.raises(OSError):
        execute(p, "install")
    assert p.fake.effects == []
    monkeypatch.setattr(operator.shared, "_fsync_directory", real)
    assert execute(p, "install")["patched"] == ["secret", "api"]


def test_foreign_desired_state_without_intent_is_not_adopted(prepared):
    p = prepared
    p.fake.secret["data"] = copy.deepcopy(p.plan["desired_secret_data"])
    with pytest.raises(ValueError, match="DesiredWithoutIntent"):
        execute(p, "install")
    assert p.fake.effects == []


def test_intent_tamper_and_plan_tamper_fail_before_mutation(prepared):
    p = prepared
    operator._intent(p.directory, p.plan, "secret")
    path = p.directory / "intent-secret.json"
    record = json.loads(path.read_bytes())
    record["operator_plan_sha256"] = "0" * 64
    path.write_bytes(canonical(record))
    with pytest.raises(ValueError, match="IntentDrift"):
        execute(p, "install")
    plan = copy.deepcopy(p.plan)
    plan["desired_secret_data"]["foreign"] = "not-approved"
    with pytest.raises(ValueError, match="PlanChanged"):
        operator.validate_plan(plan, p.plan["plan_sha256"])
    assert p.fake.effects == []


def test_independent_writer_lock_blocks_competing_operator(prepared):
    p = prepared
    with operator.shared._lock(p.directory):
        with pytest.raises(ValueError, match="AlreadyRunning"):
            execute(p, "install")
    assert p.fake.effects == []


@pytest.mark.parametrize(
    "fault",
    ["stale-pod-mount", "stale-rs-template", "ephemeral-container", "partial-list", "not-ready"],
)
def test_runtime_readiness_cannot_certify_old_pod_missing_mount_or_incomplete_evidence(
    prepared, fault
):
    p = prepared
    execute(p, "install")
    if fault == "stale-pod-mount":
        p.fake.pod_mutator = lambda pod: pod["spec"].update(volumes=[])
    elif fault == "stale-rs-template":
        p.fake.rs_mutator = lambda rs: rs["spec"]["template"]["spec"].update(volumes=[])
    elif fault == "ephemeral-container":
        p.fake.pod_mutator = lambda pod: pod["spec"].update(
            ephemeralContainers=[{"name": "foreign"}]
        )
    elif fault == "partial-list":
        p.fake.partial_list = True
    else:
        p.fake.readiness = False
    with pytest.raises(ValueError):
        execute(p, "verify-runtime")
    assert p.fake.effects == ["secret", "api"]


def test_plan_hash_is_not_authorization_and_offline_cli_never_prints_secret(prepared, tmp_path):
    p = prepared
    paths = {}
    for name, value in (
        ("target", p.plan["target"]),
        ("secret", p.plan["secret"]),
        ("deployments", {"deployments": list(p.plan["deployments"].values())}),
        ("pvc", p.plan["pvc"]),
        ("storage-class", p.plan["storage_class"]),
        ("pv", p.plan["pv"]),
    ):
        path = tmp_path / (name + ".json")
        path.write_bytes(canonical(value))
        path.chmod(0o600)
        paths[name] = path
    output = tmp_path / "cli-plan"
    args = [
        sys.executable,
        "-m",
        "scripts.run_release_pilot_archive_operator",
        "prepare",
        "--directory",
        str(output),
        "--store-id",
        p.plan["archive"]["store_id"],
    ]
    for name, path in paths.items():
        args.extend(["--" + name + "-file", str(path)])
    result = subprocess.run(args, capture_output=True, timeout=20, check=True)
    assert json.loads(result.stdout)["cluster_mutation_performed"] is False
    assert all(
        v.encode() not in result.stdout + result.stderr for v in p.plan["secret"]["data"].values()
    )
    assert output.stat().st_mode & 0o777 == 0o700
    assert (output / "operator.private.json").stat().st_mode & 0o777 == 0o600
    failed = subprocess.run(args, capture_output=True, timeout=20)
    assert failed.returncode == 1
    assert failed.stderr == b"ArchiveOperatorFailedInspectPrivatePlan\n"


def test_kubeconfig_mutation_and_symlink_plan_are_rejected(prepared):
    p = prepared
    with operator.KubectlGuard(p.kubeconfig, p.plan, runner=p.fake) as guard:
        p.kubeconfig.write_bytes(b"changed")
        with pytest.raises(ValueError, match="CredentialChanged"):
            guard.current()
    path = p.directory / "operator.private.json"
    original = p.directory / "original.json"
    path.rename(original)
    path.symlink_to(original)
    with pytest.raises((ValueError, OSError)):
        execute(p, "install")
    assert p.fake.effects == []
