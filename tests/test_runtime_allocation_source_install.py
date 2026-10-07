"""Actual /tmp files/SQLite/TLS/API/PG; source registration/device authority TEST only."""

import copy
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
from gpu_platform_agent import runtime_allocation_source_install as install
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_allocation_source import PROFILE, RuntimeAllocationSource
from gpu_platform_agent.runtime_sandbox_service import BundleParentPin
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import signed
from test_allocation_authority_provider import source_registration
from test_allocation_outbox import value as snapshot
from test_authority_source_transport import management_headers, source_headers
from test_observation_remote import tls_origin as tls_origin
from test_runtime_allocation_head_api import APITransport
from test_user_serving_metering import metered_user as metered_user


def current(registered):
    return dict(
        registration=registered,
        registration_digest=digest(registered),
        current_registration=True,
        accounting_eligible=False,
        release_verified=False,
        execution_enabled=False,
    )


@pytest.fixture
def declared(tmp_path, tls_origin):
    key, registered = source_registration(str(uuid4()), str(uuid4()))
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
    leaf = "allocation-source-" + UUID(r["source_id"]).hex + "-" + UUID(r["epoch"]).hex
    url, ca, state = tls_origin
    state["TEST_protocol"] = lambda method, path, body: (
        (200, current(registered)) if path.endswith("-registration") else (200, {"items": []})
    )
    source = dict(
        profile=PROFILE,
        directory=str(parent / leaf),
        registration_file=str(tmp_path / "registration"),
        registration_sha256=digest(registered),
        key_file=str(tmp_path / "key"),
        session_id=str(uuid4()),
        max_age_us=30_000_000,
        transport=dict(
            server=url,
            ca_file=str(ca),
            ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
            token_file=str(tmp_path / "token"),
            connect_address="127.0.0.1",
        ),
    )
    return (
        dict(
            profile=install.PROFILE,
            parent=str(parent),
            parent_pin=asdict(BundleParentPin.capture(str(parent))),
            source=source,
        ),
        registered,
        key,
        state,
    )


def declaration(value):
    return json.loads(Path(value["source"]["directory"], install.NAME).read_bytes())


def retained(value):
    p = Path(value["source"]["directory"])
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in p.iterdir() if f.is_file()}


def test_fresh_only_empty_source_reopens_same_policy_without_positive_head(declared):
    value, registered, _, state = declared
    result = install.initialize(value)
    assert result["retained"] == result["acknowledged"] == 0 and result["pending_first_allocation"]
    policy = declaration(value)
    assert digest(policy) == result["source_declaration_sha256"]
    assert policy["session_id"] == value["source"]["session_id"]
    source = RuntimeAllocationSource(policy)
    try:
        source.current()
        assert source.head_inputs.box is source.box and source.box.registered == registered
        assert source.box.status()["retained"] == 0
    finally:
        source.close()
    assert len(state["requests"]) == 4 and all(m == "GET" for m, *_ in state["requests"])
    assert not any(
        result[k] for k in ("accounting_eligible", "release_verified", "execution_enabled")
    )
    before = retained(value)
    with pytest.raises(install.AllocationSourceInstallError):
        install.initialize(value)
    assert retained(value) == before


@pytest.mark.parametrize(
    "part,bad",
    [
        ("profile", "bad"),
        ("extra", True),
        ("parent", "relative"),
        ("parent_pin", dict(device=True, inode=1, owner=0, mode=0o40700)),
        ("source.session_id", "bad"),
        ("source.max_age_us", 0),
        ("source.callback", "TEST"),
        ("source.directory_pin", {}),
    ],
)
def test_closed_invalid_input_before_any_IO(declared, monkeypatch, part, bad):
    value, *_ = declared
    if part.startswith("source."):
        value["source"][part.split(".")[1]] = bad
    else:
        value[part] = bad
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("unexpected IO"))
    with pytest.raises(install.AllocationSourceInstallError):
        install.initialize(value)


@pytest.mark.parametrize("damage", ["key", "registration", "leaf", "parent_pin", "parent_symlink"])
def test_local_pin_key_or_scope_mismatch_before_creation(declared, damage):
    value, _, _, state = declared
    if damage == "key":
        Path(value["source"]["key_file"]).write_bytes(bytes(32))
    elif damage == "registration":
        value["source"]["registration_sha256"] = "0" * 64
    elif damage == "leaf":
        value["source"]["directory"] += "-other"
    elif damage == "parent_pin":
        value["parent_pin"]["inode"] += 1
    else:
        parent = Path(value["parent"])
        parent.rename(parent.with_name("original"))
        parent.symlink_to(parent.with_name("original"), target_is_directory=True)
    with pytest.raises(install.AllocationSourceInstallError):
        install.initialize(value)
    assert state["requests"] == []


@pytest.mark.parametrize(
    "damage", ["auth", "registration", "digest", "positive", "integer", "history", "unknown"]
)
def test_current_central_mismatch_or_existing_history_never_rebased(declared, damage):
    value, registered, _, state = declared

    def protocol(method, path, body):
        assert method == "GET" and body is None
        if damage == "auth":
            return 401, {}
        if path.endswith("-registration"):
            result = current(registered)
            if damage == "registration":
                result["registration"] = copy.deepcopy(registered)
                result["registration"]["registration"]["revision"] += 1
            if damage == "digest":
                result["registration_digest"] = "0" * 64
            if damage == "positive":
                result["execution_enabled"] = True
            if damage == "integer":
                result["current_registration"] = 1
            if damage == "unknown":
                result["unknown"] = True
            return 200, result
        return 200, {"items": [dict(session_id=str(uuid4()), maximum_sequence=1)]}

    state["TEST_protocol"] = protocol
    with pytest.raises(install.AllocationSourceInstallError):
        install.initialize(value)
    assert not Path(value["source"]["directory"]).exists()


@pytest.mark.parametrize("kind", ["allocation", "release"])
@pytest.mark.parametrize("change", ["rotate", "revoke"])
def test_public_registration_read_is_source_private_current_and_has_no_grants(
    h, metered_user, kind, change
):
    from test_release_authority import source_registration as release_registration

    _, registered = (
        source_registration(str(uuid4()), str(uuid4()))
        if kind == "allocation"
        else release_registration(metered_user, "physical_release", 0)
    )
    registered["registration"]["scope"]["cluster_uid"] = metered_user["binding"]["cluster_uid"]
    token = "TEST-source-" + uuid4().hex
    plural = kind + "-authority-sources"
    endpoint = "/internal/v1/" + kind + "-authority-registration"
    body = dict(
        project_id=h.project,
        registration=registered,
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        reason="TEST read custody",
    )
    assert (
        h.client.post(
            "/api/v1/" + plural, json=body, headers=management_headers(h, "TEST-current-register")
        ).status_code
        == 200
    )
    reply = h.client.get(endpoint, headers=source_headers(token))
    assert reply.status_code == 200 and reply.json() == current(registered)
    assert (
        "token_hash" not in reply.text
        and "tenant_id" not in reply.text
        and "project_id" not in reply.text
    )
    for bad in ("wrong-TEST-source", h.token, h.operator):
        assert h.client.get(endpoint, headers=source_headers(bad)).status_code == 401
    assert h.client.get(endpoint).status_code == 401
    source_id = registered["registration"]["source_id"]
    if change == "revoke":
        result = h.client.post(
            "/api/v1/" + plural + "/" + source_id + ":revoke",
            json=dict(project_id=h.project, reason="TEST retire"),
            headers=management_headers(h, "TEST-current-revoke", 1),
        )
    else:
        _, rotated = (
            source_registration(str(uuid4()), str(uuid4()))
            if kind == "allocation"
            else release_registration(metered_user, "physical_release", 0)
        )
        rotated["registration"].update(source_id=source_id, revision=2)
        rotated["registration"]["scope"] = registered["registration"]["scope"]
        new_token = "TEST-next-" + uuid4().hex
        result = h.client.post(
            "/api/v1/" + plural,
            json=dict(
                body,
                registration=rotated,
                token_hash=hashlib.sha256(new_token.encode()).hexdigest(),
            ),
            headers=management_headers(h, "TEST-current-rotate", 1),
        )
        assert h.client.get(endpoint, headers=source_headers(new_token)).json() == current(rotated)
    assert result.status_code == 200
    assert h.client.get(endpoint, headers=source_headers(token)).status_code == 401


@pytest.mark.parametrize(
    "after", ["revoke", "sessions", "key", "registration", "token", "parent", "directory"]
)
def test_change_after_outbox_creation_retains_partial_and_never_repairs(declared, after):
    value, registered, _, state = declared
    reads = [0]
    renamed = []

    def protocol(method, path, body):
        if path.endswith("-registration"):
            reads[0] += 1
            if reads[0] == 2:
                if after == "revoke":
                    return 401, {}
                if after in {"key", "registration", "token"}:
                    p = (
                        Path(
                            value["source"][
                                {
                                    "key": "key_file",
                                    "registration": "registration_file",
                                    "token": "transport",
                                }[after]
                            ]
                        )
                        if after != "token"
                        else Path(value["source"]["transport"]["token_file"])
                    )
                    p.write_bytes(bytes(32) if after == "key" else b"TEST changed")
                if after in {"parent", "directory"}:
                    p = Path(value["parent"] if after == "parent" else value["source"]["directory"])
                    original = p.with_name(p.name + "-retained")
                    p.rename(original)
                    p.mkdir(mode=0o700)
                    renamed.append(original)
            return 200, current(registered)
        return 200, {
            "items": [dict(session_id=str(uuid4()), maximum_sequence=1)]
        } if after == "sessions" and reads[0] >= 2 else {"items": []}

    state["TEST_protocol"] = protocol
    with pytest.raises(install.AllocationSourceInstallError):
        install.initialize(value)
    original = (
        renamed[0] / Path(value["source"]["directory"]).name
        if after == "parent"
        else renamed[0]
        if renamed
        else Path(value["source"]["directory"])
    )
    assert (original / "allocation.sqlite").exists() and not (original / install.NAME).exists()
    before = hashlib.sha256((original / "allocation.sqlite").read_bytes()).hexdigest()
    # Same original policy cannot retry through a substituted path or partial leaf.
    with pytest.raises(install.AllocationSourceInstallError):
        install.initialize(value)
    assert hashlib.sha256((original / "allocation.sqlite").read_bytes()).hexdigest() == before


@pytest.mark.parametrize("loss", [1, 2, 3, 4])
def test_fsync_loss_is_closed_and_partial_never_overwritten(declared, monkeypatch, loss):
    value, *_ = declared
    original = os.fsync
    calls = [0]

    def sync(fd):
        calls[0] += 1
        if calls[0] == loss:
            raise OSError("TEST secret must never escape")
        return original(fd)

    monkeypatch.setattr(os, "fsync", sync)
    with pytest.raises(install.AllocationSourceInstallError) as result:
        install.initialize(value)
    assert str(result.value) == "RuntimeAllocationSourceInitializeRejected"
    before = retained(value)
    monkeypatch.setattr(os, "fsync", original)
    with pytest.raises(install.AllocationSourceInstallError):
        install.initialize(value)
    assert retained(value) == before


def test_sixteen_creators_publish_exactly_one_original_empty_root(declared):
    value, *_ = declared

    def attempt(_):
        try:
            return install.initialize(value)
        except install.AllocationSourceInstallError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(attempt, range(16)))
    assert sum(r is not None for r in results) == 1
    before = retained(value)
    source = RuntimeAllocationSource(declaration(value))
    source.close()
    assert retained(value) == before


def child_args():
    import gpu_platform_agent

    if Path(gpu_platform_agent.__file__).is_relative_to(sys.prefix):
        return [sys.executable, "-I", "-B"], dict(os.environ)
    repo = Path(__file__).resolve().parents[1]
    return [sys.executable, "-B"], dict(
        os.environ,
        PYTHONPATH=os.pathsep.join(str(p / "src") for p in (repo / "packages").iterdir()),
    )


def test_original_process_exit_then_cli_restart_keeps_partial(declared, tmp_path):
    value, *_ = declared
    p = tmp_path / "initialize.json"
    p.write_bytes(canonical(value))
    p.chmod(0o600)
    args, env = child_args()
    code = "import json,os,sys; from gpu_platform_agent import runtime_allocation_source_install as i; i.os.fsync=lambda fd:os._exit(73); i.initialize(json.load(open(sys.argv[1])))"
    proc = subprocess.run([*args, "-c", code, str(p)], env=env, capture_output=True, timeout=20)
    assert proc.returncode == 73 and Path(value["source"]["directory"]).is_dir()
    before = retained(value)
    restarted = subprocess.run(
        [
            *args,
            "-m",
            "gpu_platform_agent.runtime_allocation_source_install",
            "--initialize",
            str(p),
        ],
        env=env,
        capture_output=True,
        timeout=20,
    )
    assert restarted.returncode == 1 and restarted.stdout == b""
    assert restarted.stderr.strip() == b"RuntimeAllocationSourceInitializeRejected"
    assert retained(value) == before


def test_official_module_CLI_first_install_and_retry_never_print_private_inputs(declared, tmp_path):
    value, _, key, _ = declared
    p = tmp_path / "private-config.json"
    p.write_bytes(canonical(value))
    p.chmod(0o600)
    args, env = child_args()
    command = [
        *args,
        "-m",
        "gpu_platform_agent.runtime_allocation_source_install",
        "--initialize",
        str(p),
    ]
    first = subprocess.run(command, env=env, capture_output=True, timeout=20)
    assert first.returncode == 0 and first.stderr == b""
    result = json.loads(first.stdout)
    assert result["source_declaration_sha256"] == digest(declaration(value))
    assert result["retained"] == 0 and not result["execution_enabled"]
    assert key.encode() not in first.stdout and b"scoped-token" not in first.stdout
    before = retained(value)
    retry = subprocess.run(command, env=env, capture_output=True, timeout=20)
    assert retry.returncode == 1 and retry.stdout == b""
    assert retry.stderr.strip() == b"RuntimeAllocationSourceInitializeRejected"
    assert retained(value) == before


def test_real_central_API_registration_revocation_and_initial_loader(h, declared, monkeypatch):
    value, registered, _, _ = declared
    credential = "scoped-token"
    response = h.client.post(
        "/api/v1/allocation-authority-sources",
        json=dict(
            project_id=h.project,
            registration=registered,
            token_hash=hashlib.sha256(credential.encode()).hexdigest(),
            reason="TEST first source",
        ),
        headers=management_headers(h, "TEST-initialize-register"),
    )
    assert response.status_code == 200
    transport = APITransport(h.client)
    monkeypatch.setattr(
        install,
        "_remote",
        lambda _: AuthorityRemote("allocation", "http://127.0.0.1", credential, opener=transport),
    )
    assert install.initialize(value)["retained"] == 0
    assert len(transport.calls) == 4 and all(method == "GET" for method, _ in transport.calls)
    endpoint = "/internal/v1/allocation-authority-registration"
    assert h.client.get(endpoint, headers=source_headers(credential)).json() == current(registered)
    assert h.client.get(endpoint, headers=h.headers).status_code == 401
    assert h.client.get(endpoint, headers=source_headers(h.operator)).status_code == 401
    sid = registered["registration"]["source_id"]
    before = retained(value)
    assert (
        h.client.post(
            "/api/v1/allocation-authority-sources/" + sid + ":revoke",
            json=dict(project_id=h.project, reason="TEST revoke before first allocation"),
            headers=management_headers(h, "TEST-initialize-revoke", 1),
        ).status_code
        == 200
    )
    assert h.client.get(endpoint, headers=source_headers(credential)).status_code == 401
    with pytest.raises(install.AllocationSourceInstallError):
        install.initialize(value)
    assert retained(value) == before


def test_existing_central_snapshot_prevents_lost_root_reinitialization(
    h, declared, monkeypatch, metered_user
):
    value, registered, key, _ = declared
    credential = "scoped-token"
    assert (
        h.client.post(
            "/api/v1/allocation-authority-sources",
            json=dict(
                project_id=h.project,
                registration=registered,
                token_hash=hashlib.sha256(credential.encode()).hexdigest(),
                reason="TEST existing history",
            ),
            headers=management_headers(h, "TEST-prior-source"),
        ).status_code
        == 200
    )
    item = snapshot(registered, session=value["source"]["session_id"])
    item["allocation"].update(
        group_id=str(metered_user["group"]["id"]),
        attempt_id=str(metered_user["group"]["attempt_id"]),
    )
    assert (
        h.client.post(
            "/internal/v1/allocation-authority-snapshots",
            json=signed(key, registered, item),
            headers=source_headers(credential),
        ).status_code
        == 200
    )
    port = APITransport(h.client)
    monkeypatch.setattr(
        install,
        "_remote",
        lambda _: AuthorityRemote("allocation", "http://127.0.0.1", credential, opener=port),
    )
    with pytest.raises(install.AllocationSourceInstallError):
        install.initialize(value)
    assert not Path(value["source"]["directory"]).exists()
