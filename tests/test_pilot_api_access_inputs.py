"""Synthetic private supply tests; never cluster registration or LWS authority."""

import base64
import copy
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from test_pilot_runtime_database_projection_rollout import options, original
from test_release_pilot_kubernetes_bundle import arguments, load
from test_release_pilot_kubernetes_bundle import manifest as source_manifest

from scripts import pilot_api_access_inputs as inputs
from scripts import prepare_pilot_access_bundle as staging
from scripts import release_pilot_kubernetes_bundle as bundle
from scripts import update_release_pilot_runtime as runtime
from scripts.install_release_pilot_bundle import load_bundle


def private(path, value):
    path.write_bytes(value if isinstance(value, bytes) else json.dumps(value).encode())
    path.chmod(0o600)
    return path


@pytest.fixture
def prepared(tmp_path):
    manifest = source_manifest.__wrapped__(tmp_path)
    receipt = bundle.render(arguments(tmp_path, manifest))
    root = tmp_path / "bundle"
    digest = hashlib.sha256((root / "receipt.json").read_bytes()).hexdigest()
    issuer = dict(issuer_id=str(uuid4()), epoch=str(uuid4()), key_file=str(tmp_path / "key"))
    private(tmp_path / "key", b"c" * 32)
    private(tmp_path / "issuer.json", issuer)
    reader = dict(
        id=str(uuid4()),
        epoch=str(uuid4()),
        agent_id=str(uuid4()),
        source_id=str(uuid4()),
        cluster_uid=receipt["cluster_uid"],
        namespace="gpu-platform-dev-p-fixture",
        namespace_uid=str(uuid4()),
        server="https://127.0.0.1:6443",
        ca_sha256=hashlib.sha256(manifest.with_name("cluster-ca.pem").read_bytes()).hexdigest(),
        service_account_uid=str(uuid4()),
        ca_file=str(manifest.with_name("cluster-ca.pem")),
        token_file=str(tmp_path / "reader.token"),
        contract="restricted-reader-v1",
    )
    private(tmp_path / "reader.token", b"TEST-reader-credential-not-real")
    private(tmp_path / "reader.json", reader)
    spec = dict(
        cluster_issuer=str(tmp_path / "issuer.json"), reader_provider=str(tmp_path / "reader.json")
    )
    path = private(tmp_path / "inputs.json", spec)
    return root, digest, path, issuer, reader


def source_hashes(root):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}


def secret(root):
    return load(root / "20-migrate.json")["items"][0]["data"]


def test_current_schema_is_preserved_through_attachment_and_official_loader(prepared, tmp_path):
    root, original_sha, path, _, _ = prepared
    before = source_hashes(root)
    output = tmp_path / "current-schema"
    result = staging.attach(root, original_sha, path, output)
    receipt, _ = load_bundle(output, result["receipt_sha256"])
    config = json.loads(base64.b64decode(secret(output)["config.json"]))
    assert type(config["schema_version"]) is int
    assert config["schema_version"] == receipt["schema_version"] == bundle.SCHEMA_VERSION == 68
    assert source_hashes(root) == before and not result["actual_apply_or_activation"]


@pytest.mark.parametrize(
    "schema", [64, 65, 66, pytest.param(67, id="legacy-067"), 67.0, "67", True, None]
)
def test_resealed_bundle_with_noncurrent_config_schema_preserves_original_and_denies_output(
    prepared, tmp_path, schema
):
    root, _, path, _, _ = prepared
    phase = "20-migrate.json"
    document = load(root / phase)
    data = document["items"][0]["data"]
    config = json.loads(base64.b64decode(data["config.json"]))
    config["schema_version"] = schema
    data["config.json"] = base64.b64encode(json.dumps(config).encode()).decode()
    private(root / phase, document)
    receipt = load(root / "receipt.json")
    receipt["phases"][phase] = hashlib.sha256((root / phase).read_bytes()).hexdigest()
    private(root / "receipt.json", receipt)
    expected = hashlib.sha256((root / "receipt.json").read_bytes()).hexdigest()
    before = source_hashes(root)
    output = tmp_path / "invalid-schema"
    with pytest.raises(ValueError, match="original pilot API TLS binding changed"):
        staging.attach(root, expected, path, output)
    assert not output.exists() and source_hashes(root) == before


@pytest.mark.parametrize("probe", [False, True])
def test_copy_preserves_all_original_identities_and_projects_mounts(prepared, tmp_path, probe):
    root, digest, path, _, _ = prepared
    if probe:
        private(tmp_path / "probe.key", b"p" * 32)
        private(
            tmp_path / "probe.json",
            dict(issuer_id=str(uuid4()), epoch=str(uuid4()), key_file=str(tmp_path / "probe.key")),
        )
        private(path, load(path) | dict(access_issuer=str(tmp_path / "probe.json")))
    before = source_hashes(root)
    result = staging.attach(root, digest, path, tmp_path / "copy")
    receipt, _ = load_bundle(tmp_path / "copy", result["receipt_sha256"])
    assert source_hashes(root) == before
    assert result["private_adapter_files"] == (7 if probe else 5)
    assert not result["actual_apply_or_activation"] and not result["serving_LWS_target_supported"]
    assert result["runtime_API_only_private_material"] is True
    assert receipt["access_inputs"]["actual_target_registration_or_RBAC_verified"] is False
    for name, value in secret(root).items():
        if name != "config.json":
            assert secret(tmp_path / "copy")[name] == value
    for name in ("oidc-signing.key", "operator.token", "user.token"):
        assert (root / name).read_bytes() == (tmp_path / "copy" / name).read_bytes()
    assert receipt["operator_token_sha256"] == load(root / "receipt.json")["operator_token_sha256"]
    deployments = [
        x for x in load(tmp_path / "copy/50-runtime.json")["items"] if x["kind"] == "Deployment"
    ]
    data = secret(tmp_path / "copy")
    for item in deployments:
        role = item["metadata"]["name"].removeprefix("gpu-platform-")
        pod = item["spec"]["template"]["spec"]
        projection = next(v["secret"] for v in pod["volumes"] if v["name"] == "private-inputs")
        names = {p["key"] for p in projection["items"]}
        assert {n for n in names if n.endswith(".dsn")} == {role + ".dsn"}
        assert all(p["key"] == p["path"] for p in projection["items"])
        assert {n for n in names if n.startswith("access-")} == (
            set(inputs.CLUSTER_FILES | (inputs.PROBE_FILES if probe else set()))
            if role == "api"
            else set()
        )
        assert ("api.key" in names) == (role == "api")
        stage = tmp_path / role
        stage.mkdir()
        source, target = stage / "input", stage / "runtime"
        source.mkdir()
        target.mkdir()
        for name in names:
            private(source / name, base64.b64decode(data[name]))
        command = pod["initContainers"][0]["command"][:]
        command[2] = (
            command[2].replace("/input/", str(source) + "/").replace("/runtime/", str(target) + "/")
        )
        subprocess.run(command, check=True, capture_output=True)
        assert {p.name for p in target.iterdir()} == names | {"route.token"}
        assert (target / (role + ".dsn")).stat().st_mode & 0o777 == 0o600
    # Reload in a new reader: retained receipt, not a regenerated bootstrap.
    assert load_bundle(tmp_path / "copy", result["receipt_sha256"])[0] == receipt
    with pytest.raises(ValueError):
        staging.attach(tmp_path / "copy", result["receipt_sha256"], path, tmp_path / "again")
    assert not (tmp_path / "again").exists()


@pytest.mark.parametrize(
    "fault",
    [
        "extra",
        "duplicate",
        "relative",
        "symlink",
        "mode",
        "short_key",
        "cluster",
        "watch",
        "ca",
        "token",
        "aux",
        "phase",
    ],
)
def test_bad_inputs_fail_before_publication_and_preserve_source(prepared, tmp_path, fault):
    root, digest, path, _, reader = prepared
    if fault == "extra":
        private(path, load(path) | dict(log_provider="secret"))
    elif fault == "duplicate":
        private(path, b'{"cluster_issuer":"secret", "cluster_issuer":"other"}')
    elif fault == "relative":
        private(path, load(path) | dict(cluster_issuer="relative.json"))
    elif fault == "symlink":
        link = tmp_path / "link"
        link.symlink_to(path)
        path = link
    elif fault == "mode":
        path.chmod(0o644)
    elif fault == "short_key":
        private(tmp_path / "key", b"x" * 31)
    elif fault in {"cluster", "watch"}:
        private(
            tmp_path / "reader.json",
            reader
            | (
                {"cluster_uid": str(uuid4())}
                if fault == "cluster"
                else {"contract": "restricted-watch-v2"}
            ),
        )
    elif fault == "ca":
        private(Path(reader["ca_file"]), b"bad CA")
    elif fault == "token":
        private(Path(reader["token_file"]), b"credential with spaces")
    elif fault == "aux":
        private(root / "user.token", b"changed")
    else:
        private(root / "50-runtime.json", b"{}")
    before = source_hashes(root)
    with pytest.raises((ValueError, OSError)):
        staging.attach(root, digest, path, tmp_path / "copy")
    assert not (tmp_path / "copy").exists() and source_hashes(root) == before


@pytest.mark.parametrize("same", ["issuer_id", "epoch", "key"])
def test_probe_and_cluster_domains_must_be_separate(prepared, tmp_path, same):
    root, digest, path, issuer, _ = prepared
    probe = dict(issuer_id=str(uuid4()), epoch=str(uuid4()), key_file=str(tmp_path / "probe.key"))
    private(tmp_path / "probe.key", b"c" * 32 if same == "key" else b"p" * 32)
    if same != "key":
        probe[same] = issuer[same]
    private(tmp_path / "probe.json", probe)
    private(path, load(path) | dict(access_issuer=str(tmp_path / "probe.json")))
    with pytest.raises(ValueError):
        staging.attach(root, digest, path, tmp_path / "copy")


def test_interrupted_publication_has_no_receipt_and_fresh_restart_preserves_ids(
    prepared, tmp_path, monkeypatch
):
    root, digest, path, _, _ = prepared
    write = staging._write_new

    def interrupted(target, raw, mode):
        if target.name == "30-bootstrap.json":
            raise OSError("TEST interruption")
        return write(target, raw, mode)

    with monkeypatch.context() as patch:
        patch.setattr(staging, "_write_new", interrupted)
        with pytest.raises(OSError):
            staging.attach(root, digest, path, tmp_path / "partial")
    assert not (tmp_path / "partial/receipt.json").exists()
    with pytest.raises((OSError, ValueError)):
        load_bundle(tmp_path / "partial", digest)
    result = staging.attach(root, digest, path, tmp_path / "restart")
    load_bundle(tmp_path / "restart", result["receipt_sha256"])
    assert secret(root)["bootstrap.json"] == secret(tmp_path / "restart")["bootstrap.json"]


def test_same_destination_race_has_one_create_only_winner(prepared, tmp_path):
    root, digest, path, _, _ = prepared

    def attempt(_):
        try:
            return staging.attach(root, digest, path, tmp_path / "copy")
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(attempt, range(8)))
    winners = [r for r in results if r is not None]
    assert len(winners) == 1
    load_bundle(tmp_path / "copy", winners[0]["receipt_sha256"])


def test_source_drift_during_copy_leaves_no_accepted_receipt(prepared, tmp_path, monkeypatch):
    root, digest, path, _, _ = prepared
    write = staging._write_new

    def drift(target, raw, mode):
        result = write(target, raw, mode)
        if target.name == "user.token":
            private(root / "user.token", b"TEST-source-changed")
        return result

    monkeypatch.setattr(staging, "_write_new", drift)
    with pytest.raises(ValueError):
        staging.attach(root, digest, path, tmp_path / "copy")
    assert not (tmp_path / "copy/receipt.json").exists()


@pytest.mark.parametrize("fault", ["parent_symlink", "traversal", "existing"])
def test_output_cannot_escape_or_overwrite(prepared, tmp_path, fault):
    root, digest, path, _, _ = prepared
    if fault == "parent_symlink":
        (tmp_path / "link").symlink_to(tmp_path, target_is_directory=True)
        output = tmp_path / "link/copy"
    elif fault == "traversal":
        output = tmp_path / "../copy"
    else:
        output = tmp_path / "copy"
        output.mkdir()
        private(output / "sentinel", b"preserve")
    with pytest.raises((ValueError, FileExistsError)):
        staging.attach(root, digest, path, output)
    if fault == "existing":
        assert (output / "sentinel").read_bytes() == b"preserve"
        assert list(output.iterdir()) == [output / "sentinel"]


@pytest.mark.parametrize("fault", ["api_key", "foreign_dsn", "path", "mode"])
def test_worker_projection_drift_is_rejected(prepared, fault):
    root, _, _, _, _ = prepared
    deployments = {
        x["metadata"]["name"]: x
        for x in load(root / "50-runtime.json")["items"]
        if x["kind"] == "Deployment"
    }
    current = original(deployments, "gpu-platform-worker", "isolated")
    volume = current["spec"]["template"]["spec"]["volumes"][0]["secret"]
    if fault in {"api_key", "foreign_dsn"}:
        name = "api.key" if fault == "api_key" else "api.dsn"
        volume["items"].append(dict(key=name, path=name))
    elif fault == "path":
        volume["items"][0]["path"] = "../foreign"
    else:
        volume["defaultMode"] = 0o444
    before = copy.deepcopy(current)
    with pytest.raises(ValueError, match="PilotDeploymentProjectionDrift"):
        runtime.prepare_deployment(current, **options(current))
    assert current == before


@pytest.mark.parametrize("role", bundle.PROCESS_ROLES[1:])
def test_rollout_preserves_legacy_and_exact_projected_secret_mounts(prepared, tmp_path, role):
    root, _, _, _, _ = prepared
    deployments = {
        x["metadata"]["name"]: x
        for x in load(root / "50-runtime.json")["items"]
        if x["kind"] == "Deployment"
    }
    name = "gpu-platform-" + role
    for keys in (
        [(), tuple(inputs.CLUSTER_FILES), tuple(inputs.CLUSTER_FILES | inputs.PROBE_FILES)]
        if role == "api"
        else [()]
    ):
        current = original(deployments, name, "isolated")
        pod = current["spec"]["template"]["spec"]
        volume = next(v for v in pod["volumes"] if v["name"] == "private-inputs")
        volume["secret"] = bundle._runtime_secret_projection(runtime.SECRET, role, keys)
        expected = copy.deepcopy(volume)
        request, _ = runtime.prepare_deployment(current, **options(current))
        assert request["spec"]["template"]["spec"]["volumes"][0] == expected
        replay, result = runtime.prepare_deployment(request, **options(current))
        assert result["state"] == "desired" and replay == request
    current = original(deployments, name, "legacy")
    current["spec"]["template"]["spec"]["volumes"][0]["secret"] = bundle._runtime_secret_projection(
        runtime.SECRET, None
    )
    runtime.prepare_deployment(current, **options(current))


@pytest.mark.parametrize(
    "keys",
    [("../key",), ("access-cluster.key",), tuple(inputs.CLUSTER_FILES) + ("access-cluster.key",)],
)
def test_incomplete_unsafe_or_duplicate_access_projection_refused(keys):
    with pytest.raises(ValueError):
        bundle._runtime_secret_projection("inputs", "api", keys)


@pytest.mark.parametrize("role", ["worker", "user-serving-worker", "serving-scope-worker", None])
def test_access_private_files_never_added_to_worker_or_admin_projection(role):
    with pytest.raises(ValueError):
        bundle._runtime_secret_projection("inputs", role, tuple(inputs.CLUSTER_FILES))


def test_initial_administrative_jobs_keep_explicit_full_input_mount():
    assert bundle._runtime_secret_projection("inputs", None) == {
        "secretName": "inputs",
        "defaultMode": 0o440,
    }


@pytest.mark.parametrize("standalone", [False, True])
def test_cli_redacts_private_input_error(prepared, tmp_path, standalone):
    root, digest, path, _, _ = prepared
    private(path, dict(private_credential="DO-NOT-PRINT-TEST-SECRET"))
    command = (
        [sys.executable, "scripts/prepare_pilot_access_bundle.py"]
        if standalone
        else [sys.executable, "-m", "scripts.prepare_pilot_access_bundle"]
    )
    result = subprocess.run(
        command
        + [
            "--bundle",
            str(root),
            "--expected-sha256",
            digest,
            "--access-inputs",
            str(path),
            "--output-directory",
            str(tmp_path / "copy"),
        ],
        capture_output=True,
        text=True,
        env=os.environ.copy(),
    )
    assert result.returncode == 2
    assert "private access attachment failed" in result.stderr
    assert "DO-NOT-PRINT" not in result.stderr and not result.stdout
