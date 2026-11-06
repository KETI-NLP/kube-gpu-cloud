"""Real local TLS/files, synthetic registrations; never actual pilot authority."""

import copy
import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_source_transport as module
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical, digest
from test_allocation_authority_provider import source_registration
from test_observation_remote import tls_origin as tls_origin  # noqa: F401
from test_runtime_allocation_source_install import child_args, current


@pytest.fixture(params=["allocation", "release"])
def existing(request, tmp_path, tls_origin):
    kind = request.param
    key, registration = source_registration(str(uuid4()), str(uuid4()))
    if kind == "release":
        registration["registration"].update(
            profile="operational-release-v1", capabilities=["operational_release"]
        )
    root = tmp_path / "original"
    root.mkdir(mode=0o700)
    # Nonempty original history must never be opened as SQLite or reconstructed.
    (root / "retained.raw").write_bytes(b"TEST original nonzero raw\x00" * 20)
    for name, raw in (
        ("key", bytes.fromhex(key)),
        ("registration", canonical(registration)),
        ("token", b"scoped-token"),
    ):
        (tmp_path / name).write_bytes(raw)
        (tmp_path / name).chmod(0o600)
    url, ca, state = tls_origin
    state["TEST_protocol"] = lambda _method, path, _body: (
        (200, current(registration))
        if path.endswith("-registration")
        else (200, {"items": [dict(session_id=str(uuid4()), maximum_sequence=7)]})
    )
    source = dict(
        profile="gpu-platform-runtime-" + kind + "-source/v1",
        directory=str(root),
        directory_pin=vars(DirectoryPin.capture(str(root))),
        registration_file=str(tmp_path / "registration"),
        registration_sha256=digest(registration),
        key_file=str(tmp_path / "key"),
        transport=dict(
            server=url,
            ca_file=str(ca),
            ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
            token_file=str(tmp_path / "token"),
            connect_address="127.0.0.2",  # former Pod, not contacted
        ),
    )
    if kind == "allocation":
        source.update(session_id=str(uuid4()), max_age_us=30000000)
    return kind, source, registration, key, state


def prepare(fixture, **kwargs):
    kind, source, registered, _, _ = fixture
    options = dict(
        expected_inputs_sha256=digest(source),
        expected_scope=registered["registration"]["scope"],
        connect_address="127.0.0.1",
    )
    return module.prepare(kind, source, **(options | kwargs))


def retained(source):
    parent = Path(source["directory"]).parent
    return {str(p): p.read_bytes() for p in parent.rglob("*") if p.is_file()}


def test_current_TLS_detached_inputs_only_no_history_or_live_retarget(existing):
    _, source, r, key, state = existing
    original = copy.deepcopy(source)
    before = retained(source)
    report = prepare(existing)
    expected = copy.deepcopy(source)
    expected["transport"]["connect_address"] = "127.0.0.1"
    assert report["source_inputs"] == expected and source == original
    assert report["source_id"] == r["registration"]["source_id"]
    assert report["central_session_count"] == 1 and report["new_lifetime_only"]
    assert all(
        report[k] is False
        for k in (
            "source_files_written",
            "live_source_retargeted",
            "outbox_opened",
            "accounting_eligible",
            "release_verified",
            "execution_enabled",
        )
    )
    assert [p.rsplit("-", 1)[1] for _, p, _ in state["requests"]] == [
        "registration",
        "sessions",
        "registration",
    ]
    assert all(m == "GET" for m, *_ in state["requests"])
    assert key.encode() not in canonical(report) and b"scoped-token" not in canonical(report)
    assert retained(source) == before


@pytest.mark.parametrize("fault", ["scope", "hash", "address", "HTTP", "extra", "root"])
def test_invalid_independent_inputs_rejected_before_network(existing, fault):
    _, source, r, _, state = existing
    options = {}
    if fault == "scope":
        options["expected_scope"] = r["registration"]["scope"] | dict(boot_id=str(uuid4()))
    elif fault == "hash":
        options["expected_inputs_sha256"] = "f" * 64
    elif fault == "address":
        options["connect_address"] = "some-other-host.invalid"
    elif fault == "HTTP":
        source["transport"].update(server="http://localhost", ca_file=None, ca_sha256=None)
        source["transport"].pop("connect_address")
    elif fault == "extra":
        source["live_source"] = True
    else:
        source["directory_pin"]["inode"] += 1
    with pytest.raises(module.SourceTransportPreparationError):
        prepare(existing, **options)
    assert state["requests"] == []


@pytest.mark.parametrize("when", [1, 3])
@pytest.mark.parametrize("fault", ["revoked", "missing", "identity", "grant"])
def test_no_cached_registration_or_grant_on_remote_failure(existing, when, fault):
    _, source, r, _, state = existing
    calls = []

    def protocol(_method, path, _body):
        calls.append(path)
        if path.endswith("-sessions"):
            return 200, {"items": []}
        value = current(r)
        if len(calls) == when:
            if fault in {"revoked", "missing"}:
                return (401 if fault == "revoked" else 404), {}
            value["registration_digest" if fault == "identity" else "execution_enabled"] = (
                "f" * 64 if fault == "identity" else True
            )
        return 200, value

    state["TEST_protocol"] = protocol
    before = retained(source)
    with pytest.raises(module.SourceTransportPreparationError):
        prepare(existing)
    assert len(calls) == when and retained(source) == before


@pytest.mark.parametrize("field", ["key_file", "registration_file", "token_file", "ca_file"])
def test_concurrent_file_replacement_or_loss_is_not_repaired(existing, field):
    _, source, r, _, state = existing
    path = Path(source[field] if field in source else source["transport"][field])
    old = path.with_name(path.name + "-original")

    def protocol(_m, endpoint, _b):
        if endpoint.endswith("-sessions"):
            path.rename(old)
            path.write_bytes(old.read_bytes())
            path.chmod(0o600)
            return 200, {"items": []}
        return 200, current(r)

    state["TEST_protocol"] = protocol
    with pytest.raises(module.SourceTransportPreparationError):
        prepare(existing)
    assert len(state["requests"]) == 2 and path.read_bytes() == old.read_bytes()


@pytest.mark.parametrize(
    "catalog", [None, {}, {"items": None}, {"items": [None]}, {"items": [], "grant": True}]
)
def test_malformed_catalog_never_means_empty_or_current(existing, catalog):
    _, _, r, _, state = existing
    state["TEST_protocol"] = lambda _m, p, _b: (
        (200, current(r)) if p.endswith("-registration") else (200, catalog)
    )
    with pytest.raises(module.SourceTransportPreparationError):
        prepare(existing)
    assert len(state["requests"]) == 2


def test_parallel_preparation_and_process_restart_only_repeat_GETs(existing, tmp_path):
    kind, source, r, _, state = existing
    # Avoid random catalog entries when comparing two independent readers.
    state["TEST_protocol"] = lambda _m, p, _b: (
        (200, current(r)) if p.endswith("-registration") else (200, {"items": []})
    )
    config = tmp_path / "source.json"
    config.write_bytes(canonical(source))
    config.chmod(0o600)
    before = retained(source)
    with ThreadPoolExecutor(max_workers=2) as pool:
        reports = list(pool.map(lambda _: prepare(existing), range(2)))
    assert reports[0] == reports[1]
    args, env = child_args()
    command = [
        *args,
        "-m",
        module.__name__,
        "--kind",
        kind,
        "--source",
        str(config),
        "--inputs-sha256",
        digest(source),
        "--scope-json",
        json.dumps(r["registration"]["scope"]),
        "--connect-address",
        "127.0.0.1",
    ]
    for _ in range(2):
        result = subprocess.run(command, env=env, capture_output=True, timeout=20)
        assert result.returncode == 0 and result.stderr == b""
        assert json.loads(result.stdout) == reports[0]
    assert len(state["requests"]) == 12 and retained(source) == before
    config.write_bytes(b'{"secret":"TEST must not print"}')
    result = subprocess.run(command, env=env, capture_output=True, timeout=20)
    assert result.returncode == 1 and result.stdout == b""
    assert result.stderr.strip() == b"SourceTransportPreparationRejected"


@pytest.mark.parametrize("field", ["key_file", "registration_file", "token_file", "ca_file"])
@pytest.mark.parametrize("fault", ["missing", "symlink", "hardlink", "public"])
def test_original_file_custody_loss_precedes_remote_IO(existing, field, fault):
    _, source, _, _, state = existing
    path = Path(source[field] if field in source else source["transport"][field])
    if fault == "public":
        path.chmod(0o666)
    elif fault == "hardlink":
        os.link(path, path.with_name(path.name + "-alias"))
    else:
        moved = path.with_name(path.name + "-original")
        path.rename(moved)
        if fault == "symlink":
            path.symlink_to(moved)
    with pytest.raises(module.SourceTransportPreparationError):
        prepare(existing)
    assert state["requests"] == []


@pytest.mark.parametrize("fault", ["CA", "source-memory", "directory"])
def test_TLS_failure_or_input_change_does_not_publish_a_replacement(existing, fault):
    _, source, r, _, state = existing
    if fault == "CA":
        source["transport"]["ca_sha256"] = "f" * 64

    def protocol(_method, endpoint, _body):
        if endpoint.endswith("-sessions"):
            if fault == "source-memory":
                source["transport"]["connect_address"] = "127.0.0.3"
            elif fault == "directory":
                path = Path(source["directory"])
                path.rename(path.with_name("original-preserved"))
                path.mkdir(mode=0o700)
            return 200, {"items": []}
        return 200, current(r)

    state["TEST_protocol"] = protocol
    with pytest.raises(module.SourceTransportPreparationError):
        prepare(existing)
    assert len(state["requests"]) == (0 if fault == "CA" else 2)


def test_no_descriptor_leak_on_read_failure(existing, monkeypatch):
    count = len(os.listdir("/proc/self/fd"))
    monkeypatch.setattr(module, "_registered", lambda *_: (_ for _ in ()).throw(OSError("TEST")))
    for _ in range(10):
        with pytest.raises(module.SourceTransportPreparationError):
            prepare(existing)
    assert len(os.listdir("/proc/self/fd")) == count
