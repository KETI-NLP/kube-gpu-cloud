"""Synthetic attestations signed by disposable keys. These are NOT real GPU acceptance."""

import copy
import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from gpu_platform.adapters.serving_catalog import AcceptanceFiles, FileBackendCatalog, sha
from gpu_platform.domain.serving_acceptance import CHECKS
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.serving_acceptance import DOMAIN
from test_reader_provider_https import tls as _tls
from test_serving_invocations import Engine, answer

tls = _tls


def write_private(path, raw):
    path.write_bytes(raw)
    path.chmod(0o600)


def material(tmp_path, tls, group=None):
    group = group or {
        "id": uuid4(),
        "lws_uid": uuid4(),
        "deadline": datetime.now(UTC) + timedelta(minutes=5),
        "binding": {
            "cluster_uid": str(uuid4()),
            "namespace_uid": str(uuid4()),
            "ranks": [{"node_uid": str(uuid4())} for _ in range(2)],
        },
    }
    key = Ed25519PrivateKey.generate()
    authority = {
        "issuer_id": str(uuid4()),
        "epoch": str(uuid4()),
        "public_key": key.public_key().public_bytes_raw().hex(),
    }
    c = {
        "profile_id": str(uuid4()),
        "group_id": str(group["id"]),
        "lws_uid": str(group["lws_uid"]),
        "cluster_uid": group["binding"]["cluster_uid"],
        "namespace_uid": group["binding"]["namespace_uid"],
        "node_uids": [r["node_uid"] for r in group["binding"]["ranks"]],
        "image_sha256": ["a" * 64, "b" * 64],
        "model": "trial-model",
        "model_sha256": "c" * 64,
        "server": tls.values["server"],
        "ca_sha256": tls.values["ca_sha256"],
        "credential_epoch": str(uuid4()),
        "credential_sha256": sha(tls.token.read_bytes()),
    }
    artifacts = {}
    checks = {}
    for name in sorted(CHECKS):
        path = tmp_path / (name + ".json")
        raw = canonical({"fixture_only": True, "check": name, "trial": "synthetic"})
        write_private(path, raw)
        artifacts[name] = str(path)
        checks[name] = sha(raw)
    now = datetime.now(UTC)
    body = {
        "contract": "serving-acceptance-v1",
        "issuer_id": authority["issuer_id"],
        "epoch": authority["epoch"],
        "acceptance_id": str(uuid4()),
        "trial_id": str(uuid4()),
        "environment": "real-gpu",
        "configuration_sha256": digest(c),
        "started_at": (now - timedelta(minutes=2)).isoformat(),
        "completed_at": (now - timedelta(minutes=1)).isoformat(),
        "expires_at": (now + timedelta(hours=1)).isoformat(),
        "checks": checks,
    }
    profile = {
        "configuration": c,
        "acceptance_sha256": "0" * 64,
        "ca_file": tls.values["ca_file"],
        "token_file": tls.values["token_file"],
        "bundle_file": str(tmp_path / "acceptance.json"),
        "artifacts": artifacts,
    }
    f = SimpleNamespace(
        path=tmp_path / "catalog.json",
        key=key,
        body=body,
        group=group,
        profile=profile,
        configuration=c,
        profile_id=c["profile_id"],
        config={"contract": "serving-catalog-v1", "authority": authority, "profiles": [profile]},
    )
    seal(f)
    return f


def seal(f, *, domain=DOMAIN):
    raw = canonical({"body": f.body, "signature": f.key.sign(domain + canonical(f.body)).hex()})
    write_private(Path(f.profile["bundle_file"]), raw)
    f.profile["acceptance_sha256"] = sha(raw)
    save_config(f)


def save_config(f):
    write_private(f.path, canonical(f.config))


@pytest.fixture
def signed(tmp_path, tls):
    return material(tmp_path, tls)


def test_local_review_no_network_and_tls_composition(signed, tls, monkeypatch):
    f = signed
    review = AcceptanceFiles(f.path).review()
    assert review["status"] == "LocalReviewVerified"
    assert not review["launch_authority"] and not review["live_witness_verified"]
    assert not tls.calls
    engine = Engine()
    seen = []

    def witness(c, group):
        seen.append(c.model_dump(mode="json"))
        return engine.witness(group)

    catalog = FileBackendCatalog(f.path, witness)
    tls.snapshot = lambda path: answer()
    try:
        monkeypatch.setenv("HTTPS_PROXY", "http://outside.invalid:1")
        resolved = catalog.resolve(f.profile_id, f.group)
        assert not tls.calls and not seen  # resolve has no remote I/O or witness calls.
        assert resolved.descriptor.configuration_sha256 == digest(f.configuration)
        resolved.engine.witness(f.group)
        assert seen == [f.configuration]
        assert (
            resolved.engine.complete(
                f.group,
                str(uuid4()),
                {"prompt": "synthetic"},
                datetime.now(UTC) + timedelta(seconds=5),
            )
            == answer()
        )
        assert tls.calls == [("POST", "/v1/completions", "Bearer fixture-dedicated-reader-secret")]
    finally:
        catalog.close()
    with pytest.raises(ValueError, match="closed"):
        catalog.resolve(f.profile_id, f.group)


@pytest.mark.parametrize(
    "fault",
    [
        "signature",
        "other-domain",
        "issuer",
        "epoch",
        "public-key",
        "configuration",
        "future",
        "expired",
        "long-window",
        "chronology",
        "missing-check",
        "extra-check",
        "duplicate-check",
        "fixture-environment",
        "unknown-field",
        "trial-as-live",
        "wrong-pin",
    ],
)
def test_signed_review_rejects_untrusted_or_invalid_attestation(signed, fault):
    f = signed
    if fault in {"issuer", "epoch"}:
        f.body["issuer_id" if fault == "issuer" else "epoch"] = str(uuid4())
    elif fault == "public-key":
        f.config["authority"]["public_key"] = (
            Ed25519PrivateKey.generate().public_key().public_bytes_raw().hex()
        )
    elif fault == "configuration":
        f.body["configuration_sha256"] = "0" * 64
    elif fault in {"future", "expired", "long-window", "chronology"}:
        now = datetime.now(UTC)
        if fault == "future":
            f.body["completed_at"] = (now + timedelta(minutes=5)).isoformat()
        elif fault == "expired":
            f.body["expires_at"] = (now - timedelta(seconds=1)).isoformat()
        elif fault == "long-window":
            f.body["expires_at"] = (now + timedelta(days=2)).isoformat()
        else:
            f.body["started_at"] = (now + timedelta(seconds=1)).isoformat()
    elif fault == "missing-check":
        del f.body["checks"]["worker_recovery"]
    elif fault == "extra-check":
        f.body["checks"]["ready"] = "0" * 64
    elif fault == "duplicate-check":
        f.body["checks"]["completion"] = f.body["checks"]["model"]
    elif fault == "fixture-environment":
        f.body["environment"] = "cpu"
    elif fault == "unknown-field":
        f.body["launch_authority"] = True
    elif fault == "trial-as-live":
        f.body["trial_id"] = f.configuration["group_id"]
    seal(f, domain=b"gpu-platform:release-evidence:v1\0" if fault == "other-domain" else DOMAIN)
    if fault == "signature":
        bundle = json.loads(Path(f.profile["bundle_file"]).read_bytes())
        bundle["signature"] = "0" * 128
        raw = canonical(bundle)
        write_private(Path(f.profile["bundle_file"]), raw)
        f.profile["acceptance_sha256"] = sha(raw)
        save_config(f)
    if fault == "wrong-pin":
        f.profile["acceptance_sha256"] = "0" * 64
        save_config(f)
    with pytest.raises(ValueError):
        AcceptanceFiles(f.path).review()


@pytest.mark.parametrize(
    "field",
    [
        "profile_id",
        "group_id",
        "lws_uid",
        "cluster_uid",
        "namespace_uid",
        "node_uids",
        "image_sha256",
        "model_sha256",
        "server",
        "ca_sha256",
        "credential_epoch",
        "credential_sha256",
    ],
)
def test_every_runtime_configuration_change_requires_new_review(signed, field):
    f = signed
    old = f.configuration[field]
    if field == "node_uids":
        f.configuration[field] = [str(uuid4()), old[1]]
    elif field == "image_sha256":
        f.configuration[field] = ["d" * 64, old[1]]
    elif field == "server":
        f.configuration[field] = "https://127.0.0.1:443"
    else:
        f.configuration[field] = "d" * 64 if field.endswith("sha256") else str(uuid4())
    save_config(f)
    with pytest.raises(ValueError, match="configuration mismatch"):
        AcceptanceFiles(f.path).review()


@pytest.mark.parametrize(
    "fault",
    [
        "http",
        "dns",
        "path",
        "userinfo",
        "port-zero",
        "query",
        "same-node",
        "duplicate-profile",
        "relative-path",
        "shared-file",
        "unexpected-field",
        "duplicate-json",
    ],
)
def test_catalog_rejects_ambiguous_configuration(signed, fault):
    f = signed
    origins = {
        "http": "http://127.0.0.1:443",
        "dns": "https://localhost:443",
        "path": "https://127.0.0.1:443/",
        "userinfo": "https://u@127.0.0.1:443",
        "port-zero": "https://127.0.0.1:0",
        "query": "https://127.0.0.1:443?x=1",
    }
    if fault in origins:
        f.configuration["server"] = origins[fault]
    elif fault == "same-node":
        f.configuration["node_uids"][1] = f.configuration["node_uids"][0]
    elif fault == "duplicate-profile":
        f.config["profiles"].append(copy.deepcopy(f.profile))
    elif fault == "relative-path":
        f.profile["bundle_file"] = "acceptance.json"
    elif fault == "shared-file":
        f.profile["artifacts"]["model"] = f.profile["token_file"]
    elif fault == "unexpected-field":
        f.config["trust_all"] = True
    save_config(f)
    if fault == "duplicate-json":
        raw = f.path.read_bytes()
        write_private(f.path, b'{"contract":"serving-catalog-v1",' + raw[1:])
    with pytest.raises(ValueError):
        AcceptanceFiles(f.path).review()


@pytest.mark.parametrize("target", ["catalog", "bundle", "artifact", "ca", "token"])
@pytest.mark.parametrize("fault", ["changed", "symlink", "oversized", "fifo"])
def test_local_file_replacement_never_reuses_cached_acceptance(signed, target, fault):
    f = signed
    files = AcceptanceFiles(f.path)
    path = {
        "catalog": f.path,
        "bundle": Path(f.profile["bundle_file"]),
        "artifact": Path(f.profile["artifacts"]["completion"]),
        "ca": Path(f.profile["ca_file"]),
        "token": Path(f.profile["token_file"]),
    }[target]
    if fault == "changed":
        path.write_bytes(path.read_bytes() + b" ")
    elif fault == "oversized":
        path.write_bytes(b"x" * (2**20 + 1))
    elif fault == "symlink":
        original = path.with_suffix(".original")
        path.rename(original)
        path.symlink_to(original)
    else:
        path.unlink()
        os.mkfifo(path, 0o600)
    with pytest.raises((OSError, ValueError)):
        files.review()


@pytest.mark.parametrize("target", ["catalog", "bundle", "artifact", "token"])
def test_private_evidence_and_credential_permissions(signed, target):
    f = signed
    path = {
        "catalog": f.path,
        "bundle": Path(f.profile["bundle_file"]),
        "artifact": Path(f.profile["artifacts"]["model"]),
        "token": Path(f.profile["token_file"]),
    }[target]
    path.chmod(0o644)
    with pytest.raises(ValueError):
        AcceptanceFiles(f.path).review()


def test_old_signed_bundle_is_not_current_operator_approval(signed):
    f = signed
    old = Path(f.profile["bundle_file"]).read_bytes()
    f.body["acceptance_id"] = str(uuid4())
    seal(f)
    files = AcceptanceFiles(f.path)
    files.review()
    write_private(Path(f.profile["bundle_file"]), old)
    with pytest.raises(ValueError, match="unapproved"):
        files.review()


@pytest.mark.parametrize("field", ["id", "lws_uid", "cluster_uid", "namespace_uid", "node_uid"])
def test_live_group_identity_is_checked_even_with_valid_signed_review(signed, field):
    f = signed
    group = copy.deepcopy(f.group)
    if field in {"id", "lws_uid"}:
        group[field] = uuid4()
    elif field == "node_uid":
        group["binding"]["ranks"][0][field] = str(uuid4())
    else:
        group["binding"][field] = str(uuid4())
    with pytest.raises(ValueError, match="runtime identity"):
        AcceptanceFiles(f.path).check(f.profile_id, group)


def test_offline_cli_success_and_sanitized_failure(signed):
    command = [
        sys.executable,
        "-m",
        "gpu_platform.entrypoints.serving_catalog",
        "review",
        "--config",
        str(signed.path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["launch_authority"] is False
    signed.path.write_text('{"private":"NEVER_PRINT_THIS_SECRET"}')
    result = subprocess.run(command, capture_output=True, text=True, timeout=15)
    assert result.returncode == 1 and not result.stdout
    assert "NEVER_PRINT" not in result.stderr and "Traceback" not in result.stderr


def test_witness_required_and_unknown_profile_rejected(signed):
    with pytest.raises(ValueError, match="witness"):
        FileBackendCatalog(signed.path, None)
    with pytest.raises(ValueError, match="unknown"):
        AcceptanceFiles(signed.path).check(str(uuid4()))


def test_review_expiration_is_rechecked_without_reload(signed, monkeypatch):
    from gpu_platform.adapters import serving_catalog

    files = AcceptanceFiles(signed.path)
    files.review()

    class ExpiredClock:
        @staticmethod
        def now(tz):
            return datetime.fromisoformat(signed.body["expires_at"])

    monkeypatch.setattr(serving_catalog, "datetime", ExpiredClock)
    with pytest.raises(ValueError, match="expired"):
        files.review()


def test_token_changed_between_local_check_and_transport_is_never_sent(signed, tls, monkeypatch):
    from gpu_platform.adapters.completion_backend import PinnedCompletionBackend

    original = PinnedCompletionBackend.complete

    def swap(self, *args):
        tls.token.write_text("rotated-after-catalog-check")
        return original(self, *args)

    catalog = FileBackendCatalog(signed.path, lambda c, g: Engine().witness(g))
    try:
        resolved = catalog.resolve(signed.profile_id, signed.group)
        monkeypatch.setattr(PinnedCompletionBackend, "complete", swap)
        with pytest.raises(ValueError, match="credential changed"):
            resolved.engine.complete(
                signed.group,
                str(uuid4()),
                {"prompt": "test"},
                datetime.now(UTC) + timedelta(seconds=5),
            )
        assert not tls.calls
    finally:
        catalog.close()


def test_offline_schema_command_needs_no_files_or_database():
    result = subprocess.run(
        [sys.executable, "-m", "gpu_platform.entrypoints.serving_catalog", "schema"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    schemas = json.loads(result.stdout)
    assert schemas["catalog"]["additionalProperties"] is False
    assert schemas["acceptance"]["additionalProperties"] is False


def test_slow_credential_read_does_not_extend_send_deadline(signed, tls, monkeypatch):
    from gpu_platform.adapters import completion_backend
    from gpu_platform.domain.models import Problem

    original = completion_backend.private_read
    clock = [0.0]

    def delayed_read(*args):
        clock[0] += 60
        return original(*args)

    catalog = FileBackendCatalog(signed.path, lambda c, g: Engine().witness(g))
    try:
        resolved = catalog.resolve(signed.profile_id, signed.group)
        monkeypatch.setattr(completion_backend, "time", SimpleNamespace(monotonic=lambda: clock[0]))
        monkeypatch.setattr(completion_backend, "private_read", delayed_read)
        with pytest.raises(Problem, match="ServingInvocationExpired"):
            resolved.engine.complete(
                signed.group,
                str(uuid4()),
                {"prompt": "test"},
                datetime.now(UTC) + timedelta(seconds=5),
            )
        assert not tls.calls
    finally:
        catalog.close()


@pytest.mark.parametrize("raw", [b"", b"has space", b"embedded\x00null", b"nonascii\xff"])
def test_invalid_credential_is_rejected_even_when_its_digest_is_approved(signed, tls, raw):
    tls.token.write_bytes(raw)
    signed.configuration["credential_sha256"] = sha(raw)
    signed.body["configuration_sha256"] = digest(signed.configuration)
    seal(signed)
    with pytest.raises(ValueError):
        AcceptanceFiles(signed.path).review()
