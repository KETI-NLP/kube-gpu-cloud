import base64
import copy
import hashlib
import json
import stat
import subprocess
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment_config import RELEASE_PACKAGES

from scripts import update_release_pilot_runtime as runtime


def encoded(value):
    if not isinstance(value, bytes):
        value = value.encode()
    return base64.b64encode(value).decode()


def release_manifest(seed="a"):
    return json.dumps(
        {
            "contract": "gpu-platform-wheel-set/v1",
            "python_version": "3.12.14",
            "architecture": "x86_64",
            "packages": {name: seed * 64 for name in RELEASE_PACKAGES},
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()


def secret(current_release):
    manifest = release_manifest(current_release)
    import hashlib

    config = {
        "contract": "gpu-platform-pilot-deployment/v1",
        "schema_version": 61,
        "release": {
            "manifest_file": "/runtime/release.json",
            "manifest_sha256": hashlib.sha256(manifest).hexdigest(),
            "python_version": "3.12.14",
            "architecture": "x86_64",
        },
    }
    return {
        "apiVersion": "v1",
        "kind": "Secret",
        "type": "Opaque",
        "metadata": {
            "name": runtime.SECRET,
            "namespace": "pilot",
            "uid": str(uuid4()),
            "resourceVersion": "42",
        },
        "data": {
            "config.json": encoded(json.dumps(config)),
            "release.json": encoded(manifest),
            "db-ca.pem": encoded("db-ca"),
            "cursor.secret": encoded("cursor"),
            "oidc-ca.pem": encoded("oidc-ca"),
            "api-ca.pem": encoded("api-ca"),
            "api.crt": encoded("api-cert"),
            "api.key": encoded("api-key"),
            "serving-catalog.json": encoded("catalog"),
            "scope-provisioner.json": encoded("scope"),
            "worker.dsn": encoded("postgresql://worker-secret"),
        },
    }, manifest


def deployment(image="runtime:old", *, release=None, manifest_sha256=None):
    labels = {"app.kubernetes.io/component": "api"}
    annotations = {}
    if release:
        labels["gpu-platform.example/release"] = release
        annotations["gpu-platform.dev/release-manifest-sha256"] = manifest_sha256
    return {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {
            "name": "gpu-platform-api",
            "namespace": "pilot",
            "uid": str(uuid4()),
            "resourceVersion": "91",
            "labels": {"existing": "preserved"},
        },
        "spec": {
            "replicas": 1,
            "selector": {"matchLabels": {"app": "api"}},
            "template": {
                "metadata": {"labels": labels, "annotations": annotations},
                "spec": {
                    "initContainers": [{"name": "init", "image": image}],
                    "containers": [{"name": "api", "image": image}],
                },
            },
        },
    }


def test_secret_update_preserves_non_release_material_and_rerun_reconciles():
    current, old_manifest = secret("a")
    candidate = release_manifest("b")
    uid = current["metadata"]["uid"]
    import hashlib

    request, summary = runtime.prepare_secret(
        current,
        candidate,
        namespace="pilot",
        secret_uid=uid,
        expected_current_release_sha256=hashlib.sha256(old_manifest).hexdigest(),
    )
    assert summary["state"] == "original"
    assert summary["all_other_secret_values_preserved"] is True
    assert summary["database_and_route_inputs_preserved"] is True
    assert request["data"]["worker.dsn"] == current["data"]["worker.dsn"]
    assert json.loads(base64.b64decode(request["data"]["config.json"]))["schema_version"] == 67

    applied = {**current, "metadata": {**current["metadata"], "resourceVersion": "43"}}
    applied["data"] = request["data"]
    _, rerun = runtime.prepare_secret(
        applied,
        candidate,
        namespace="pilot",
        secret_uid=uid,
        expected_current_release_sha256=hashlib.sha256(old_manifest).hexdigest(),
    )
    assert rerun["state"] == "desired"
    # A release-only update of an already migrated066 pilot must not change its DB contract.
    config = json.loads(base64.b64decode(current["data"]["config.json"]))
    config["schema_version"] = 67
    current["data"]["config.json"] = encoded(json.dumps(config))
    request, summary = runtime.prepare_secret(
        current,
        candidate,
        namespace="pilot",
        secret_uid=uid,
        expected_current_release_sha256=hashlib.sha256(old_manifest).hexdigest(),
    )
    assert summary["state"] == "original"
    assert json.loads(base64.b64decode(request["data"]["config.json"]))["schema_version"] == 67


def test_secret_rejects_foreign_release_instead_of_overwriting_it():
    current, _ = secret("c")
    with pytest.raises(ValueError, match="PilotSecretReleaseDrift"):
        runtime.prepare_secret(
            current,
            release_manifest("b"),
            namespace="pilot",
            secret_uid=current["metadata"]["uid"],
            expected_current_release_sha256="d" * 64,
        )


@pytest.mark.parametrize("schema", [65, 66])
def test_predecessor_schema_requires_migration_without_database_work(schema):
    current, original = secret("a")
    config = json.loads(base64.b64decode(current["data"]["config.json"]))
    config["schema_version"] = schema
    current["data"]["config.json"] = encoded(json.dumps(config))
    before = copy.deepcopy(current)
    request, summary = runtime.prepare_secret(
        current,
        release_manifest("b"),
        namespace="pilot",
        secret_uid=current["metadata"]["uid"],
        expected_current_release_sha256=hashlib.sha256(original).hexdigest(),
    )
    assert current == before and summary["schema_upgrade_required"] is True
    assert summary["database_migration_performed"] is False
    assert summary["all_other_secret_values_preserved"] is True
    assert json.loads(base64.b64decode(request["data"]["config.json"]))["schema_version"] == 67
    assert runtime.non_release_material_sha256(request) == runtime.non_release_material_sha256(
        current
    )
    _, replay = runtime.prepare_secret(
        request,
        release_manifest("b"),
        namespace="pilot",
        secret_uid=current["metadata"]["uid"],
        expected_current_release_sha256=hashlib.sha256(original).hexdigest(),
    )
    assert replay["state"] == "desired"
    assert replay["schema_upgrade_required"] is False
    assert replay["database_migration_performed"] is False


@pytest.mark.parametrize("schema", [60, 68, "66", False])
def test_secret_rejects_unsupported_schema_without_mutating_input(schema):
    current, original = secret("a")
    config = json.loads(base64.b64decode(current["data"]["config.json"]))
    config["schema_version"] = schema
    current["data"]["config.json"] = encoded(json.dumps(config))
    before = copy.deepcopy(current)
    with pytest.raises(ValueError, match="PilotSecretChanged"):
        runtime.prepare_secret(
            current,
            release_manifest("b"),
            namespace="pilot",
            secret_uid=current["metadata"]["uid"],
            expected_current_release_sha256=hashlib.sha256(original).hexdigest(),
        )
    assert current == before


def test_deployment_cas_transition_and_response_loss_rerun():
    current = deployment()
    uid = current["metadata"]["uid"]
    kwargs = {
        "namespace": "pilot",
        "name": "gpu-platform-api",
        "deployment_uid": uid,
        "expected_current_image": "runtime:old",
        "desired_image": "runtime:new",
        "desired_image_id": "sha256:" + "a" * 64,
        "release": "v0.241",
        "manifest_sha256": "b" * 64,
    }
    request, summary = runtime.prepare_deployment(current, **kwargs)
    assert summary["state"] == "original"
    assert request["metadata"]["uid"] == uid
    assert request["metadata"]["resourceVersion"] == "91"
    assert request["spec"]["selector"] == current["spec"]["selector"]
    assert {row[2] for row in runtime._image_rows(request["spec"])} == {"runtime:new"}

    applied = {
        **current,
        "metadata": {**request["metadata"], "resourceVersion": "92"},
        "spec": request["spec"],
    }
    _, rerun = runtime.prepare_deployment(applied, **kwargs)
    assert rerun["state"] == "desired"


def test_paused_worker_resume_requires_explicit_intent_and_preserves_uid_cas():
    current = deployment()
    current["metadata"]["name"] = "gpu-platform-worker"
    current["spec"]["replicas"] = 0
    kwargs = dict(
        namespace="pilot",
        name="gpu-platform-worker",
        deployment_uid=current["metadata"]["uid"],
        expected_current_image="runtime:old",
        desired_image="runtime:new",
        desired_image_id="sha256:" + "a" * 64,
        release="v0.242",
        manifest_sha256="b" * 64,
    )
    with pytest.raises(ValueError, match="PilotDeploymentReplicasChanged"):
        runtime.prepare_deployment(current, **kwargs)
    request, _ = runtime.prepare_deployment(current, **kwargs, resume_paused_deployment=True)
    assert request["spec"]["replicas"] == 1
    assert request["metadata"]["uid"] == current["metadata"]["uid"]
    assert request["metadata"]["resourceVersion"] == current["metadata"]["resourceVersion"]


@pytest.mark.parametrize("name", runtime.DEPLOYMENTS)
def test_preserved_paused_image_update_and_replay_never_resumes(name):
    current = deployment()
    current["metadata"]["name"] = name
    current["spec"]["replicas"] = 0
    original = copy.deepcopy(current)
    kwargs = dict(
        namespace="pilot",
        name=name,
        deployment_uid=current["metadata"]["uid"],
        expected_current_image="runtime:old",
        desired_image="runtime:new",
        desired_image_id="sha256:" + "a" * 64,
        release="v0.829",
        manifest_sha256="b" * 64,
        preserve_paused_deployment=True,
    )
    request, summary = runtime.prepare_deployment(current, **kwargs)
    assert current == original and summary["state"] == "original"
    assert summary["preserved_paused"] and request["spec"]["replicas"] == 0
    assert request["metadata"]["resourceVersion"] == "91"
    assert request["metadata"]["uid"] == current["metadata"]["uid"]
    assert {row[2] for row in runtime._image_rows(request["spec"])} == {"runtime:new"}
    _, replay = runtime.prepare_deployment(request, **kwargs)
    assert replay["state"] == "desired" and replay["preserved_paused"]
    request["spec"]["replicas"] = 1
    with pytest.raises(ValueError, match="PilotDeploymentReplicasChanged"):
        runtime.prepare_deployment(request, **kwargs)


@pytest.mark.parametrize("replicas", [1, 2, False, None])
def test_preserve_paused_refuses_active_or_invalid_replica_state(replicas):
    value = deployment()
    value["spec"]["replicas"] = replicas
    with pytest.raises(ValueError, match="PilotDeploymentReplicasChanged"):
        runtime.prepare_deployment(
            value,
            namespace="pilot",
            name="gpu-platform-api",
            deployment_uid=value["metadata"]["uid"],
            expected_current_image="runtime:old",
            desired_image="runtime:new",
            desired_image_id="sha256:" + "a" * 64,
            release="v0.829",
            manifest_sha256="b" * 64,
            preserve_paused_deployment=True,
        )


@pytest.mark.parametrize("resume,preserve", [(True, True), (1, False), (False, 1)])
def test_prepare_rejects_conflicting_or_untyped_pause_intent(resume, preserve):
    value = deployment()
    with pytest.raises(ValueError, match="PilotDeploymentPauseIntentInvalid"):
        runtime.prepare_deployment(
            value,
            namespace="pilot",
            name="gpu-platform-api",
            deployment_uid=value["metadata"]["uid"],
            expected_current_image="runtime:old",
            desired_image="runtime:new",
            desired_image_id="sha256:" + "a" * 64,
            release="v0.829",
            manifest_sha256="b" * 64,
            resume_paused_deployment=resume,
            preserve_paused_deployment=preserve,
        )


@pytest.mark.parametrize(
    "image,release,digest",
    [
        ("runtime:foreign", None, None),
        ("runtime:old", "v0.241", "b" * 64),
        ("runtime:new", "v0.241", "c" * 64),
    ],
)
def test_deployment_rejects_foreign_or_mixed_state(image, release, digest):
    current = deployment(image, release=release, manifest_sha256=digest)
    with pytest.raises(ValueError, match="PilotDeploymentImageDrift"):
        runtime.prepare_deployment(
            current,
            namespace="pilot",
            name="gpu-platform-api",
            deployment_uid=current["metadata"]["uid"],
            expected_current_image="runtime:old",
            desired_image="runtime:new",
            desired_image_id="sha256:" + "a" * 64,
            release="v0.241",
            manifest_sha256="b" * 64,
        )


def test_receipt_write_handles_short_writes_and_refuses_reuse(tmp_path, monkeypatch):
    path = Path("/tmp") / f"runtime-receipt-{uuid4()}.json"
    real_write = runtime.os.write

    def short_write(descriptor, value):
        return real_write(descriptor, value[:7])

    monkeypatch.setattr(runtime.os, "write", short_write)
    runtime._write_receipt(path, {"contract": "test", "value": "x" * 100})
    assert json.loads(path.read_text())["value"] == "x" * 100
    with pytest.raises(FileExistsError):
        runtime._write_receipt(path, {"contract": "replacement"})
    path.unlink()


def test_receipt_private_parent_is_filesystem_independent_and_fsyncs_directory(
    tmp_path, monkeypatch
):
    directory = tmp_path / "durable"
    directory.mkdir(mode=0o700)
    path = directory / "receipt.json"
    kinds = []
    fsync = runtime.os.fsync

    def synced(descriptor):
        kinds.append(stat.S_IFMT(runtime.os.fstat(descriptor).st_mode))
        return fsync(descriptor)

    monkeypatch.setattr(runtime.os, "fsync", synced)
    runtime._write_receipt(path, {"contract": "test-durable"})
    assert json.loads(path.read_bytes()) == {"contract": "test-durable"}
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert kinds == [stat.S_IFREG, stat.S_IFDIR]


@pytest.mark.parametrize("mode", [0o750, 0o755, 0o777])
def test_receipt_nonprivate_parent_is_rejected_before_any_cluster_io(tmp_path, monkeypatch, mode):
    args, state, _ = rollout_fixture(tmp_path, monkeypatch)
    directory = tmp_path / "exposed"
    directory.mkdir(mode=mode)
    directory.chmod(mode)
    args.receipt_output = str(directory / "receipt.json")

    def forbidden(*_, **__):
        pytest.fail("invalid receipt destination must not contact Kubernetes")

    with pytest.raises(ValueError, match="PilotReceiptPathInvalid"):
        runtime.run(args, runner=forbidden)
    assert not state.writes and not Path(args.receipt_output).exists()


@pytest.mark.parametrize("fault", ["relative", "dotdot", "link-parent", "link-ancestor", "owner"])
def test_receipt_path_substitution_is_closed_without_descriptor_leaks(tmp_path, monkeypatch, fault):
    directory = tmp_path / "private"
    directory.mkdir(mode=0o700)
    path = directory / "receipt.json"
    if fault == "relative":
        path = Path("relative-receipt.json")
    elif fault == "dotdot":
        path = directory / ".." / "receipt.json"
    elif fault == "link-parent":
        alias = tmp_path / "alias"
        alias.symlink_to(directory, target_is_directory=True)
        path = alias / "receipt.json"
    elif fault == "link-ancestor":
        alias = tmp_path / "alias"
        alias.symlink_to(tmp_path, target_is_directory=True)
        path = alias / "private" / "receipt.json"
    else:
        uid = runtime.os.geteuid()
        monkeypatch.setattr(runtime.os, "geteuid", lambda: uid + 1)
    before = set(runtime.os.listdir("/proc/self/fd"))
    with pytest.raises((ValueError, OSError)):
        runtime._write_receipt(path, {"TEST": True})
    assert set(runtime.os.listdir("/proc/self/fd")) == before
    assert not (directory / "receipt.json").exists()


@pytest.mark.parametrize("kind", ["file", "symlink", "hardlink"])
def test_receipt_never_overwrites_existing_file_or_links(tmp_path, kind):
    original = tmp_path / "original.json"
    original.write_bytes(b"original-receipt")
    path = tmp_path / "receipt.json"
    if kind == "file":
        path.write_bytes(original.read_bytes())
    elif kind == "symlink":
        path.symlink_to(original)
    else:
        runtime.os.link(original, path)
    with pytest.raises(FileExistsError):
        runtime._write_receipt(path, {"TEST": True})
    assert original.read_bytes() == path.read_bytes() == b"original-receipt"


def test_receipt_directory_replacement_is_rejected_before_file_create(tmp_path, monkeypatch):
    directory = tmp_path / "private"
    directory.mkdir(mode=0o700)
    moved = tmp_path / "original-directory"
    real_open = runtime.os.open

    def opened(path, flags, *args, **kwargs):
        descriptor = real_open(path, flags, *args, **kwargs)
        if Path(path) == directory and flags & runtime.os.O_DIRECTORY:
            directory.rename(moved)
            directory.mkdir(mode=0o700)
        return descriptor

    monkeypatch.setattr(runtime.os, "open", opened)
    before = set(runtime.os.listdir("/proc/self/fd"))
    with pytest.raises(ValueError, match="PilotReceiptPathInvalid"):
        runtime._write_receipt(directory / "receipt.json", {"TEST": True})
    assert not list(moved.iterdir()) and not list(directory.iterdir())
    assert set(runtime.os.listdir("/proc/self/fd")) == before


def test_receipt_write_failure_keeps_partial_file_and_closes_owned_descriptors(
    tmp_path, monkeypatch
):
    before = set(runtime.os.listdir("/proc/self/fd"))
    monkeypatch.setattr(runtime.os, "write", lambda *_: 0)
    path = tmp_path / "receipt.json"
    with pytest.raises(ValueError, match="PilotReceiptWriteFailed"):
        runtime._write_receipt(path, {"TEST": True})
    assert path.read_bytes() == b"" and stat.S_IMODE(path.stat().st_mode) == 0o600
    assert set(runtime.os.listdir("/proc/self/fd")) == before


def test_deployment_pin_parser_requires_exact_four_unique_pins():
    values = [f"{name}={uuid4()}" for name in runtime.DEPLOYMENTS]
    assert set(runtime._deployment_map(values)) == set(runtime.DEPLOYMENTS)
    with pytest.raises(ValueError, match="PilotDeploymentPinInvalid"):
        runtime._deployment_map(values[:-1])


def rollout_fixture(tmp_path, monkeypatch):
    kubeconfig = tmp_path / "kubeconfig"
    kubeconfig.write_text("private-test-input")
    kubeconfig.chmod(0o600)
    manifest = tmp_path / "release.json"
    manifest.write_bytes(release_manifest("b"))
    manifest.chmod(0o600)
    current_secret, old_manifest = secret("a")
    objects = {
        "/api/v1/namespaces/kube-system": {"metadata": {"uid": str(uuid4())}},
        "/api/v1/namespaces/pilot": {"metadata": {"uid": str(uuid4())}},
        "/api/v1/nodes/node": {
            "metadata": {"uid": str(uuid4())},
            "status": {
                "nodeInfo": {"bootID": str(uuid4())},
                "conditions": [{"type": "Ready", "status": "True"}],
            },
        },
        f"/api/v1/namespaces/pilot/secrets/{runtime.SECRET}": current_secret,
    }
    pins = []
    for name in runtime.DEPLOYMENTS:
        value = deployment()
        value["metadata"]["name"] = name
        pins.append(f"{name}={value['metadata']['uid']}")
        objects[f"/apis/apps/v1/namespaces/pilot/deployments/{name}"] = value
    args = SimpleNamespace(
        kubeconfig=str(kubeconfig),
        context="local",
        expected_subject="owner",
        cluster_uid=objects["/api/v1/namespaces/kube-system"]["metadata"]["uid"],
        namespace="pilot",
        namespace_uid=objects["/api/v1/namespaces/pilot"]["metadata"]["uid"],
        node="node",
        node_uid=objects["/api/v1/nodes/node"]["metadata"]["uid"],
        node_boot_id=objects["/api/v1/nodes/node"]["status"]["nodeInfo"]["bootID"],
        secret_uid=current_secret["metadata"]["uid"],
        deployment=pins,
        release="v0.242",
        release_manifest=str(manifest),
        expected_current_release_sha256=hashlib.sha256(old_manifest).hexdigest(),
        expected_current_image="runtime:old",
        desired_image="runtime:new",
        desired_image_id="sha256:" + "a" * 64,
        poll_attempts=1,
        poll_interval=0,
        receipt_output=str(tmp_path / "receipt.json"),
        dry_run=False,
    )
    state = SimpleNamespace(
        objects=objects, writes=[], lose_response=False, subject="owner", post_write=None
    )

    def runner(command, *, input=None, **kwargs):
        if "whoami" in command:
            value = {"status": {"userInfo": {"username": state.subject}}}
        elif "--raw" in command:
            value = copy.deepcopy(objects[command[-1]])
        else:
            assert "replace" in command
            body = json.loads(input)
            meta = body["metadata"]
            kind = body["kind"]
            path = (
                f"/api/v1/namespaces/pilot/secrets/{meta['name']}"
                if kind == "Secret"
                else f"/apis/apps/v1/namespaces/pilot/deployments/{meta['name']}"
            )
            assert meta["resourceVersion"] == objects[path]["metadata"]["resourceVersion"]
            if "--dry-run=server" not in command:
                objects[path] = copy.deepcopy(body)
                objects[path]["metadata"]["resourceVersion"] = str(int(meta["resourceVersion"]) + 1)
                state.writes.append(kind)
                if state.post_write:
                    state.post_write()
                if state.lose_response:
                    state.lose_response = False
                    raise subprocess.TimeoutExpired(command, 20)
            prefix = "secret" if kind == "Secret" else "deployment.apps"
            return SimpleNamespace(returncode=0, stdout=f"{prefix}/{meta['name']}\n".encode())
        return SimpleNamespace(returncode=0, stdout=json.dumps(value).encode())

    monkeypatch.setattr(runtime, "_ready_evidence", lambda *a, **kw: {"fixture_only": True})
    return args, state, runner


@pytest.mark.parametrize(
    "preserve,resume",
    [
        (["foreign"], []),
        (["gpu-platform-worker"] * 2, []),
        (["gpu-platform-worker"], ["gpu-platform-worker"]),
        ("gpu-platform-worker", []),
        ([None], []),
    ],
)
def test_invalid_pause_intent_refused_before_cluster_io(tmp_path, monkeypatch, preserve, resume):
    args, state, _ = rollout_fixture(tmp_path, monkeypatch)
    args.preserve_paused_deployment, args.resume_deployment = preserve, resume

    def forbidden(*a, **kw):
        pytest.fail("invalid explicit pause intent must not contact the cluster")

    with pytest.raises(ValueError, match="PilotDeploymentPauseIntentInvalid"):
        runtime.run(args, runner=forbidden)
    assert not state.writes


def test_rollout_private_receipt_directory_survives_replay_without_duplicate_writes(
    tmp_path, monkeypatch
):
    args, state, runner = rollout_fixture(tmp_path, monkeypatch)
    directory = tmp_path / "durable-output"
    directory.mkdir(mode=0o700)
    args.receipt_output = str(directory / "first.json")
    assert runtime.run(args, runner=runner)["accepted"]
    first = json.loads(Path(args.receipt_output).read_bytes())
    args.receipt_output = str(directory / "replay.json")
    assert runtime.run(args, runner=runner)["accepted"]
    replay = json.loads(Path(args.receipt_output).read_bytes())
    assert first["image_id"] == replay["image_id"] == args.desired_image_id
    assert (
        first["secret_non_release_material_sha256"] == replay["secret_non_release_material_sha256"]
    )
    assert state.writes == ["Secret"] + ["Deployment"] * 4
    assert all(stat.S_IMODE(path.stat().st_mode) == 0o600 for path in directory.iterdir())


def paused_rollout_fixture(tmp_path, monkeypatch):
    args, state, runner = rollout_fixture(tmp_path, monkeypatch)
    name = "gpu-platform-user-serving-worker"
    path = f"/apis/apps/v1/namespaces/pilot/deployments/{name}"
    dep = state.objects[path]
    dep["spec"]["replicas"] = 0
    dep["metadata"]["generation"] = 1
    args.preserve_paused_deployment = [name]
    selector = runtime.urllib.parse.quote(
        "app.kubernetes.io/component=user-serving-worker", safe=""
    )
    pods_path = f"/api/v1/namespaces/pilot/pods?labelSelector={selector}"
    state.objects[pods_path] = {"items": []}
    original_runner = runner

    def observed(command, **kw):
        if "--raw" in command and command[-1] == path:
            current = state.objects[path]
            current["metadata"].setdefault("generation", 2)
            current["status"] = {"observedGeneration": current["metadata"]["generation"]}
        return original_runner(command, **kw)

    return args, state, observed, path, pods_path


@pytest.mark.parametrize("dry_run", [True, False])
def test_rollout_preserves_stopped_worker_and_reports_only_three_running_images(
    tmp_path,
    monkeypatch,
    dry_run,
):
    args, state, runner, path, _ = paused_rollout_fixture(tmp_path, monkeypatch)
    args.dry_run = dry_run
    result = runtime.run(args, runner=runner)
    assert state.objects[path]["spec"]["replicas"] == 0
    if dry_run:
        assert not state.writes
        assert [row for row in result["deployments"] if row.get("preserved_paused")]
        return
    assert result["deployments_ready"] == 3 and result["deployments_preserved_paused"] == 1
    receipt = json.loads(Path(args.receipt_output).read_bytes())
    paused = [row for row in receipt["deployments"] if row.get("preserved_paused")]
    assert len(paused) == 1 and paused[0]["replicas"] == 0
    assert not paused[0]["running_image_id_verified"]
    assert not paused[0]["physical_or_settlement_authority"]
    assert "image_id" not in paused[0]
    args.receipt_output = str(tmp_path / "paused-replay.json")
    assert runtime.run(args, runner=runner)["deployments_ready"] == 3
    assert state.writes == ["Secret"] + ["Deployment"] * 4


def test_preserved_pause_response_loss_reconciles_without_duplicate_replace(tmp_path, monkeypatch):
    args, state, runner, path, _ = paused_rollout_fixture(tmp_path, monkeypatch)

    def lose_after_worker_write():
        if (
            state.objects[path]["spec"]["template"]["spec"]["containers"][0]["image"]
            == "runtime:new"
        ):
            state.lose_response = True

    state.post_write = lose_after_worker_write
    with pytest.raises(ValueError, match="PilotReplaceOutcomeUnknown"):
        runtime.run(args, runner=runner)
    assert state.objects[path]["spec"]["replicas"] == 0
    assert not Path(args.receipt_output).exists()
    state.post_write = None
    assert runtime.run(args, runner=runner)["deployments_preserved_paused"] == 1
    assert state.writes == ["Secret"] + ["Deployment"] * 4


def test_preserved_pause_concurrent_resume_after_secret_refuses_worker_cas(tmp_path, monkeypatch):
    args, state, runner, path, _ = paused_rollout_fixture(tmp_path, monkeypatch)

    def resume():
        state.objects[path]["spec"]["replicas"] = 1
        state.objects[path]["metadata"]["resourceVersion"] = "concurrent-resume"

    state.post_write = resume
    with pytest.raises(AssertionError):  # API CAS fails; no worker overwrite or receipt.
        runtime.run(args, runner=runner)
    assert state.objects[path]["spec"]["replicas"] == 1
    assert not Path(args.receipt_output).exists()


@pytest.mark.parametrize(
    "drift", ["pods", "terminating", "status", "generation", "continue", "missing", "spec", "after"]
)
def test_paused_evidence_rejects_live_incomplete_or_concurrent_state(monkeypatch, drift):
    dep = deployment("runtime:new", release="v0.829", manifest_sha256="b" * 64)
    dep["spec"]["replicas"] = 0
    dep["metadata"]["generation"] = 2
    dep["status"] = {"observedGeneration": 2}
    pin = runtime._digest(dep["spec"])
    listing = {"items": []}
    if drift in {"pods", "terminating"}:
        listing["items"] = [
            {"metadata": {"deletionTimestamp": "TEST"} if drift == "terminating" else {}}
        ]
    elif drift == "status":
        dep["status"]["replicas"] = 1
    elif drift == "generation":
        dep["status"]["observedGeneration"] = 1
    elif drift == "continue":
        listing["metadata"] = {"continue": "more"}
    elif drift == "missing":
        listing = {}
    elif drift == "spec":
        dep["spec"]["template"]["spec"]["containers"][0]["command"] = ["foreign"]
    after = copy.deepcopy(dep)
    if drift == "after":
        after["spec"]["replicas"] = 1
    rows = iter([dep, listing, after])
    monkeypatch.setattr(runtime, "object_get", lambda *a, **kw: next(rows))
    kwargs = dict(runner=None, expected_spec_sha256=pin)

    def invoke():
        return runtime._paused_evidence(
            [],
            "pilot",
            "gpu-platform-api",
            dep["metadata"]["uid"],
            "runtime:new",
            "sha256:" + "a" * 64,
            "v0.829",
            "b" * 64,
            **kwargs,
        )

    if drift in {"continue", "missing", "spec", "after"}:
        with pytest.raises(
            ValueError,
            match="Pilot(PausedPodListIncomplete|DeploymentSpecDrift|PausedDeploymentChanged)",
        ):
            invoke()
    else:
        assert invoke() is None


@pytest.mark.parametrize(
    "release",
    [
        "v0.242",
        "v0.248",
        "v0.254",
        "v0.259",
        "v0.350",
        "v0.435",
        "v0.455",
        "v0.512",
        "v0.523",
        "v0.576",
        "v0.586",
        "v0.616",
        "v0.657",
        "v0.675",
        "v0.680",
        "v0.684",
        "v0.690",
        "v0.712",
        "v0.718",
        "v0.732",
        "v0.829",
    ],
)
def test_rollout_response_loss_restarts_without_replacing_applied_secret(
    tmp_path, monkeypatch, release
):
    args, state, runner = rollout_fixture(tmp_path, monkeypatch)
    args.release = release
    state.lose_response = True
    with pytest.raises(ValueError, match="PilotReplaceOutcomeUnknown"):
        runtime.run(args, runner=runner)
    assert state.writes == ["Secret"]
    assert not Path(args.receipt_output).exists()
    assert runtime.run(args, runner=runner)["deployments_ready"] == 4
    assert state.writes == ["Secret"] + ["Deployment"] * 4
    args.receipt_output = str(tmp_path / "rerun.json")
    assert runtime.run(args, runner=runner)["accepted"] is True
    assert len(state.writes) == 5


def test_unreviewed_release_rejected_before_cluster_or_secret_mutation(tmp_path, monkeypatch):
    args, state, _ = rollout_fixture(tmp_path, monkeypatch)
    args.release = "v0.577"

    def no_network(*a, **kw):
        raise AssertionError("unreviewed input must not contact cluster")

    with pytest.raises(ValueError, match="PilotRolloutInputInvalid"):
        runtime.run(args, runner=no_network)
    assert not state.writes and not Path(args.receipt_output).exists()


@pytest.mark.parametrize("dry_run", [True, False])
@pytest.mark.parametrize(
    "release",
    [
        "v0.248",
        "v0.254",
        "v0.259",
        "v0.350",
        "v0.435",
        "v0.455",
        "v0.512",
        "v0.523",
        "v0.576",
        "v0.586",
        "v0.616",
        "v0.657",
        "v0.675",
        "v0.680",
        "v0.684",
        "v0.690",
        "v0.712",
        "v0.718",
        "v0.732",
        "v0.829",
    ],
)
def test_same_schema_release_preserves_archive_and_all_non_release_material(
    tmp_path, monkeypatch, dry_run, release
):
    args, state, runner = rollout_fixture(tmp_path, monkeypatch)
    args.release = release
    args.dry_run = dry_run
    secret_path = f"/api/v1/namespaces/pilot/secrets/{runtime.SECRET}"
    current = state.objects[secret_path]
    config = json.loads(base64.b64decode(current["data"]["config.json"]))
    config["schema_version"] = 67
    config["observation_archive"] = {
        "root": "/runtime/observation-archive",
        "store_id": str(uuid4()),
    }
    current["data"]["config.json"] = encoded(json.dumps(config))
    original = copy.deepcopy(current)
    original_material = runtime._private_non_release_material(original)
    original_specs = {
        path: copy.deepcopy(value["spec"])
        for path, value in state.objects.items()
        if path.startswith("/apis/apps/v1/")
    }
    result = runtime.run(args, runner=runner)
    assert runtime._private_non_release_material(state.objects[secret_path]) == original_material
    if dry_run:
        assert result["cluster_mutation_performed"] is False
        assert state.writes == []
        assert state.objects[secret_path] == original
        assert not Path(args.receipt_output).exists()
        for path, spec in original_specs.items():
            assert state.objects[path]["spec"] == spec
    else:
        assert result["accepted"] is True
        receipt = json.loads(Path(args.receipt_output).read_bytes())
        assert receipt["secret_non_release_material_sha256"] == (
            runtime.non_release_material_sha256(original)
        )
        assert all(value not in json.dumps(receipt) for value in original["data"].values())
        assert state.writes == ["Secret"] + ["Deployment"] * 4
        after = json.loads(base64.b64decode(state.objects[secret_path]["data"]["config.json"]))
        assert after["schema_version"] == 67
        assert after["observation_archive"] == config["observation_archive"]
        args.receipt_output = str(tmp_path / "same-schema-rerun.json")
        assert runtime.run(args, runner=runner)["accepted"] is True
        assert len(state.writes) == 5


@pytest.mark.parametrize(
    "release",
    [
        "v0.247",
        "v0.249",
        "v0.255",
        "v0.257",
        "v0.258",
        "v9.999",
        "v0.248\n",
        "v0.254\n",
        "v0.259\n",
        "v0.350\n",
        "v0.349",
        "v0.351",
        "v0.454",
        "v0.456",
        "v0.455\n",
        "v0.511",
        "v0.513",
        "v0.512\n",
        "v0.522",
        "v0.524",
        "v0.523\n",
        "v0.585",
        "v0.587",
        "v0.586\n",
        "v0.615",
        "v0.617",
        "v0.616\n",
        "v0.656",
        "v0.658",
        "v0.657\n",
        "v0.674",
        "v0.676",
        "v0.675\n",
        "v0.679",
        "v0.681",
        "v0.680\n",
        "v0.683",
        "v0.685",
        "v0.684\n",
        "v0.689",
        "v0.691",
        "v0.690\n",
        "v0.696",
        "v0.697",
        "v0.698",
        "v0.697\n",
        "v0.711",
        "v0.713",
        "v0.712\n",
        "v0.717",
        "v0.719",
        "v0.718\n",
        "v0.731",
        "v0.733",
        "v0.732\n",
        "v0.828",
        "v0.830",
        "v0.829\n",
    ],
)
def test_unreviewed_release_refuses_before_external_io(tmp_path, monkeypatch, release):
    args, state, _runner = rollout_fixture(tmp_path, monkeypatch)
    args.release = release

    def forbidden(*_args, **_kwargs):
        pytest.fail("unreviewed release must not contact the cluster")

    with pytest.raises(ValueError, match="PilotRolloutInputInvalid"):
        runtime.run(args, runner=forbidden)
    assert state.writes == []
    assert not Path(args.receipt_output).exists()


@pytest.mark.parametrize("key", ["worker.dsn", "cursor.secret", "api.key", "oidc-ca.pem"])
def test_public_non_release_digest_never_returns_private_material(key):
    current, _manifest = secret("a")
    original = copy.deepcopy(current)
    digest = runtime.non_release_material_sha256(current)
    assert isinstance(digest, str) and len(digest) == 64
    assert all(character in "0123456789abcdef" for character in digest)
    assert current == original
    assert digest == runtime._digest(runtime._private_non_release_material(current))
    assert all(value not in digest for value in current["data"].values())
    changed = copy.deepcopy(current)
    changed["data"][key] = encoded("synthetic-replacement-private-value")
    assert runtime.non_release_material_sha256(changed) != digest


@pytest.mark.parametrize(
    "release",
    [
        "v0.242",
        "v0.248",
        "v0.254",
        "v0.259",
        "v0.350",
        "v0.455",
        "v0.512",
        "v0.523",
        "v0.586",
        "v0.616",
        "v0.657",
        "v0.675",
        "v0.680",
        "v0.684",
        "v0.690",
        "v0.712",
        "v0.718",
        "v0.732",
        "v0.829",
    ],
)
def test_rollout_prevalidates_foreign_last_target_before_any_write(tmp_path, monkeypatch, release):
    args, state, runner = rollout_fixture(tmp_path, monkeypatch)
    args.release = release
    name = list(runtime.DEPLOYMENTS)[-1]
    state.objects[f"/apis/apps/v1/namespaces/pilot/deployments/{name}"]["spec"]["template"]["spec"][
        "containers"
    ][0]["image"] = "foreign"
    with pytest.raises(ValueError, match="PilotDeploymentImageDrift"):
        runtime.run(args, runner=runner)
    assert state.writes == []


@pytest.mark.parametrize("drift", ["subject", "boot", "namespace"])
@pytest.mark.parametrize(
    "release",
    [
        "v0.242",
        "v0.248",
        "v0.254",
        "v0.259",
        "v0.350",
        "v0.455",
        "v0.512",
        "v0.523",
        "v0.586",
        "v0.616",
        "v0.657",
        "v0.675",
        "v0.680",
        "v0.684",
        "v0.690",
        "v0.712",
        "v0.718",
        "v0.732",
        "v0.829",
    ],
)
def test_rollout_rechecks_authority_and_target_between_writes(
    tmp_path, monkeypatch, drift, release
):
    args, state, runner = rollout_fixture(tmp_path, monkeypatch)
    args.release = release

    def change():
        if drift == "subject":
            state.subject = "replacement-owner"
        elif drift == "boot":
            state.objects["/api/v1/nodes/node"]["status"]["nodeInfo"]["bootID"] = str(uuid4())
        else:
            state.objects["/api/v1/namespaces/pilot"]["metadata"]["uid"] = str(uuid4())

    state.post_write = change
    with pytest.raises(ValueError, match="Pilot(Subject|RolloutNode|RolloutTarget)Changed"):
        runtime.run(args, runner=runner)
    assert state.writes == ["Secret"]
    assert not Path(args.receipt_output).exists()


def test_rollout_final_receipt_rejects_concurrent_non_release_secret_change(tmp_path, monkeypatch):
    args, state, runner = rollout_fixture(tmp_path, monkeypatch)

    def change():
        if len(state.writes) == 5:
            state.objects[f"/api/v1/namespaces/pilot/secrets/{runtime.SECRET}"]["data"][
                "worker.dsn"
            ] = encoded("foreign-private-dsn")

    state.post_write = change
    with pytest.raises(ValueError, match="PilotSecretAfterRolloutChanged"):
        runtime.run(args, runner=runner)
    assert not Path(args.receipt_output).exists()


@pytest.mark.parametrize("missing", ["init", "sidecar", None])
@pytest.mark.parametrize("recovery", [False, True])
def test_ready_evidence_requires_complete_controller_and_container_statuses(
    monkeypatch, missing, recovery
):
    dep = deployment("runtime:new", release="v0.242", manifest_sha256="b" * 64)
    uid = dep["metadata"]["uid"]
    dep["metadata"]["generation"] = 2
    dep["status"] = {
        "observedGeneration": 2,
        "updatedReplicas": 1,
        "readyReplicas": 1,
        "availableReplicas": 1,
    }
    dep["spec"]["template"]["spec"]["containers"].append(
        {"name": "sidecar", "image": "runtime:new"}
    )
    rs_uid = str(uuid4())
    rs = {
        "metadata": {
            "uid": rs_uid,
            "ownerReferences": [
                {
                    "apiVersion": "apps/v1",
                    "kind": "Deployment",
                    "controller": True,
                    "name": "gpu-platform-api",
                    "uid": uid,
                }
            ],
        }
    }
    pod = {
        "metadata": {
            "uid": str(uuid4()),
            "ownerReferences": [
                {
                    "apiVersion": "apps/v1",
                    "kind": "ReplicaSet",
                    "controller": True,
                    "name": "rs",
                    "uid": rs_uid,
                }
            ],
        },
        "spec": {**dep["spec"]["template"]["spec"], "nodeName": "node"},
        "status": {
            "phase": "Running",
            "containerStatuses": [
                {"name": name, "ready": True, "restartCount": 0, "imageID": "sha256:" + "a" * 64}
                for name in ("api", "sidecar")
            ],
            "initContainerStatuses": [
                {
                    "name": "init",
                    "restartCount": 0,
                    "imageID": "sha256:" + "a" * 64,
                    "state": {"terminated": {"exitCode": 0}},
                }
            ],
        },
    }
    if missing == "init":
        pod["status"]["initContainerStatuses"] = []
    elif missing == "sidecar":
        pod["status"]["containerStatuses"].pop()
    options = {}
    if recovery:
        for row in pod["status"]["containerStatuses"]:
            row.update(restartCount=2, containerID="TEST-" + row["name"], state={"running": {}})
        options["restart_counts"] = {
            "containers": {"api": 2, "sidecar": 2},
            "initContainers": {"init": 0},
        }
    values = iter([dep, {"items": [pod]}, rs])
    monkeypatch.setattr(runtime, "object_get", lambda *a, **kw: next(values))
    result = runtime._ready_evidence(
        [],
        "pilot",
        "gpu-platform-api",
        uid,
        "runtime:new",
        "sha256:" + "a" * 64,
        "v0.242",
        "b" * 64,
        "node",
        runner=None,
        **options,
    )
    assert (result is not None) == (missing is None)
    if recovery and missing is None:
        values = iter([dep, {"items": [pod]}, rs])
        monkeypatch.setattr(runtime, "object_get", lambda *a, **kw: next(values))
        assert (
            runtime._ready_evidence(
                [],
                "pilot",
                "gpu-platform-api",
                uid,
                "runtime:new",
                "sha256:" + "a" * 64,
                "v0.242",
                "b" * 64,
                "node",
                runner=None,
            )
            is None
        )
    if missing is None:
        expected = runtime._digest(dep["spec"])
        dep["spec"]["template"]["spec"]["containers"][0]["command"] = ["foreign-command"]
        values = iter([dep, {"items": [pod]}, rs])
        monkeypatch.setattr(runtime, "object_get", lambda *a, **kw: next(values))
        with pytest.raises(ValueError, match="PilotDeploymentSpecDrift"):
            runtime._ready_evidence(
                [],
                "pilot",
                "gpu-platform-api",
                uid,
                "runtime:new",
                "sha256:" + "a" * 64,
                "v0.242",
                "b" * 64,
                "node",
                runner=None,
                expected_spec_sha256=expected,
                **options,
            )
