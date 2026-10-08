"""Release credentials reuse real sealed files/CAS; native identity stays TEST."""

import copy
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_allocation_material as core
from gpu_platform_agent import runtime_release_material as material
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_sandbox_service import BundleParentPin
from gpu_platform_evidence import canonical
from gpu_platform_evidence.release_authority import PROFILES
from test_allocation_authority_provider import source_registration
from test_observation_remote import tls_origin as tls_origin  # noqa: F401
from test_runtime_allocation_material import APIOpener, files


@pytest.fixture(params=tuple(PROFILES))
def declared(request, tmp_path):
    _, registered = source_registration(str(uuid4()), str(uuid4()))
    r = registered["registration"]
    del r["public_key"]
    r.update(profile=PROFILES[request.param], capabilities=[request.param])
    parent = tmp_path / "parent"
    parent.mkdir(mode=0o700)
    return dict(
        profile=material.PROFILE,
        parent=str(parent),
        parent_pin=asdict(BundleParentPin.capture(str(parent))),
        registration=registered,
        project_id=str(uuid4()),
        reason="TEST independent release source metadata, NOT native proof",
    )


def test_release_material_preserves_profile_key_domain_and_false_flags(declared):
    result = material.prepare(declared)
    pinned = result["material"]
    assert pinned["directory"].startswith(declared["parent"] + "/release-material-")
    assert result == material.show(pinned)
    assert result["pending_first_fact"] and "pending_first_allocation" not in result
    assert not any(
        result[k]
        for k in (
            "current_registration_verified",
            "accounting_eligible",
            "release_verified",
            "execution_enabled",
            "settlement_authorized",
        )
    )
    registered, request, token = core._load(pinned, "release")
    assert (
        registered["registration"]["capabilities"]
        == declared["registration"]["registration"]["capabilities"]
    )
    assert request["values"]["token_hash"] == hashlib.sha256(token.encode()).hexdigest()
    assert request["idempotency_key"].startswith("release-material-")
    before = files(pinned)
    assert set(before) == {*material.FILES, material.NAME}
    assert token not in canonical(result).decode()
    assert before["private.key"].hex() not in canonical(result).decode()
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in Path(pinned["directory"]).iterdir())
    for run, value in ((material.prepare, declared), (core.prepare, declared), (core.show, pinned)):
        with pytest.raises(ValueError):
            run(value)
    assert before == files(pinned)


@pytest.mark.parametrize(
    "changed", ("profile", "capability", "both", "public_key", "revision", "revoked")
)
def test_invalid_release_template_has_no_effect(declared, changed):
    value = copy.deepcopy(declared)
    r = value["registration"]["registration"]
    if changed == "profile":
        value["profile"] = core.PROFILE
    elif changed == "capability":
        r["capabilities"] = ["allocation_authority"]
    elif changed == "both":
        r["capabilities"].append("physical_release")
    elif changed == "public_key":
        r["public_key"] = "0" * 64
    elif changed == "revision":
        r["revision"] = 2
    else:
        r["revoked"] = True
    with pytest.raises(material.ReleaseMaterialError):
        material.prepare(value)
    assert not list(Path(declared["parent"]).iterdir())


def test_single_release_creator_race(declared):
    def create(_):
        try:
            return material.prepare(declared)
        except material.ReleaseMaterialError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = [r for r in pool.map(create, range(16)) if r is not None]
    assert len(results) == 1
    assert material.show(results[0]["material"]) == results[0]


@pytest.mark.parametrize("name", (*material.FILES, material.NAME))
def test_release_fsync_loss_preserves_partial_material(declared, monkeypatch, name):
    original = core._write

    def loss(fd, filename, raw):
        original(fd, filename, raw)
        if filename == name:
            raise OSError("TEST retained fsync acknowledgement lost, secret must not escape")

    with monkeypatch.context() as patch:
        patch.setattr(core, "_write", loss)
        with pytest.raises(material.ReleaseMaterialError, match="^RuntimeReleaseMaterialRejected$"):
            material.prepare(declared)
    roots = list(Path(declared["parent"]).iterdir())
    assert len(roots) == 1
    before = {p.name: p.read_bytes() for p in roots[0].iterdir()}
    with pytest.raises(material.ReleaseMaterialError):
        material.prepare(declared)
    assert before == {p.name: p.read_bytes() for p in roots[0].iterdir()}


def test_release_and_allocation_share_engine_not_keys_or_profiles(declared):
    r = material.prepare(declared)
    allocation = copy.deepcopy(declared)
    allocation["profile"] = core.PROFILE
    allocation["registration"]["registration"].update(
        profile="allocation-authority-v1", capabilities=["allocation_authority"]
    )
    a = core.prepare(allocation)
    assert files(r["material"])["private.key"] != files(a["material"])["private.key"]
    assert files(r["material"])["source.token"] != files(a["material"])["source.token"]
    assert r["material"]["directory"] != a["material"]["directory"]
    with pytest.raises(material.ReleaseMaterialError):
        material.show(a["material"])
    assert material.show(r["material"]) == r and core.show(a["material"]) == a


@pytest.mark.parametrize("stop_after", ("private.key", "material.json"))
def test_real_process_loss_never_regenerates_release_bytes(declared, tmp_path, stop_after):
    config = tmp_path / "config.json"
    config.write_bytes(canonical(declared))
    config.chmod(0o600)
    script = """
import json,os,sys
from gpu_platform_agent import runtime_allocation_material as c
from gpu_platform_agent import runtime_release_material as m
original=c._write
def stopped(fd,name,raw):
 original(fd,name,raw)
 if name==sys.argv[2]:os._exit(91)
c._write=stopped
m.prepare(json.load(open(sys.argv[1])))
"""
    p = subprocess.run(
        [sys.executable, "-B", "-c", script, str(config), stop_after],
        capture_output=True,
        timeout=30,
    )
    assert p.returncode == 91 and p.stdout == p.stderr == b""
    roots = list(Path(declared["parent"]).iterdir())
    assert len(roots) == 1
    before = {p.name: p.read_bytes() for p in roots[0].iterdir()}
    with pytest.raises(material.ReleaseMaterialError):
        material.prepare(declared)
    assert before == {p.name: p.read_bytes() for p in roots[0].iterdir()}
    if stop_after == material.NAME:
        manifest = json.loads(before[material.NAME])
        pinned = {k: v for k, v in manifest.items() if k != "files"}
        pinned["manifest_sha256"] = hashlib.sha256(before[material.NAME]).hexdigest()
        assert material.show(pinned)["pending_first_fact"]


@pytest.mark.parametrize("name", (*material.FILES, material.NAME))
@pytest.mark.parametrize("mutation", ("bytes", "mode", "symlink", "hardlink"))
def test_changed_release_material_is_retained_and_rejected(declared, name, mutation):
    pinned = material.prepare(declared)["material"]
    p = Path(pinned["directory"], name)
    if mutation == "bytes":
        p.write_bytes(p.read_bytes() + b"x")
    elif mutation == "mode":
        p.chmod(0o640)
    elif mutation == "symlink":
        p.rename(p.with_suffix(".old"))
        p.symlink_to(p.with_suffix(".old"))
    else:
        os.link(p, p.with_suffix(".linked"))
    before = {p.name: p.lstat().st_ino for p in p.parent.iterdir()}
    with pytest.raises(material.ReleaseMaterialError):
        material.show(pinned)
    assert before == {p.name: p.lstat().st_ino for p in p.parent.iterdir()}


def connected(declared, h, tmp_path, monkeypatch):
    declared["project_id"] = h.project
    pinned = material.prepare(declared)["material"]
    operator = tmp_path / "operator.token"
    operator.write_text(h.operator)
    operator.chmod(0o600)
    opener = APIOpener(h)

    def remote(kind, server, token, **options):
        assert kind == "release"
        return AuthorityRemote(kind, server, token, opener=opener, **options)

    monkeypatch.setattr(core, "AuthorityRemote", remote)
    return dict(
        material=pinned,
        transport=dict(
            server="http://127.0.0.1", token_file=str(operator), ca_file=None, ca_sha256=None
        ),
    ), opener


def test_release_central_loss_replay_has_one_registration_and_no_accounting(
    declared, h, tmp_path, monkeypatch
):
    value, opener = connected(declared, h, tmp_path, monkeypatch)
    before = files(value["material"])
    opener.lost = True
    with pytest.raises(material.ReleaseMaterialError):
        material.register(value)
    result = material.register(value)
    assert result["current_registration_verified"]
    assert material.register(value) == result
    posts = [r for r in opener.requests if r[0] == "POST"]
    assert len(posts) == 3 and posts[0] == posts[1] == posts[2]
    assert all(r[1].endswith("/api/v1/release-authority-sources") for r in posts)
    assert files(value["material"]) == before
    with h.db.uow() as u:
        for table, expected in (
            ("release_authority_sources", 1),
            ("release_authority_registrations", 1),
            ("release_authority_sessions", 0),
            ("allocation_authority_sources", 0),
            ("usage_intervals", 0),
            ("ledger", 0),
        ):
            assert (
                u.conn.execute("SELECT count(*) AS n FROM control." + table).fetchone()["n"]
                == expected
            )
        assert (
            u.conn.execute(
                "SELECT count(*) AS n FROM control.audit WHERE action='release-authority.register'"
            ).fetchone()["n"]
            == 1
        )
        assert (
            u.conn.execute(
                "SELECT count(*) AS n FROM control.idempotency WHERE action='release-authority.register'"
            ).fetchone()["n"]
            == 1
        )


@pytest.mark.parametrize(
    "changed", ("operator", "revoke", "capability", "settlement", "catalog", "current")
)
def test_release_replay_rechecks_authority_and_closed_current_response(
    declared, h, tmp_path, monkeypatch, changed
):
    value, opener = connected(declared, h, tmp_path, monkeypatch)
    material.register(value)
    before = files(value["material"])
    if changed == "operator":
        Path(value["transport"]["token_file"]).write_text(h.token)
    elif changed == "revoke":
        r = core._load(value["material"], "release")[0]["registration"]
        response = h.client.post(
            "/api/v1/release-authority-sources/" + r["source_id"] + ":revoke",
            json={"project_id": h.project, "reason": "TEST revoke"},
            headers={
                "Authorization": "Bearer " + h.operator,
                "If-Match": '"1"',
                "Idempotency-Key": "TEST-release-revoke",
            },
        )
        assert response.status_code == 200
    else:
        original = opener.open

        def mismatch(request, timeout):
            response = original(request, timeout)
            body = response.response.json()
            if request.get_method() == "POST" and changed == "capability":
                body["capability"] = "allocation_authority"
            elif request.get_method() == "POST" and changed == "settlement":
                body["settlement_authorized"] = True
            elif request.full_url.endswith("-sessions") and changed == "catalog":
                body = {"items": [{"session_id": str(uuid4())}]}
            elif request.full_url.endswith("-registration") and changed == "current":
                body["current_registration"] = False
            response.response._content = canonical(body)
            return response

        opener.open = mismatch
    with pytest.raises(material.ReleaseMaterialError):
        material.register(value)
    assert files(value["material"]) == before


def test_release_cli_restart_is_secret_free_and_allocation_cli_rejects(declared, tmp_path):
    config = tmp_path / "config.json"
    config.write_bytes(canonical(declared))
    config.chmod(0o600)
    argv = [sys.executable, "-B", "-m", material.__name__]
    p = subprocess.run(argv + ["--prepare", str(config)], capture_output=True, timeout=30)
    assert p.returncode == 0 and not p.stderr
    config.write_bytes(canonical(json.loads(p.stdout)["material"]))
    q = subprocess.run(argv + ["--show", str(config)], capture_output=True, timeout=30)
    assert q.returncode == 0 and q.stdout == p.stdout and not q.stderr
    r = subprocess.run(
        [sys.executable, "-B", "-m", core.__name__, "--show", str(config)],
        capture_output=True,
        timeout=30,
    )
    assert r.returncode == 2 and not r.stdout and r.stderr == b"RuntimeAllocationMaterialRejected\n"
    config.write_bytes(canonical(declared))
    r = subprocess.run(argv + ["--prepare", str(config)], capture_output=True, timeout=30)
    assert r.returncode == 2 and not r.stdout and r.stderr == b"RuntimeReleaseMaterialRejected\n"


def test_release_register_reuses_real_TLS_and_closed_source_currentness(
    declared, tls_origin, tmp_path
):
    url, ca, state = tls_origin
    pinned = material.prepare(declared)["material"]
    registered, _, _ = core._load(pinned, "release")
    registration = registered["registration"]
    state["TEST_credentials"] = {
        ("POST", "/api/v1/release-authority-sources"): "TEST-separate-operator",
        ("GET", "/internal/v1/release-authority-registration"): core._load(pinned, "release")[2],
        ("GET", "/internal/v1/release-authority-sessions"): core._load(pinned, "release")[2],
    }
    operator = tmp_path / "operator.token"
    operator.write_text("TEST-separate-operator")
    operator.chmod(0o600)

    def protocol(method, path, body):
        if method == "POST":
            assert path == "/api/v1/release-authority-sources"
            return 200, dict(
                source_id=registration["source_id"],
                epoch=registration["epoch"],
                revision=1,
                capability=registration["capabilities"][0],
                registration_digest=hashlib.sha256(canonical(registered)).hexdigest(),
                revoked=False,
                accounting_eligible=False,
                release_verified=False,
                settlement_authorized=False,
            )
        if path.endswith("-registration"):
            return 200, dict(
                registration=registered,
                registration_digest=hashlib.sha256(canonical(registered)).hexdigest(),
                current_registration=True,
                accounting_eligible=False,
                release_verified=False,
                execution_enabled=False,
            )
        assert path.endswith("-sessions")
        return 200, {"items": []}

    state["TEST_protocol"] = protocol
    value = dict(
        material=pinned,
        transport=dict(
            server=url,
            token_file=str(operator),
            ca_file=str(ca),
            ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
            connect_address="127.0.0.1",
        ),
    )
    assert material.register(value)["current_registration_verified"]
    assert len(state["requests"]) == 3 and state["sni"] == ["observation.pilot.test"] * 3
    state["TEST_protocol"] = lambda *args: (302, {})
    with pytest.raises(material.ReleaseMaterialError):
        material.register(value)
