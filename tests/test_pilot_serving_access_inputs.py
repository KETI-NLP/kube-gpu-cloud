"""Central LWS input staging is not registration, grant or physical authority."""

import base64
import copy
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.object_provider import load_reader_provider
from gpu_platform.entrypoints.main import build
from test_access_leases import change
from test_pilot_api_access_inputs import prepared as prepared
from test_pilot_api_access_inputs import private, secret, source_hashes
from test_pilot_runtime_database_projection_rollout import options, original
from test_release_pilot_kubernetes_bundle import arguments, load
from test_release_pilot_kubernetes_bundle import manifest as source_manifest
from test_serving_access_reader import route_case as route_case
from test_serving_access_reader import serving as serving
from test_serving_access_reader import session as session
from test_serving_access_reader import snapshot
from test_serving_access_reader import upstream as upstream

from scripts import pilot_api_access_inputs as inputs
from scripts import prepare_pilot_access_bundle as staging
from scripts import release_pilot_kubernetes_bundle as bundle
from scripts import update_release_pilot_runtime as runtime
from scripts.install_release_pilot_bundle import load_bundle


@pytest.fixture
def serving_inputs(prepared, tmp_path):
    root, digest, path, issuer, reader = prepared
    reader = {k: v for k, v in reader.items() if k not in {"agent_id", "source_id"}}
    reader.update(
        contract="restricted-serving-reader-v1",
        project_id=str(uuid4()),
        serving_group_id=str(uuid4()),
        serving_lws_uid=str(uuid4()),
    )
    private(tmp_path / "reader.json", reader)
    return root, digest, path, issuer, reader


def test_central_reader_stages_original_target_without_inventing_agent(serving_inputs, tmp_path):
    root, digest, path, _, reader = serving_inputs
    before = source_hashes(root)
    result = staging.attach(root, digest, path, tmp_path / "staged")
    receipt, _ = load_bundle(tmp_path / "staged", result["receipt_sha256"])
    assert result["serving_LWS_target_supported"] is True
    assert not result["actual_apply_or_activation"]
    assert receipt["access_inputs"]["reader_contract"] == reader["contract"]
    assert source_hashes(root) == before
    assert secret(root)["bootstrap.json"] == secret(tmp_path / "staged")["bootstrap.json"]
    data = secret(tmp_path / "staged")
    supplied = json.loads(base64.b64decode(data["access-reader.json"]))
    assert supplied == reader | dict(
        token_file="/runtime/access-reader.token", ca_file="/runtime/access-reader-ca.pem"
    )
    assert "agent_id" not in supplied and "source_id" not in supplied
    for name, raw in secret(root).items():
        if name != "config.json":
            assert data[name] == raw
    assert receipt["access_inputs"]["serving_LWS_target_supported"] is True
    assert receipt["access_inputs"]["reader_service_account"] == "access-serving-reader"
    assert (
        receipt["access_inputs"]["reader_config_hash"]
        == load_reader_provider(reader).descriptor()["config_hash"]
    )
    for name in (
        "actual_target_registration_or_RBAC_verified",
        "key_generation",
        "issuer_or_provider_activated",
        "credentials_issued",
        "LWS_agent_bridge_created",
        "cluster_contacted",
    ):
        assert receipt["access_inputs"][name] is False


def materialize(root, role, destination):
    data = secret(root)
    deployment = next(
        x
        for x in load(root / "50-runtime.json")["items"]
        if x["kind"] == "Deployment" and x["metadata"]["name"] == "gpu-platform-" + role
    )
    pod = deployment["spec"]["template"]["spec"]
    volume = next(v["secret"] for v in pod["volumes"] if v["name"] == "private-inputs")
    source, target = destination / "input", destination / "runtime"
    source.mkdir(parents=True)
    target.mkdir()
    names = {p["key"] for p in volume["items"]}
    for name in names:
        private(source / name, base64.b64decode(data[name]))
    command = pod["initContainers"][0]["command"][:]
    command[2] = (
        command[2].replace("/input/", str(source) + "/").replace("/runtime/", str(target) + "/")
    )
    subprocess.run(command, check=True, capture_output=True)
    assert {p.name for p in target.iterdir()} == names | {"route.token"}
    return target, names


@pytest.mark.parametrize("probe", [False, True])
def test_materializer_and_new_reader_keep_API_only_and_UID_CAS(serving_inputs, tmp_path, probe):
    root, digest, path, _, reader = serving_inputs
    if probe:
        private(tmp_path / "probe.key", b"p" * 32)
        private(
            tmp_path / "probe.json",
            dict(issuer_id=str(uuid4()), epoch=str(uuid4()), key_file=str(tmp_path / "probe.key")),
        )
        private(path, load(path) | dict(access_issuer=str(tmp_path / "probe.json")))
    result = staging.attach(root, digest, path, tmp_path / "staged")
    deployments = {
        x["metadata"]["name"]: x
        for x in load(tmp_path / "staged/50-runtime.json")["items"]
        if x["kind"] == "Deployment"
    }
    for role in bundle.PROCESS_ROLES[1:]:
        target, names = materialize(tmp_path / "staged", role, tmp_path / role)
        assert {n for n in names if n.endswith(".dsn")} == {role + ".dsn"}
        assert {n for n in names if n.startswith("access-")} == (
            set(inputs.CLUSTER_FILES | (inputs.PROBE_FILES if probe else set()))
            if role == "api"
            else set()
        )
        for name in names:
            public = {"release.json", "db-ca.pem", "cluster-ca.pem", "oidc-ca.pem", "api.crt"}
            assert (target / name).stat().st_mode & 0o777 == (0o644 if name in public else 0o600)
        current = original(deployments, "gpu-platform-" + role, "isolated")
        before = copy.deepcopy(current)
        request, summary = runtime.prepare_deployment(current, **options(current))
        assert (
            current == before
            and request["metadata"]["uid"] == current["metadata"]["uid"]
            and request["metadata"]["resourceVersion"] == "42"
        )
        assert summary["state"] == "original"
        request["metadata"]["resourceVersion"] = "43"
        replay, accepted = runtime.prepare_deployment(request, **options(current))
        assert replay == request and accepted["state"] == "desired"
        with pytest.raises(ValueError, match="PilotDeploymentChanged"):
            runtime.prepare_deployment(
                current, **(options(current) | dict(deployment_uid=str(uuid4())))
            )
        if role == "api":
            values = load(target / "access-reader.json")
            values.update(
                token_file=str(target / "access-reader.token"),
                ca_file=str(target / "access-reader-ca.pem"),
            )
            provider = load_reader_provider(values)
            receipt, _ = load_bundle(tmp_path / "staged", result["receipt_sha256"])
            assert (
                provider.descriptor()["config_hash"]
                == receipt["access_inputs"]["reader_config_hash"]
            )
            assert provider.descriptor()["agent_id"] is provider.descriptor()["source_id"] is None
            assert values["serving_lws_uid"] == reader["serving_lws_uid"]


@pytest.mark.parametrize("field", ["cluster_uid", "namespace", "namespace_uid"])
def test_explicit_target_pin_mismatch_rejected(serving_inputs, field):
    _, _, path, _, reader = serving_inputs
    kwargs = {k: reader[k] for k in ("cluster_uid", "namespace", "namespace_uid")}
    kwargs[field] = "other-namespace" if field == "namespace" else str(uuid4())
    with pytest.raises(ValueError, match="declared execution namespace"):
        inputs.prepare(path, "https://api.example.test:8443", **kwargs)


@pytest.mark.parametrize(
    "fault",
    ["agent_id", "source_id", "missing-lws", "noncanonical", "reserved-namespace", "log", "watch"],
)
def test_mixed_or_unscoped_reader_rejected_before_output(serving_inputs, tmp_path, fault):
    root, digest, path, _, reader = serving_inputs
    bad = dict(reader)
    if fault in {"agent_id", "source_id"}:
        bad[fault] = str(uuid4())
    elif fault == "missing-lws":
        bad.pop("serving_lws_uid")
    elif fault == "noncanonical":
        bad["serving_group_id"] = uuid4().hex
    elif fault == "reserved-namespace":
        bad["namespace"] = "kube-system"
    else:
        bad["contract"] = "restricted-log-v1" if fault == "log" else "restricted-watch-v2"
    private(tmp_path / "reader.json", bad)
    before = source_hashes(root)
    with pytest.raises((ValueError, OSError)):
        staging.attach(root, digest, path, tmp_path / "invalid")
    assert not (tmp_path / "invalid").exists() and source_hashes(root) == before


@pytest.mark.parametrize(
    "fault", ["token", "key", "reader-epoch", "issuer-epoch", "reader-uid", "ca", "spec-whitespace"]
)
def test_input_drift_during_publication_never_emits_receipt(
    serving_inputs, tmp_path, monkeypatch, fault
):
    root, digest, path, issuer, reader = serving_inputs
    original_write = staging._write_new

    def drift(target, raw, mode):
        original_write(target, raw, mode)
        if target.name != "user.token":
            return
        if fault == "token":
            private(Path(reader["token_file"]), b"TEST-new-reader-credential")
        elif fault == "key":
            private(Path(issuer["key_file"]), b"d" * 32)
        elif fault == "reader-epoch":
            private(tmp_path / "reader.json", reader | dict(epoch=str(uuid4())))
        elif fault == "issuer-epoch":
            private(tmp_path / "issuer.json", issuer | dict(epoch=str(uuid4())))
        elif fault == "reader-uid":
            private(tmp_path / "reader.json", reader | dict(service_account_uid=str(uuid4())))
        elif fault == "spec-whitespace":
            private(path, json.dumps(load(path), indent=4).encode())
        else:
            ca = base64.b64decode(secret(root)["api-ca.pem"])
            private(Path(reader["ca_file"]), ca)
            private(
                tmp_path / "reader.json", reader | dict(ca_sha256=hashlib.sha256(ca).hexdigest())
            )

    before = source_hashes(root)
    monkeypatch.setattr(staging, "_write_new", drift)
    with pytest.raises(ValueError, match="changed during publication"):
        staging.attach(root, digest, path, tmp_path / "partial")
    assert not (tmp_path / "partial/receipt.json").exists() and source_hashes(root) == before
    with pytest.raises((OSError, ValueError)):
        load_bundle(tmp_path / "partial", digest)


def test_staging_never_calls_network_or_issues_credentials(serving_inputs, tmp_path, monkeypatch):
    from gpu_platform.adapters.cluster_signer import LocalClusterSigner
    from gpu_platform.adapters.serving_access_provider import ServingObjectProvider

    def forbidden(*args, **kwargs):
        raise AssertionError("staging is not authority")

    monkeypatch.setattr(ServingObjectProvider, "verify", forbidden)
    monkeypatch.setattr(ServingObjectProvider, "get", forbidden)
    monkeypatch.setattr(LocalClusterSigner, "issue", forbidden)
    root, digest, path, _, _ = serving_inputs
    staging.attach(root, digest, path, tmp_path / "offline")


def test_central_destination_race_has_one_winner(serving_inputs, tmp_path):
    root, digest, path, _, _ = serving_inputs
    before = source_hashes(root)

    def attempt(_):
        try:
            return staging.attach(root, digest, path, tmp_path / "race")
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(attempt, range(8)))
    winners = [x for x in results if x is not None]
    assert len(winners) == 1 and source_hashes(root) == before
    load_bundle(tmp_path / "race", winners[0]["receipt_sha256"])


def test_real_child_interruption_is_not_adopted_and_fresh_process_restarts(
    serving_inputs, tmp_path
):
    root, digest, path, _, _ = serving_inputs
    before = source_hashes(root)
    code = """import os,sys
from scripts import prepare_pilot_access_bundle as stage
write=stage._write_new
def interrupt(path,raw,mode):
 write(path,raw,mode)
 if path.name=='30-bootstrap.json':os._exit(73)
stage._write_new=interrupt
stage.attach(*sys.argv[1:])
"""
    first = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            code,
            str(root),
            digest,
            str(path),
            str(tmp_path / "interrupted"),
        ],
        capture_output=True,
        timeout=30,
    )
    assert first.returncode == 73 and not first.stdout and not first.stderr
    assert not (tmp_path / "interrupted/receipt.json").exists()
    with pytest.raises(FileExistsError):
        staging.attach(root, digest, path, tmp_path / "interrupted")
    second = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "scripts.prepare_pilot_access_bundle",
            "--bundle",
            str(root),
            "--expected-sha256",
            digest,
            "--access-inputs",
            str(path),
            "--output-directory",
            str(tmp_path / "restart"),
        ],
        capture_output=True,
        timeout=30,
    )
    assert second.returncode == 0 and not second.stderr
    result = json.loads(second.stdout)
    load_bundle(tmp_path / "restart", result["receipt_sha256"])
    assert result["serving_LWS_target_supported"] and source_hashes(root) == before


def test_materialized_signer_and_reader_reach_existing_API_then_restart_and_revoke(
    h, serving, upstream, session, tmp_path
):
    # Real new tmp DB + TLS upstream over a SYNTHETIC central LWS graph.
    # The rendered bootstrap is never applied to this DB; no second project,
    # agent or source is invented to bypass the existing execution/hold.
    s = session
    before = snapshot(h)
    manifest = source_manifest.__wrapped__(tmp_path)
    args = arguments(tmp_path, manifest)
    args.cluster_uid = upstream.values["cluster_uid"]
    bundle.render(args)
    root = tmp_path / "bundle"
    digest = hashlib.sha256((root / "receipt.json").read_bytes()).hexdigest()
    private(tmp_path / "reader.json", upstream.values)
    private(tmp_path / "key", s.signer.secret)
    private(
        tmp_path / "issuer.json",
        dict(
            issuer_id=str(s.signer.issuer_id),
            epoch=str(s.signer.epoch),
            key_file=str(tmp_path / "key"),
        ),
    )
    path = private(
        tmp_path / "inputs.json",
        dict(
            cluster_issuer=str(tmp_path / "issuer.json"),
            reader_provider=str(tmp_path / "reader.json"),
        ),
    )
    original_hashes = source_hashes(root)
    result = staging.attach(root, digest, path, tmp_path / "staged")
    receipt, _ = load_bundle(tmp_path / "staged", result["receipt_sha256"])
    target, _ = materialize(tmp_path / "staged", "api", tmp_path / "api-files")
    provider = load(target / "access-reader.json")
    provider.update(
        token_file=str(target / "access-reader.token"), ca_file=str(target / "access-reader-ca.pem")
    )
    signer = load(target / "access-cluster.json")
    signer["key_file"] = str(target / "access-cluster.key")
    assert (
        load_reader_provider(provider).descriptor()["config_hash"]
        == receipt["access_inputs"]["reader_config_hash"]
    )
    settings = dict(
        profile="local",
        database_url=h.dsn,
        cursor_secret="stage-to-reader-local-secret-over32bytes",
        reader_provider=provider,
        cluster_issuer=signer,
        gateway_tls=dict(origin="https://127.0.0.1:18443", **upstream.files),
    )
    credential = s.credential
    pods = s.path + f"/api/v1/namespaces/{upstream.values['namespace']}/pods"
    base = f"/api/v1/cluster-access-leases/{s.lease['id']}"
    for cycle in range(3):
        db, app = build(settings)
        try:
            with TestClient(app) as client:
                if cycle == 0:
                    issued = client.post(
                        base + ":cluster-credential",
                        json=dict(audience=s.signer.audience),
                        headers=h.headers,
                    )
                    assert issued.status_code == 200, issued.text
                    credential = issued.json()["token"]
                    denied = client.post(
                        base + ":cluster-credential",
                        json=dict(audience=s.signer.audience),
                        headers={"Authorization": "Bearer " + h.operator},
                    )
                    assert denied.status_code == 403
                response = client.get(pods, headers={"Authorization": "Bearer " + credential})
                assert response.status_code == (403 if cycle == 2 else 200), response.text
                if cycle < 2:
                    assert response.json()["items"][0]["status"] == dict(phase="Pending")
                    assert "spec" not in response.text and "other-user" not in response.text
                if cycle == 1:
                    revoked = change(h, s.lease, "revoke")
                    assert revoked.status_code == 200, revoked.text
                    assert (
                        client.get(
                            pods, headers={"Authorization": "Bearer " + credential}
                        ).status_code
                        == 403
                    )
        finally:
            db.close()
    assert source_hashes(root) == original_hashes and snapshot(h) == before
