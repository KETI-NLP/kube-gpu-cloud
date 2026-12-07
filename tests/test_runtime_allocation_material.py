"""Real private /tmp custody and fresh /tmp PostgreSQL; native identity is TEST."""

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
from gpu_platform_agent import runtime_allocation_material as material
from gpu_platform_agent import runtime_allocation_source_install as install
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_allocation_source import PROFILE, RuntimeAllocationSource
from gpu_platform_agent.runtime_sandbox_service import BundleParentPin
from gpu_platform_evidence import canonical
from test_allocation_authority_provider import source_registration
from test_observation_remote import tls_origin as tls_origin  # noqa: F401


@pytest.fixture
def declared(tmp_path):
    _, registered = source_registration(str(uuid4()), str(uuid4()))
    del registered["registration"]["public_key"]
    parent = tmp_path / "parent"
    parent.mkdir(mode=0o700)
    return {
        "profile": material.PROFILE,
        "parent": str(parent),
        "parent_pin": asdict(BundleParentPin.capture(str(parent))),
        "registration": registered,
        "project_id": str(uuid4()),
        "reason": "TEST isolated source",
    }


def files(pinned):
    return {f.name: f.read_bytes() for f in Path(pinned["directory"]).iterdir()}


def test_enrolled_volume_after_device_renumbering(declared):
    pinned = material.prepare(declared)["material"]
    _, request, _ = material._load(pinned)
    path = Path(pinned["directory"]) / material.NAME
    manifest = json.loads(path.read_bytes())
    for field in ("parent_pin", "directory_pin"):
        manifest[field]["device"] += 1
        pinned[field] = manifest[field].copy()
    path.write_bytes(canonical(manifest))
    pinned["manifest_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(ValueError):
        material._load(pinned)
    receipt = hashlib.sha256(canonical(request)).hexdigest()
    assert material._load(pinned, enrolled_volume_request_sha256=receipt)[1] == request
    with pytest.raises(ValueError):
        material._load(pinned, enrolled_volume_request_sha256="0" * 64)
    pinned["directory_pin"]["inode"] += 1
    with pytest.raises(ValueError):
        material._load(pinned, enrolled_volume_request_sha256=receipt)


@pytest.mark.parametrize("scoped", [False, True])
def test_driver_public_key_is_bound_to_allocation_source_registration(declared, scoped):
    driver_key = "12" * 32
    declared["registration"]["dra_public_key"] = driver_key
    if scoped:
        declared["registration"]["serving_scope"] = dict(
            deployment_id=str(uuid4()), scope_id=str(uuid4())
        )
    prepared = material.prepare(declared)
    registered, request, _ = material._load(prepared["material"])
    if scoped:
        assert registered["serving_scope"] == declared["registration"]["serving_scope"]
    assert registered["dra_public_key"] == driver_key
    assert registered["registration"]["public_key"] != driver_key
    assert request["values"]["registration"] == registered


def test_fresh_private_material_reopens_without_network_or_native_grant(declared):
    result = material.prepare(declared)
    pinned = result["material"]
    assert result == material.show(pinned)
    assert result["pending_first_allocation"] and not result["current_registration_verified"]
    assert not any(
        result[k] for k in ("accounting_eligible", "release_verified", "execution_enabled")
    )
    assert set(files(pinned)) == {*material.FILES, material.NAME}
    assert all(f.stat().st_mode & 0o777 == 0o600 for f in Path(pinned["directory"]).iterdir())
    registered, request, token = material._load(pinned)
    assert request["values"]["registration"] == registered
    assert request["values"]["token_hash"] == hashlib.sha256(token.encode()).hexdigest()
    assert token not in canonical(result).decode()
    assert files(pinned)["private.key"].hex() not in canonical(result).decode()
    before = files(pinned)
    with pytest.raises(material.AllocationMaterialError):
        material.prepare(declared)
    assert files(pinned) == before


@pytest.mark.parametrize(
    "field,bad",
    [
        ("profile", "bad"),
        ("extra", True),
        ("parent", "relative"),
        ("parent_pin.owner", -1),
        ("parent_pin.inode", True),
        ("reason", ""),
        ("reason", "x" * 501),
        ("reason", 1),
        ("project_id", "bad"),
        ("registration.registration.revision", 2),
        ("registration.registration.revision", True),
        ("registration.registration.public_key", "0" * 64),
        ("registration.registration.scope.boot_id", "bad"),
        ("registration.registration.revoked", True),
        ("registration.registration.capabilities", ["physical_release"]),
    ],
)
def test_bad_prepare_creates_no_leaf(declared, field, bad):
    value = copy.deepcopy(declared)
    target = value
    for part in field.split(".")[:-1]:
        target = target[part]
    target[field.split(".")[-1]] = bad
    with pytest.raises(material.AllocationMaterialError):
        material.prepare(value)
    assert list(Path(declared["parent"]).iterdir()) == []


def test_single_creator_race_preserves_one_keyset(declared):
    def run(_):
        try:
            return material.prepare(declared)
        except material.AllocationMaterialError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(run, range(16)))
    accepted = [r for r in results if r is not None]
    assert len(accepted) == 1
    assert material.show(accepted[0]["material"]) == accepted[0]
    assert len(list(Path(declared["parent"]).iterdir())) == 1


@pytest.mark.parametrize("name", (*material.FILES, material.NAME))
@pytest.mark.parametrize("failure", ("write", "fsync"))
def test_partial_failure_is_retained_and_never_regenerated(declared, monkeypatch, name, failure):
    original = material._write

    def broken(fd, filename, raw):
        if filename == name:
            if failure == "fsync":
                original(fd, filename, raw)
            raise OSError("TEST secret must not escape")
        original(fd, filename, raw)

    with monkeypatch.context() as m:
        m.setattr(material, "_write", broken)
        with pytest.raises(
            material.AllocationMaterialError, match="^RuntimeAllocationMaterialRejected$"
        ):
            material.prepare(declared)
    roots = list(Path(declared["parent"]).iterdir())
    assert len(roots) == 1
    before = {f.name: f.read_bytes() for f in roots[0].iterdir()}
    with pytest.raises(material.AllocationMaterialError):
        material.prepare(declared)
    assert {f.name: f.read_bytes() for f in roots[0].iterdir()} == before


@pytest.mark.parametrize("name", (*material.FILES, material.NAME))
@pytest.mark.parametrize("mutation", ("bytes", "mode", "symlink", "hardlink"))
def test_changed_private_material_is_rejected(declared, name, mutation):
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
    before = {f.name: f.lstat().st_ino for f in p.parent.iterdir()}
    with pytest.raises(material.AllocationMaterialError):
        material.show(pinned)
    assert {f.name: f.lstat().st_ino for f in p.parent.iterdir()} == before


@pytest.mark.parametrize("which", ("parent", "directory"))
def test_path_replacement_is_rejected_with_original_bytes_retained(declared, which):
    pinned = material.prepare(declared)["material"]
    p = Path(pinned[which])
    before = files(pinned)
    p.rename(p.with_name(p.name + "-original"))
    p.mkdir(mode=0o700)
    with pytest.raises(material.AllocationMaterialError):
        material.show(pinned)
    assert p.is_dir() and not list(p.iterdir())
    original = (
        p.with_name(p.name + "-original")
        if which == "directory"
        else p.with_name(p.name + "-original") / Path(pinned["directory"]).name
    )
    assert {f.name: f.read_bytes() for f in original.iterdir()} == before


def test_prepare_parent_replacement_race_retains_partial_root(declared, monkeypatch):
    original = material.generate

    def replace():
        p = Path(declared["parent"])
        p.rename(p.with_name("old-parent"))
        p.mkdir(mode=0o700)
        return original()

    monkeypatch.setattr(material, "generate", replace)
    with pytest.raises(material.AllocationMaterialError):
        material.prepare(declared)
    assert not list(Path(declared["parent"]).iterdir())
    assert len(list(Path(declared["parent"]).with_name("old-parent").iterdir())) == 1


class APIResponse:
    def __init__(self, response):
        self.response = response

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self, maximum):
        return self.response.content


class APIOpener:
    def __init__(self, h):
        self.h, self.lost, self.requests = h, False, []

    def open(self, request, timeout):
        headers = dict(request.header_items())
        self.requests.append((request.get_method(), request.full_url, headers, request.data))
        response = self.h.client.request(
            request.get_method(), request.full_url, headers=headers, content=request.data
        )
        if response.status_code != 200:
            raise RuntimeError("TEST HTTP " + str(response.status_code))
        if self.lost and request.get_method() == "POST":
            self.lost = False
            raise OSError("TEST accepted response lost")
        return APIResponse(response)


def connected(declared, h, tmp_path, monkeypatch):
    declared["project_id"] = h.project
    pinned = material.prepare(declared)["material"]
    operator = tmp_path / "operator.token"
    operator.write_text(h.operator)
    operator.chmod(0o600)
    opener = APIOpener(h)

    def remote(kind, server, token, **options):
        return AuthorityRemote(kind, server, token, opener=opener, **options)

    monkeypatch.setattr(material, "AuthorityRemote", remote)
    monkeypatch.setattr(install, "AuthorityRemote", remote)
    return dict(
        material=pinned,
        transport=dict(
            server="http://127.0.0.1", token_file=str(operator), ca_file=None, ca_sha256=None
        ),
    ), opener


def test_central_response_loss_replay_then_existing_first_loader(
    declared, h, tmp_path, monkeypatch
):
    value, opener = connected(declared, h, tmp_path, monkeypatch)
    before = files(value["material"])
    opener.lost = True
    with pytest.raises(material.AllocationMaterialError):
        material.register(value)
    result = material.register(value)
    assert result["current_registration_verified"]
    assert material.register(value) == result
    posts = [r for r in opener.requests if r[0] == "POST"]
    assert len(posts) == 3 and posts[0] == posts[1] == posts[2]
    assert files(value["material"]) == before
    registered, _, _ = material._load(value["material"])
    r = registered["registration"]
    root = value["material"]["directory"]
    source = dict(
        profile=PROFILE,
        directory=declared["parent"]
        + "/allocation-source-"
        + r["source_id"].replace("-", "")
        + "-"
        + r["epoch"].replace("-", ""),
        registration_file=root + "/registration.json",
        registration_sha256=result["registration_digest"],
        key_file=root + "/private.key",
        session_id=str(uuid4()),
        max_age_us=30_000_000,
        transport=value["transport"] | {"token_file": root + "/source.token"},
    )
    installed = install.initialize(
        dict(
            profile=install.PROFILE,
            parent=declared["parent"],
            parent_pin=declared["parent_pin"],
            source=source,
        )
    )
    assert installed["retained"] == installed["acknowledged"] == 0
    policy = json.loads(Path(source["directory"], install.NAME).read_bytes())
    opened_source = RuntimeAllocationSource(policy)
    try:
        opened_source.current()
        assert opened_source.box.status()["retained"] == 0
    finally:
        opened_source.close()
    with h.db.uow() as unit:
        row = unit.conn.execute(
            "SELECT count(*) FROM control.allocation_authority_sources"
        ).fetchone()
        assert tuple(row.values()) == (1,)
        assert (
            unit.conn.execute(
                "SELECT count(*) AS n FROM control.allocation_authority_sessions"
            ).fetchone()["n"]
            == 0
        )
        assert (
            unit.conn.execute("SELECT count(*) AS n FROM control.usage_intervals").fetchone()["n"]
            == 0
        )


def test_central_replay_rechecks_operator_authority(declared, h, tmp_path, monkeypatch):
    value, opener = connected(declared, h, tmp_path, monkeypatch)
    material.register(value)
    Path(value["transport"]["token_file"]).write_text(h.token)
    before = files(value["material"])
    with pytest.raises(material.AllocationMaterialError):
        material.register(value)
    assert files(value["material"]) == before
    assert len([r for r in opener.requests if r[0] == "POST"]) == 2


def test_central_revoked_source_does_not_turn_replay_into_current(
    declared, h, tmp_path, monkeypatch
):
    value, _ = connected(declared, h, tmp_path, monkeypatch)
    material.register(value)
    registered, _, _ = material._load(value["material"])
    response = h.client.post(
        "/api/v1/allocation-authority-sources/"
        + registered["registration"]["source_id"]
        + ":revoke",
        json={"project_id": h.project, "reason": "TEST revoke"},
        headers={
            "Authorization": "Bearer " + h.operator,
            "If-Match": '"1"',
            "Idempotency-Key": "TEST-revoke-material",
        },
    )
    assert response.status_code == 200
    with pytest.raises(material.AllocationMaterialError):
        material.register(value)


def test_material_replacement_after_central_acceptance_is_rejected(
    declared, h, tmp_path, monkeypatch
):
    value, opener = connected(declared, h, tmp_path, monkeypatch)
    original = opener.open

    def changed(request, timeout):
        response = original(request, timeout)
        if request.get_method() == "POST":
            Path(value["material"]["directory"], "source.token").write_text("0" * 64)
        return response

    opener.open = changed
    with pytest.raises(material.AllocationMaterialError):
        material.register(value)
    assert len(opener.requests) == 1


def test_cli_restart_show_and_secret_free_failure(declared, tmp_path):
    config = tmp_path / "prepare.json"
    config.write_bytes(canonical(declared))
    config.chmod(0o600)
    argv = [sys.executable, "-B", "-m", material.__name__]
    first = subprocess.run(argv + ["--prepare", str(config)], capture_output=True, timeout=30)
    assert first.returncode == 0 and first.stderr == b""
    pinned = json.loads(first.stdout)["material"]
    config.write_bytes(canonical(pinned))
    second = subprocess.run(argv + ["--show", str(config)], capture_output=True, timeout=30)
    assert second.returncode == 0 and first.stdout == second.stdout
    config.write_bytes(canonical(declared))
    rejected = subprocess.run(argv + ["--prepare", str(config)], capture_output=True, timeout=30)
    assert rejected.returncode == 2 and rejected.stdout == b""
    assert rejected.stderr == b"RuntimeAllocationMaterialRejected\n"


@pytest.mark.parametrize("stop_after", ("private.key", "material.json"))
def test_creator_process_loss_preserves_durable_bytes_without_reprepare(
    declared, tmp_path, stop_after
):
    config = tmp_path / "creator.json"
    config.write_bytes(canonical(declared))
    config.chmod(0o600)
    script = """
import json,os,sys
from gpu_platform_agent import runtime_allocation_material as m
original=m._write
def stopped(fd,name,raw):
    original(fd,name,raw)
    if name==sys.argv[2]: os._exit(91)
m._write=stopped
m.prepare(json.load(open(sys.argv[1])))
"""
    child = subprocess.run(
        [sys.executable, "-B", "-c", script, str(config), stop_after],
        capture_output=True,
        timeout=30,
    )
    assert child.returncode == 91 and child.stdout == child.stderr == b""
    roots = list(Path(declared["parent"]).iterdir())
    assert len(roots) == 1
    before = {f.name: f.read_bytes() for f in roots[0].iterdir()}
    with pytest.raises(material.AllocationMaterialError):
        material.prepare(declared)
    assert {f.name: f.read_bytes() for f in roots[0].iterdir()} == before
    if stop_after == material.NAME:
        manifest = json.loads(before[material.NAME])
        pinned = {k: v for k, v in manifest.items() if k != "files"}
        pinned["manifest_sha256"] = hashlib.sha256(before[material.NAME]).hexdigest()
        assert material.show(pinned)["pending_first_allocation"]


@pytest.mark.parametrize(
    "changed",
    ("revoked", "accounting_eligible", "release_verified", "digest", "catalog", "current"),
)
def test_mismatching_central_response_or_nonempty_catalog_is_not_accepted(
    declared, h, tmp_path, monkeypatch, changed
):
    value, opener = connected(declared, h, tmp_path, monkeypatch)
    original = opener.open

    def mismatched(request, timeout):
        response = original(request, timeout)
        body = response.response.json()
        if request.get_method() == "POST" and changed in {
            "revoked",
            "accounting_eligible",
            "release_verified",
        }:
            body[changed] = True
        elif request.get_method() == "POST" and changed == "digest":
            body["registration_digest"] = "0" * 64
        elif request.full_url.endswith("-sessions") and changed == "catalog":
            body = {"items": [{"session_id": str(uuid4())}]}
        elif request.full_url.endswith("-registration") and changed == "current":
            body["current_registration"] = False
        response.response._content = canonical(body)
        return response

    opener.open = mismatched
    before = files(value["material"])
    with pytest.raises(material.AllocationMaterialError):
        material.register(value)
    assert files(value["material"]) == before


@pytest.mark.parametrize(
    "changed",
    ("extra", "operator_equals_source", "operator_in_material", "missing_operator", "bad_origin"),
)
def test_bad_registration_transport_does_not_contact_central(
    declared, h, tmp_path, monkeypatch, changed
):
    value, opener = connected(declared, h, tmp_path, monkeypatch)
    if changed == "extra":
        value["transport"]["Authorization"] = "bad"
    elif changed == "operator_equals_source":
        Path(value["transport"]["token_file"]).write_text(material._load(value["material"])[2])
    elif changed == "operator_in_material":
        value["transport"]["token_file"] = value["material"]["directory"] + "/source.token"
    elif changed == "missing_operator":
        Path(value["transport"]["token_file"]).unlink()
    else:
        value["transport"]["server"] = "http://external.invalid"
    before = files(value["material"])
    with pytest.raises(material.AllocationMaterialError):
        material.register(value)
    assert not opener.requests and files(value["material"]) == before


def test_management_reuses_real_pinned_tls_host_sni_without_redirect(tls_origin):
    url, ca, state = tls_origin
    state["TEST_protocol"] = lambda method, path, body: (200, {"revision": 1})
    remote = AuthorityRemote(
        "allocation",
        url,
        "scoped-token",
        ca_file=str(ca),
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        connect_address="127.0.0.1",
    )
    assert remote.register_source({"TEST": True}, 0, "TEST-cas") == {"revision": 1}
    assert state["requests"] == [
        ("POST", "/api/v1/allocation-authority-sources", url.removeprefix("https://"))
    ]
    assert state["sni"] == ["observation.pilot.test"]
    state["TEST_protocol"] = lambda method, path, body: (302, {})
    with pytest.raises(RuntimeError, match="Authority HTTP 302"):
        remote.register_source({"TEST": True}, 0, "TEST-cas")
    assert len(state["requests"]) == 2


def test_scoped_enrollment_replay_retains_material_and_rejects_changed_input(declared, tmp_path):
    from runpy import run_path

    prepare_request = run_path(
        str(
            Path(__file__).resolve().parents[1]
            / "deploy/nvidia-dra-allocator/enrollment/prepare.py"
        )
    )["prepare_request"]
    request = {k: declared[k] for k in ("project_id", "registration", "reason")}
    request["node"] = "worker-one"
    request["registration"].update(
        dra_public_key="24" * 32,
        serving_scope=dict(deployment_id=str(uuid4()), scope_id=str(uuid4())),
    )
    boot = request["registration"]["registration"]["scope"]["boot_id"]
    parent = tmp_path / "custody"
    with pytest.raises(ValueError, match="NodeIdentityChanged"):
        prepare_request(request, parent, boot, "worker-two")
    assert not parent.exists()
    first = prepare_request(request, parent, boot, request["node"])
    assert first == prepare_request(request, parent, boot, request["node"])
    (leaf,) = parent.iterdir()
    assert (leaf / "private.key").read_bytes().hex() not in canonical(first).decode()
    assert (leaf / "source.token").read_text() not in canonical(first).decode()
    changed = copy.deepcopy(request)
    changed["registration"]["serving_scope"]["scope_id"] = str(uuid4())
    with pytest.raises(ValueError, match="OriginalRegistrationChanged"):
        prepare_request(changed, parent, boot, request["node"])
    assert first == prepare_request(request, parent, boot, request["node"])
