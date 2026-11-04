"""TEST Kubernetes installation history is never physical or accounting proof."""

import copy
import hashlib
import json
import os
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_release_pilot_kubernetes_bundle import arguments
from test_release_pilot_kubernetes_bundle import manifest as manifest

from scripts.install_release_pilot_bundle import (
    PHASES,
    Installer,
    Kubernetes,
    accepted,
    load_bundle,
    object_key,
)
from scripts.release_pilot_kubernetes_bundle import SCHEMA_VERSION, render


class Remote:
    def __init__(self):
        self.objects = {}
        self.posts = 0
        self.allowed = True
        self.create_allowed = True
        self.lost = None
        self.guards = 0
        self.bad_dry = False

    def guard(self, events):
        self.guards += 1
        if not self.allowed:
            raise ValueError("TEST-current-authority-denied")

    def authorize(self, key):
        self.guard([])
        if not self.create_allowed:
            raise ValueError("TEST-create-authority-revoked")

    def get(self, key):
        return copy.deepcopy(self.objects.get(tuple(key)))

    def dry_run(self, desired):
        result = copy.deepcopy(desired)
        if self.bad_dry:
            result["metadata"]["annotations"]["gpu-platform.dev/fresh-install-body"] = "bad"
        return result

    def create(self, desired):
        self.posts += 1
        if self.lost == "before":
            raise TimeoutError("TEST unknown before object readback")
        result = copy.deepcopy(desired)
        result["metadata"]["uid"] = str(uuid4())
        self.objects[tuple(object_key(result))] = result
        if self.lost == "after":
            raise TimeoutError("TEST lost response after create")
        if self.lost == "revoke":
            self.allowed = False
        return copy.deepcopy(result)

    def job_pods(self, key):
        job = self.get(key)
        return [
            {
                "metadata": {
                    "uid": str(uuid4()),
                    "ownerReferences": [{"controller": True, "uid": job["metadata"]["uid"]}],
                },
                "spec": copy.deepcopy(job["spec"]["template"]["spec"]),
                "status": {
                    "phase": "Succeeded",
                    "containerStatuses": [
                        {"imageID": "sha256:" + "a" * 64, "state": {"terminated": {"exitCode": 0}}}
                    ],
                },
            }
        ]


def fixture(tmp_path):
    root = tmp_path / "history"
    root.mkdir(mode=0o700)
    obj = {
        "apiVersion": "v1",
        "kind": "Namespace",
        "metadata": {"name": "gpu-platform-pilot-release-test"},
    }
    return (
        root,
        obj,
        Remote(),
        {"contract": "TEST-private-install-scope", "bundle_sha256": "a" * 64},
    )


def test_exact_replay_and_process_restart_retains_UID_and_single_CREATE(tmp_path):
    root, obj, remote, header = fixture(tmp_path)
    i = Installer(root, header)
    first = i.create(obj, remote)
    original = copy.deepcopy(obj)
    head = i.head
    assert i.create(obj, remote) == first and i.head == head
    i.close()
    i = Installer(root, header)
    try:
        assert i.create(obj, remote) == first and i.head == head and remote.posts == 1
        assert obj == original
    finally:
        i.close()


@pytest.mark.parametrize("lost", ["before", "after", "revoke"])
def test_response_loss_or_revoke_requires_current_exact_readback_never_blind_retry(tmp_path, lost):
    root, obj, remote, header = fixture(tmp_path)
    remote.lost = lost
    i = Installer(root, header)
    with pytest.raises((TimeoutError, ValueError)):
        i.create(obj, remote)
    assert not i.rows("Created", object_key(obj))
    i.close()
    remote.allowed = True
    remote.lost = None
    i = Installer(root, header)
    try:
        if lost == "before":
            with pytest.raises(ValueError, match="CreateOutcomeUnknown"):
                i.create(obj, remote)
        else:
            assert i.create(obj, remote)["metadata"]["uid"]
            assert i.rows("Created", object_key(obj))[0]["response_loss_readback"]
        assert remote.posts == 1
    finally:
        i.close()


@pytest.mark.parametrize(
    "fault", ["foreign", "dry", "body", "UID", "absent", "current", "create-current", "lock"]
)
def test_foreign_drift_currentness_or_lock_swap_never_recreates(tmp_path, fault):
    root, obj, remote, header = fixture(tmp_path)
    i = Installer(root, header)
    try:
        if fault == "foreign":
            remote.objects[tuple(object_key(obj))] = {
                **obj,
                "metadata": {**obj["metadata"], "uid": str(uuid4())},
            }
        elif fault == "dry":
            remote.bad_dry = True
        else:
            i.create(obj, remote)
            if fault == "body":
                obj["metadata"]["labels"] = {"changed": "true"}
            elif fault == "UID":
                remote.objects[tuple(object_key(obj))]["metadata"]["uid"] = str(uuid4())
            elif fault == "absent":
                remote.objects.clear()
            elif fault == "current":
                remote.allowed = False
            elif fault == "create-current":
                remote.create_allowed = False
            else:
                os.rename(root / "install.lock", root / "original.lock")
                (root / "install.lock").write_bytes(b"")
                (root / "install.lock").chmod(0o600)
                obj = {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": "different"}}
        count = remote.posts
        with pytest.raises(ValueError):
            i.create(obj, remote)
        assert remote.posts == count
    finally:
        i.close()


def test_single_local_writer_scope_pin_and_immutable_history(tmp_path):
    root, obj, remote, header = fixture(tmp_path)
    i = Installer(root, header)
    try:
        with pytest.raises(BlockingIOError):
            Installer(root, header)
        i.create(obj, remote)
        with pytest.raises(Exception, match="immutable event"):
            i.connection.execute("UPDATE events SET body='{}'")
    finally:
        i.close()
    with pytest.raises(ValueError, match="ScopeChanged"):
        Installer(root, {**header, "bundle_sha256": "b" * 64})


def test_current_schema_matches_official_renderer_without_remote_apply(tmp_path, manifest):
    args = arguments(tmp_path, manifest)
    result = render(args)
    loaded, _ = load_bundle(args.output_directory, result["receipt_sha256"])
    assert type(loaded["schema_version"]) is int
    assert loaded["schema_version"] == SCHEMA_VERSION == 68
    assert loaded["actual_apply_performed"] is False


@pytest.mark.parametrize(
    "schema", [64, 65, 66, pytest.param(67, id="legacy-067"), 67.0, "67", True, None]
)
def test_noncurrent_or_untyped_schema_denied_without_rewriting_retained_bundle(
    tmp_path, manifest, schema
):
    args = arguments(tmp_path, manifest)
    render(args)
    root = tmp_path / "bundle"
    receipt = json.loads((root / "receipt.json").read_bytes())
    receipt["schema_version"] = schema
    raw = canonical(receipt)
    (root / "receipt.json").write_bytes(raw)
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}
    with pytest.raises(ValueError, match="BundleInvalid"):
        load_bundle(root, hashlib.sha256(raw).hexdigest())
    assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()} == before


def test_official_renderer_bundle_all_phase_bytes_pinned(tmp_path, manifest):
    args = arguments(tmp_path, manifest)
    args.namespace = "gpu-platform-pilot-release-test"
    args.release_version = "v0.579"
    args.observation_archive_store_id = str(uuid4())
    receipt = render(args)
    loaded, documents = load_bundle(args.output_directory, receipt["receipt_sha256"])
    assert list(documents) == list(PHASES) and loaded["actual_apply_performed"] is False
    path = tmp_path / "bundle" / "20-migrate.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="PhaseChanged"):
        load_bundle(args.output_directory, receipt["receipt_sha256"])


@pytest.mark.parametrize(
    "fault", ["cross-namespace", "RBAC", "duplicate", "path", "receipt", "json"]
)
def test_closed_scope_and_bundle_changes_reject_before_remote(tmp_path, manifest, fault):
    args = arguments(tmp_path, manifest)
    args.namespace = "gpu-platform-pilot-release-test"
    render(args)
    root = tmp_path / "bundle"
    if fault == "receipt":
        with pytest.raises(ValueError, match="BundleChanged"):
            load_bundle(root, "f" * 64)
        return
    r = json.loads((root / "receipt.json").read_bytes())
    phase = "15-identity.json"
    raw = (root / phase).read_bytes()
    value = json.loads(raw)
    if fault == "cross-namespace":
        value["items"][0]["metadata"]["namespace"] = "existing-pilot"
    elif fault == "RBAC":
        value["items"][0]["kind"] = "ClusterRole"
    elif fault == "duplicate":
        value["items"].append(copy.deepcopy(value["items"][0]))
    elif fault == "path":
        r["phases"]["../escape.json"] = r["phases"].pop(phase)
    else:
        raw = raw.replace(b'"items":', b'"kind":"List","items":', 1)
    raw = canonical(value) if fault != "json" else raw
    (root / phase).write_bytes(raw)
    r["phases"][phase] = (
        hashlib.sha256(raw).hexdigest() if fault != "path" else r["phases"].get(phase, "a" * 64)
    )
    (root / "receipt.json").write_bytes(canonical(r))
    with pytest.raises((ValueError, KeyError)):
        load_bundle(root, digest(r))


@pytest.mark.parametrize(
    "fault", ["false-authority", "extra-secret", "extra-container", "readOnly"]
)
def test_only_mount_false_omission_not_security_or_secret_loosening(fault):
    desired = {
        "kind": "Deployment",
        "spec": {
            "template": {
                "spec": {
                    "automountServiceAccountToken": False,
                    "containers": [
                        {
                            "name": "product",
                            "volumeMounts": [
                                {"name": "archive", "mountPath": "/archive", "readOnly": False}
                            ],
                        }
                    ],
                }
            }
        },
    }
    current = copy.deepcopy(desired)
    del current["spec"]["template"]["spec"]["containers"][0]["volumeMounts"][0]["readOnly"]
    assert accepted(current, desired)
    if fault == "false-authority":
        del current["spec"]["template"]["spec"]["automountServiceAccountToken"]
    elif fault == "extra-secret":
        desired = {"kind": "Secret", "data": {"key": "TEST-not-secret"}}
        current = {**desired, "data": {**desired["data"], "other": "TEST"}}
    elif fault == "extra-container":
        current["spec"]["template"]["spec"]["containers"].append({"name": "unexpected"})
    else:
        current["spec"]["template"]["spec"]["containers"][0]["volumeMounts"][0]["readOnly"] = True
    assert not accepted(current, desired)


def test_ordered_migrate_bootstrap_check_requires_original_terminal_jobs(tmp_path):
    root, namespace, remote, header = fixture(tmp_path)
    ns = namespace["metadata"]["name"]
    documents = {
        phase: [
            {
                "apiVersion": "v1",
                "kind": "ConfigMap",
                "metadata": {"name": phase, "namespace": ns},
                "data": {"value": "TEST"},
            }
        ]
        for phase in PHASES
    }
    documents["00-namespace"] = [namespace]
    for phase in ("20-migrate", "30-bootstrap", "40-check"):
        documents[phase] = [
            {
                "apiVersion": "batch/v1",
                "kind": "Job",
                "metadata": {"name": phase, "namespace": ns},
                "spec": {
                    "template": {
                        "spec": {"containers": [{"name": "product", "image": "TEST-pinned-image"}]}
                    }
                },
            }
        ]
    i = Installer(root, header)
    try:
        with pytest.raises(ValueError, match="PreviousPhaseIncomplete"):
            i.phase("50-runtime", documents, remote)
        for phase in PHASES:
            i.phase(phase, documents, remote)
            if phase in {"20-migrate", "30-bootstrap", "40-check"}:
                next_phase = PHASES[PHASES.index(phase) + 1]
                with pytest.raises(ValueError, match="PreviousJobNotSucceeded"):
                    i.phase(next_phase, documents, remote)
                job = remote.objects[tuple(object_key(documents[phase][0]))]
                job["status"] = {"succeeded": 1}
                with pytest.raises(ValueError, match="JobPodNotSucceeded"):
                    i.job_terminal(phase, documents, remote, "sha256:" + "b" * 64)
                result = i.job_terminal(phase, documents, remote, "sha256:" + "a" * 64)
                assert result["exit_code"] == 0 and result["GPU_or_accounting_authority"] is False
        assert remote.posts == len(PHASES)
    finally:
        i.close()


@pytest.mark.parametrize("fault", ["pending", "owner", "exit", "image", "spec"])
def test_original_job_pod_terminal_and_exact_image_spec_fail_closed(tmp_path, fault):
    root, namespace, remote, header = fixture(tmp_path)
    job = {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {"name": "gpu-platform-migrate", "namespace": namespace["metadata"]["name"]},
        "spec": {
            "template": {
                "spec": {"containers": [{"name": "product", "image": "TEST-pinned-image"}]}
            }
        },
    }
    i = Installer(root, header)
    try:
        i.create(job, remote)
        remote.objects[tuple(object_key(job))]["status"] = {"succeeded": 1}
        pod = remote.job_pods(object_key(job))[0]
        if fault == "pending":
            pod["status"]["phase"] = "Pending"
        elif fault == "owner":
            pod["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
        elif fault == "exit":
            pod["status"]["containerStatuses"][0]["state"]["terminated"]["exitCode"] = 1
        elif fault == "image":
            pod["status"]["containerStatuses"][0]["imageID"] = "sha256:" + "b" * 64
        else:
            pod["spec"]["containers"][0]["image"] = "TEST-substitute"
        remote.job_pods = lambda key: [pod]
        with pytest.raises(ValueError):
            i.job_terminal("20-migrate", {"20-migrate": [job]}, remote, "sha256:" + "a" * 64)
        assert not i.rows("JobTerminal", object_key(job)) and remote.posts == 1
    finally:
        i.close()


def test_kubectl_failure_retains_private_diagnostics_without_exposing_secret(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import scripts.install_release_pilot_bundle as module

    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    credential = root / "kubeconfig"
    credential.write_bytes(b"TEST-private-credential")
    credential.chmod(0o600)
    fd = os.open(credential, os.O_RDONLY)
    remote = Kubernetes.__new__(Kubernetes)
    remote.fd, remote.target, remote.diagnostics = fd, {"context": "TEST"}, root
    remote.identity = remote.credential_identity()
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda *a, **kw: SimpleNamespace(
            returncode=1, stdout=b"TEST private-secret body", stderr=b"TEST failure"
        ),
    )
    try:
        with pytest.raises(ValueError, match="FreshInstallKubectlRejected") as error:
            remote.call(["get", "TEST"])
        assert "private-secret" not in str(error.value)
        logs = list(root.glob("command-error-*.private.log"))
        assert len(logs) == 1 and logs[0].stat().st_mode & 0o777 == 0o600
        assert b"private-secret" in logs[0].read_bytes()
    finally:
        os.close(fd)
