"""Fresh local source/FIRST/real TLS/PG tests, not actual fence/GPU acceptance."""

import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from gpu_platform_agent import runtime_allocation_source_install as engine
from gpu_platform_agent import runtime_release_source_install as install
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_release_source import (
    PROFILE,
    ReleaseSourceError,
    RuntimeReleaseSource,
)
from gpu_platform_agent.runtime_sandbox_service import BundleParentPin
from gpu_platform_evidence import canonical, digest
from test_authority_source_transport import management_headers
from test_observation_remote import tls_origin as tls_origin  # noqa: F401
from test_quota_accounting import query
from test_release_authority import allocation, release_fact, source_registration
from test_release_outbox_existing import declared as declared  # noqa: F401
from test_runtime_allocation_head_api import APITransport
from test_runtime_allocation_source_install import current
from test_user_serving_metering import metered_user as metered_user  # noqa: F401


@pytest.fixture
def prepared(tmp_path, declared, tls_origin):
    _, key, registered, item = declared
    for name, raw in (
        ("key", bytes.fromhex(key)),
        ("registration", canonical(registered)),
        ("token", b"scoped-token"),
    ):
        p = tmp_path / name
        p.write_bytes(raw)
        p.chmod(0o600)
    parent = tmp_path / "parent"
    parent.mkdir(mode=0o700)
    r = registered["registration"]
    url, ca, state = tls_origin
    state["TEST_protocol"] = lambda method, path, body: (
        (200, current(registered)) if path.endswith("-registration") else (200, {"items": []})
    )
    policy = dict(
        profile=PROFILE,
        directory=str(
            parent / ("release-source-" + UUID(r["source_id"]).hex + "-" + UUID(r["epoch"]).hex)
        ),
        registration_file=str(tmp_path / "registration"),
        registration_sha256=digest(registered),
        key_file=str(tmp_path / "key"),
        transport=dict(
            server=url,
            token_file=str(tmp_path / "token"),
            ca_file=str(ca),
            ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
            connect_address="127.0.0.1",
        ),
    )
    value = dict(
        profile=install.PROFILE,
        parent=str(parent),
        parent_pin=asdict(BundleParentPin.capture(str(parent))),
        source=policy,
    )
    return value, registered, key, item, state


def declaration(value):
    return json.loads(Path(value["source"]["directory"], install.NAME).read_bytes())


def retained(value):
    return {
        f.name: f.read_bytes() for f in Path(value["source"]["directory"]).iterdir() if f.is_file()
    }


def test_FIRST_reopens_empty_local_custody_no_remote_grant(prepared, monkeypatch):
    value, registered, _, _, state = prepared
    result = install.initialize(value)
    assert result["pending_first_fact"] and result["retained"] == result["acknowledged"] == 0
    assert "session_id" not in result and not result["settlement_authorized"]
    assert digest(declaration(value)) == result["source_declaration_sha256"]
    assert len(state["requests"]) == 4 and all(m == "GET" for m, *_ in state["requests"])
    before = retained(value)
    with monkeypatch.context() as patch:
        patch.setattr(
            AuthorityRemote, "request", lambda *_a, **_k: pytest.fail("opening must be local")
        )
        source = RuntimeReleaseSource(declaration(value))
        source.current()
        assert source.box.registered == registered and source.box.status()["retained"] == 0
        source.close()
    assert before == retained(value)
    with pytest.raises(install.ReleaseSourceInstallError):
        install.initialize(value)
    assert before == retained(value)


def test_FIRST_single_creator_race(prepared):
    value, *_ = prepared

    def create(_):
        try:
            return install.initialize(value)
        except install.ReleaseSourceInstallError:
            return None

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = [v for v in pool.map(create, range(12)) if v is not None]
    assert len(results) == 1
    source = RuntimeReleaseSource(declaration(value))
    source.current()
    source.close()


@pytest.mark.parametrize("damage", ["profile", "extra", "pin", "key", "digest", "leaf", "symlink"])
def test_reject_before_creation_or_remote_IO(prepared, damage, monkeypatch):
    value, _, _, _, state = prepared
    if damage == "profile":
        value["profile"] = engine.PROFILE
    elif damage == "extra":
        value["source"]["max_age_us"] = 1
    elif damage == "pin":
        value["parent_pin"]["inode"] += 1
    elif damage == "key":
        Path(value["source"]["key_file"]).write_bytes(bytes(32))
    elif damage == "digest":
        value["source"]["registration_sha256"] = "0" * 64
    elif damage == "leaf":
        value["source"]["directory"] += "other"
    else:
        parent = Path(value["parent"])
        parent.rename(parent.with_name("retained"))
        parent.symlink_to(parent.with_name("retained"), target_is_directory=True)
    with pytest.raises(install.ReleaseSourceInstallError):
        install.initialize(value)
    assert state["requests"] == []


@pytest.mark.parametrize(
    "damage", ["auth", "history", "registration", "positive", "integer", "extra"]
)
def test_central_mismatch_never_reconstructs_missing_history(prepared, damage):
    value, registered, _, _, state = prepared

    def protocol(method, path, body):
        assert method == "GET" and body is None
        if damage == "auth":
            return 401, {}
        if path.endswith("-registration"):
            result = current(registered)
            if damage == "registration":
                result["registration_digest"] = "0" * 64
            elif damage == "positive":
                result["execution_enabled"] = True
            elif damage == "integer":
                result["current_registration"] = 1
            elif damage == "extra":
                result["settlement_authorized"] = True
            return 200, result
        return 200, {"items": [dict(session_id=str(uuid4()), maximum_sequence=1)]}

    state["TEST_protocol"] = protocol
    with pytest.raises(install.ReleaseSourceInstallError):
        install.initialize(value)
    assert not Path(value["source"]["directory"]).exists()


@pytest.mark.parametrize("stage", ["outbox", "publication", "post_auth"])
def test_partial_FIRST_is_retained_and_never_regenerated(prepared, stage, monkeypatch):
    value, registered, _, _, state = prepared
    if stage == "outbox":
        monkeypatch.setattr(
            "gpu_platform_agent.release_outbox.ReleaseOutbox.__init__",
            lambda *_a, **_k: (_ for _ in ()).throw(OSError("TEST partial")),
        )
    elif stage == "publication":
        original = os.open

        def lost(path, *a, **k):
            if path == install.NAME:
                raise OSError("TEST publication failed")
            return original(path, *a, **k)

        monkeypatch.setattr(os, "open", lost)
    else:
        calls = 0

        def protocol(method, path, body):
            nonlocal calls
            calls += 1
            if calls > 2:
                return 401, {}
            return (
                (200, current(registered))
                if path.endswith("-registration")
                else (200, {"items": []})
            )

        state["TEST_protocol"] = protocol
    with pytest.raises(install.ReleaseSourceInstallError):
        install.initialize(value)
    before = retained(value)
    with pytest.raises(install.ReleaseSourceInstallError):
        install.initialize(value)
    assert retained(value) == before


@pytest.mark.parametrize(
    "changed",
    [
        "key",
        "registration",
        "token",
        "directory",
        "file",
        "box",
        "remote",
        "pid",
        "closed",
        "domain",
        "destination",
        "policy",
    ],
)
def test_local_custody_current_rejects_replacement(prepared, changed):
    value, *_ = prepared
    install.initialize(value)
    source = RuntimeReleaseSource(declaration(value))
    box = source.box
    try:
        if changed in {"key", "registration", "token"}:
            key = {"key": "key_file", "registration": "registration_file"}
            path = (
                value["source"].get(key.get(changed, ""))
                if changed != "token"
                else value["source"]["transport"]["token_file"]
            )
            Path(path).write_bytes(b"TEST replaced")
        elif changed == "directory":
            p = Path(value["source"]["directory"])
            p.rename(p.with_name("retained"))
            p.mkdir(mode=0o700)
        elif changed == "file":
            p = Path(value["source"]["directory"], "release.sqlite")
            p.rename(p.with_name("retained.sqlite"))
            p.write_bytes(b"")
            p.chmod(0o600)
        elif changed in {"box", "remote"}:
            setattr(source, changed, object())
        elif changed == "pid":
            source.pid += 1
        elif changed == "domain":
            source.remote.kind = "allocation"
        elif changed == "destination":
            source.remote.server = "http://127.0.0.2"
        elif changed == "policy":
            source._value["registration_sha256"] = "0" * 64
        else:
            source.close()
        with pytest.raises(ReleaseSourceError):
            source.current()
        with pytest.raises(ReleaseSourceError):
            source.flush()
    finally:
        box.close()


def test_official_process_FIRST_status_restart_and_duplicate_reject(prepared, tmp_path):
    value, *_ = prepared
    config = tmp_path / "initialize.json"
    config.write_bytes(canonical(value))
    config.chmod(0o600)
    args = [
        sys.executable,
        "-B",
        "-m",
        "gpu_platform_agent.runtime_release_source_install",
        "--initialize",
        str(config),
    ]
    first = subprocess.run(args, capture_output=True)
    assert first.returncode == 0 and json.loads(first.stdout)["pending_first_fact"]
    before = retained(value)
    restarted = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "gpu_platform_agent.runtime_release_source",
            "--source",
            str(Path(value["source"]["directory"], install.NAME)),
        ],
        capture_output=True,
    )
    assert restarted.returncode == 0
    assert json.loads(restarted.stdout)["retained"] == 0 and restarted.stderr == b""
    duplicate = subprocess.run(args, capture_output=True)
    assert duplicate.returncode == 1 and duplicate.stdout == b""
    assert duplicate.stderr == b"RuntimeReleaseSourceInitializeRejected\n"
    assert before == retained(value)


def test_actual_process_death_after_original_outbox_preserves_partial(prepared, tmp_path):
    value, *_ = prepared
    config = tmp_path / "initialize.json"
    config.write_bytes(canonical(value))
    config.chmod(0o600)
    script = """import json, os, sys
from gpu_platform_agent import runtime_allocation_source_install as core
from gpu_platform_agent import runtime_release_source_install as install
original=core._fresh
calls=0
def crash(*args):
    global calls
    calls+=1
    if calls==2: os._exit(91)
    return original(*args)
core._fresh=crash
install.initialize(json.load(open(sys.argv[1])))
"""
    crashed = subprocess.run([sys.executable, "-B", "-c", script, str(config)], capture_output=True)
    assert crashed.returncode == 91
    before = retained(value)
    assert set(before) == {"release.sqlite"}
    with pytest.raises(install.ReleaseSourceInstallError):
        install.initialize(value)
    assert before == retained(value)


def test_real_central_auth_lost_response_restart_and_revoke(h, metered_user, prepared, monkeypatch):
    value, old, _, _, state = prepared
    capability = old["registration"]["capabilities"][0]
    key, registered = source_registration(metered_user, capability, 0)
    Path(value["source"]["key_file"]).write_bytes(bytes.fromhex(key))
    Path(value["source"]["registration_file"]).write_bytes(canonical(registered))
    value["source"]["registration_sha256"] = digest(registered)
    r = registered["registration"]
    value["source"]["directory"] = (
        value["parent"] + "/release-source-" + UUID(r["source_id"]).hex + "-" + UUID(r["epoch"]).hex
    )
    assert (
        h.client.post(
            "/api/v1/release-authority-sources",
            json=dict(
                project_id=h.project,
                registration=registered,
                reason="TEST original release custody",
                token_hash=hashlib.sha256(b"scoped-token").hexdigest(),
            ),
            headers=management_headers(h, "TEST-first-release"),
        ).status_code
        == 200
    )
    calls = APITransport(h.client)

    def factory(t, kind="allocation"):
        return AuthorityRemote("release", "http://127.0.0.1", "scoped-token", opener=calls)

    monkeypatch.setattr(engine, "_remote", factory)
    install.initialize(value)
    source = RuntimeReleaseSource(declaration(value))
    source._destination = (source.remote.kind, source.remote.server, source.remote.connect_address)
    source.remote.http = calls
    fact = release_fact(metered_user, registered, allocation(metered_user, registered, 0))
    source.box.append(fact)
    original = calls.open
    lost = False

    def loss(request, timeout):
        nonlocal lost
        result = original(request, timeout)
        if request.get_method() == "POST" and not lost:
            lost = True
            raise OSError("TEST durable response lost")
        return result

    calls.open = loss
    with pytest.raises(ReleaseSourceError):
        source.flush()
    assert source.box.status()["acknowledged"] == 0
    source.close()
    source = RuntimeReleaseSource(declaration(value))
    source.remote.http = calls
    assert source.flush()["delivered"] == 1
    assert source.flush()["delivered"] == 0
    assert sum(method == "POST" for method, _ in calls.calls) == 1
    assert query(h, "SELECT count(*) n FROM control.release_authority_facts")[0]["n"] == 1
    assert query(h, "SELECT count(*) n FROM control.usage_intervals")[0]["n"] == 0
    assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 0
    assert (
        h.client.post(
            "/api/v1/release-authority-sources/" + r["source_id"] + ":revoke",
            json=dict(project_id=h.project, reason="TEST original revoke"),
            headers=management_headers(h, "TEST-release-revoke", 1),
        ).status_code
        == 200
    )
    with pytest.raises(ReleaseSourceError):
        source.flush()
    source.close()
    assert state["requests"] == []  # TestClient bridge, not actual pilot TLS.
