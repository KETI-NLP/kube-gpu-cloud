"""LOCAL credential/transport fixtures only, never actual source authority."""

import base64
import hashlib
import json
import os
import re
import time
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError

from scripts import probe_runtime_cni_current as probe


def fixture(tmp_path, monkeypatch):
    principal = "system:serviceaccount:kube-system:canal"
    endpoint = "https://10.43.0.1:443"
    boot_id = str(uuid4())
    ca = b"fixture-public-CA"
    claims = dict(sub=principal, exp=int(time.time()) + 3600)
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    credential = "fixture." + payload + ".signature"
    raw = (
        "server: "
        + endpoint
        + "\ncertificate-authority-data: "
        + base64.b64encode(ca).decode()
        + "\ntoken: "
        + credential
        + "\n"
    ).encode()
    config = tmp_path / "config"
    token_file = tmp_path / "credential"
    binaries = tmp_path / "bin"
    binaries.mkdir(mode=0o700)
    ca_file = tmp_path / "ca"
    boot = tmp_path / "boot"
    for path, value in [
        (config, b"fixed-config"),
        (token_file, raw),
        (ca_file, ca),
        (boot, boot_id.encode()),
    ]:
        path.write_bytes(value)
        path.chmod(0o600)
    for name in probe.NAMES:
        path = binaries / name
        path.write_bytes(b"original-ELF-fixture")
        path.chmod(0o755)
    for name, value in [
        ("CONFIG", config),
        ("CREDENTIAL", token_file),
        ("BINARIES", binaries),
        ("CA", ca_file),
        ("BOOT", boot),
        ("OWNER", os.geteuid()),
    ]:
        monkeypatch.setattr(probe, name, value)

    def item(path):
        s = path.stat()
        return dict(
            path=str(path),
            **probe.pin(s),
            bytes=s.st_size,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        )

    inputs = dict(
        profile="gpu-platform-original-canal-cni-inputs/v1",
        config=item(config),
        credential=item(token_file),
        binaries={n: item(binaries / n) for n in probe.NAMES},
    )
    wire = dict(inputs=inputs, endpoint=endpoint, principal=principal, boot_id=boot_id)
    calls = []

    def authenticate(*args):
        calls.append(args)
        assert args == (endpoint, ca, credential, principal)

    monkeypatch.setattr(probe, "authenticate", authenticate)
    return wire, token_file, raw, calls


@pytest.mark.parametrize("changed", [False, True])
def test_same_originals_require_TLS_and_only_credential_SHA_changes(tmp_path, monkeypatch, changed):
    wire, path, raw, calls = fixture(tmp_path, monkeypatch)
    if changed:
        wire["inputs"]["credential"]["sha256"] = "a" * 64
    original = json.loads(json.dumps(wire))
    result = probe.project(wire)
    assert wire == original and path.read_bytes() == raw
    assert len(calls) == 1 and result["credential_external_SHA_change_only"] is changed
    expected = json.loads(json.dumps(wire["inputs"]))
    expected["credential"]["sha256"] = hashlib.sha256(raw).hexdigest()
    assert result["inputs"] == expected
    assert calls[0][2] not in json.dumps(result)
    assert result["credential_contents_exported"] is False
    assert result["credential_claims_not_authority"] is True
    assert result["host_writes"] == result["CNI_execution"] == 0
    assert result["allocation_fence_or_return_authority"] is False


@pytest.mark.parametrize(
    "kind",
    [
        "config",
        "ELF",
        "inode",
        "owner",
        "mode",
        "bytes",
        "bool",
        "extra",
        "path",
        "boot",
        "principal",
        "endpoint",
        "CA",
    ],
)
def test_mismatch_never_reaches_authenticated_projection(tmp_path, monkeypatch, kind):
    wire, path, _, calls = fixture(tmp_path, monkeypatch)
    if kind == "config":
        wire["inputs"]["config"]["sha256"] = "a" * 64
    elif kind == "ELF":
        wire["inputs"]["binaries"]["calico"]["sha256"] = "a" * 64
    elif kind == "extra":
        wire["inputs"]["credential"]["unexpected"] = 0
    elif kind == "bool":
        wire["inputs"]["credential"]["bytes"] = True
    elif kind in {"inode", "owner", "mode", "bytes"}:
        wire["inputs"]["credential"][kind] += 1
    elif kind == "path":
        wire["inputs"]["credential"]["path"] = str(path.with_name("foreign"))
    elif kind == "boot":
        wire["boot_id"] = str(uuid4())
    elif kind == "principal":
        wire["principal"] = "system:serviceaccount:kube-system:other"
    elif kind == "endpoint":
        wire["endpoint"] = "https://10.43.0.2:443"
    else:
        probe.CA.write_bytes(b"foreign-CA")
    with pytest.raises(ValueError):
        probe.project(wire)
    assert calls == []


@pytest.mark.parametrize(
    "suffix",
    [
        "exec: command\n",
        "auth-provider: provider\n",
        "insecure-skip-tls-verify: true\n",
        "token: duplicate\n",
        "client-key-data: private\n",
    ],
)
def test_credential_plugins_duplicates_or_private_key_are_rejected(tmp_path, monkeypatch, suffix):
    wire, path, raw, calls = fixture(tmp_path, monkeypatch)
    path.write_bytes(raw + suffix.encode())
    wire["inputs"]["credential"]["bytes"] = path.stat().st_size
    with pytest.raises(ValueError):
        probe.project(wire)
    assert calls == []


def test_TLS_denial_cannot_publish_changed_SHA(tmp_path, monkeypatch):
    wire, _, _, _ = fixture(tmp_path, monkeypatch)
    wire["inputs"]["credential"]["sha256"] = "a" * 64

    def denied(*_):
        raise ValueError("TLS-denied-fixture")

    monkeypatch.setattr(probe, "authenticate", denied)
    with pytest.raises(ValueError):
        probe.project(wire)
    assert wire["inputs"]["credential"]["sha256"] == "a" * 64


@pytest.mark.parametrize("kind", ["credential", "CA", "boot", "config"])
def test_post_TLS_change_preserves_bytes_but_refuses_projection(tmp_path, monkeypatch, kind):
    wire, path, raw, _ = fixture(tmp_path, monkeypatch)

    def changed(*_):
        target = {"credential": path, "CA": probe.CA, "boot": probe.BOOT, "config": probe.CONFIG}[
            kind
        ]
        target.write_bytes(b"changed-during-TLS")

    monkeypatch.setattr(probe, "authenticate", changed)
    with pytest.raises(ValueError):
        probe.project(wire)
    if kind == "credential":
        assert path.read_bytes() != raw  # never auto-restored/repaired


def test_named_credential_symlink_not_followed(tmp_path, monkeypatch):
    wire, path, _, calls = fixture(tmp_path, monkeypatch)
    original = path.with_name("original")
    path.rename(original)
    path.symlink_to(original)
    with pytest.raises((ValueError, OSError)):
        probe.project(wire)
    assert calls == []


@pytest.mark.parametrize(
    "case", ["redirect", "denied", "wrong-subject", "oversize", "malformed", "duplicate", "lost"]
)
def test_native_TLS_response_failure_closes_original_connection(monkeypatch, case):
    principal = "system:serviceaccount:kube-system:canal"
    correct = json.dumps(dict(status=dict(userInfo=dict(username=principal)))).encode()
    response = {
        "wrong-subject": b'{"status":{"userInfo":{"username":"other"}}}',
        "oversize": b" " * 65537,
        "malformed": b"not-json",
        "duplicate": b'{"status":{},"status":{}}',
    }.get(case, correct)
    observed = []

    class Reply:
        status = {"redirect": 302, "denied": 403}.get(case, 201)

        def read(self, maximum):
            assert maximum == 65537
            return response

    class Connection:
        def __init__(self, host, port, **kw):
            assert (host, port, kw["timeout"]) == ("10.43.0.1", 443, 15)

        def request(self, method, path, **kw):
            assert method == "POST" and path.endswith("/selfsubjectreviews")
            assert kw["headers"]["Authorization"] == "Bearer fixture-credential"
            observed.append("one-native-request")

        def getresponse(self):
            if case == "lost":
                raise OSError("fixture-response-loss")
            return Reply()

        def close(self):
            observed.append("closed")

    monkeypatch.setattr(probe.ssl, "create_default_context", lambda **_: object())
    monkeypatch.setattr(probe.http.client, "HTTPSConnection", Connection)
    with pytest.raises((ValueError, OSError, ProtocolError)):
        probe.authenticate(
            "https://10.43.0.1:443", b"fixture-public-CA", "fixture-credential", principal
        )
    assert observed == ["one-native-request", "closed"]  # no redirect/resend


@pytest.mark.parametrize("expiration", [True, 0])
def test_boolean_or_expired_claim_refuses_before_TLS(tmp_path, monkeypatch, expiration):
    wire, path, raw, calls = fixture(tmp_path, monkeypatch)
    payload = (
        base64.urlsafe_b64encode(json.dumps(dict(sub=wire["principal"], exp=expiration)).encode())
        .decode()
        .rstrip("=")
    )
    rewritten = re.sub(
        rb"token: .*\n", ("token: fixture." + payload + ".signature\n").encode(), raw
    )
    path.write_bytes(rewritten)
    wire["inputs"]["credential"]["bytes"] = len(rewritten)
    with pytest.raises(ValueError):
        probe.project(wire)
    assert calls == []
