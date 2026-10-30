"""Real private files/fresh PG; declared node/device/native authority is TEST."""

import copy
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform_agent import runtime_allocation_material as core
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_sandbox_service import BundleParentPin
from gpu_platform_evidence import canonical
from gpu_platform_evidence.release_authority import REGISTRATION_PROFILES as PROFILES
from test_allocation_authority_provider import source_registration
from test_runtime_allocation_material import APIOpener, files


@pytest.fixture(params=("allocation", *PROFILES))
def rotation(request, tmp_path):
    kind = "allocation" if request.param == "allocation" else "release"
    _, registered = source_registration(str(uuid4()), str(uuid4()))
    template = registered["registration"]
    del template["public_key"]
    if kind == "release":
        template.update(profile=PROFILES[request.param], capabilities=[request.param])
    parent = tmp_path / "parent"
    parent.mkdir(mode=0o700)
    first = dict(
        profile=core._profile(kind),
        parent=str(parent),
        parent_pin=asdict(BundleParentPin.capture(str(parent))),
        registration=registered,
        project_id=str(PROJECT),
        reason="TEST FIRST source, not native authority",
    )
    old = core._prepare(first, kind)["material"]
    prior, _, _ = core._load(old, kind)
    following = copy.deepcopy(first)
    following.update(profile=core._rotation_profile(kind), previous_registration=prior)
    following["registration"]["registration"].update(
        epoch=str(uuid4()), revision=2, build_digest="b" * 64, authority_binding="c" * 64
    )
    return kind, following, old


def test_explicit_rotation_reopens_and_preserves_first_material(rotation):
    kind, declaration, old = rotation
    original = files(old)
    prepared = core._prepare(declaration, kind)
    assert core._show(prepared["material"], kind) == prepared
    registered, request, token = core._load(prepared["material"], kind)
    prior = declaration["previous_registration"]["registration"]
    current = registered["registration"]
    assert current["source_id"] == prior["source_id"]
    assert current["epoch"] != prior["epoch"] and current["public_key"] != prior["public_key"]
    assert request["revision"] == 1 and current["revision"] == 2
    assert files(prepared["material"])["private.key"] != original["private.key"]
    assert token.encode() != original["source.token"]
    assert files(old) == original
    assert token not in canonical(prepared).decode()
    assert not prepared["current_registration_verified"]
    assert not any(
        prepared[k] for k in ("execution_enabled", "release_verified", "accounting_eligible")
    )
    with pytest.raises(core.AllocationMaterialError):
        core._prepare(declaration, kind)
    assert files(old) == original


@pytest.mark.parametrize(
    "mutation",
    (
        "legacy_profile",
        "missing_previous",
        "different_source",
        "same_epoch",
        "old_revision",
        "bool_revision",
        "previous_revision_ahead",
        "public_template",
        "different_capability",
    ),
)
def test_bad_rotation_has_no_new_leaf_or_secret(rotation, mutation):
    kind, declaration, old = rotation
    original = files(old)
    value = copy.deepcopy(declaration)
    r = value["registration"]["registration"]
    previous = value["previous_registration"]["registration"]
    if mutation == "legacy_profile":
        value["profile"] = core._profile(kind)
    elif mutation == "missing_previous":
        del value["previous_registration"]
    elif mutation == "different_source":
        previous["source_id"] = str(uuid4())
    elif mutation == "same_epoch":
        r["epoch"] = previous["epoch"]
    elif mutation == "old_revision":
        r["revision"] = 1
    elif mutation == "bool_revision":
        r["revision"] = True
    elif mutation == "previous_revision_ahead":
        previous["revision"] = 3
    elif mutation == "public_template":
        r["public_key"] = previous["public_key"]
    else:
        previous["capabilities"] = ["allocation_authority" if kind == "release" else "launch_fence"]
    with pytest.raises(core.AllocationMaterialError):
        core._prepare(value, kind)
    assert list(Path(declaration["parent"]).iterdir()) == [Path(old["directory"])]
    assert files(old) == original


def test_rotation_single_creator_and_pinned_previous_tamper(rotation):
    kind, declaration, old = rotation
    original = files(old)

    def create(_):
        try:
            return core._prepare(declaration, kind)
        except core.AllocationMaterialError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        accepted = [v for v in pool.map(create, range(8)) if v is not None]
    assert len(accepted) == 1
    pinned = copy.deepcopy(accepted[0]["material"])
    pinned["previous_registration"]["registration"]["build_digest"] = "d" * 64
    with pytest.raises(core.AllocationMaterialError):
        core._show(pinned, kind)
    assert files(old) == original


@pytest.mark.parametrize("stop_after", ("private.key", "material.json"))
def test_rotation_process_loss_keeps_original_and_never_regenerates(rotation, tmp_path, stop_after):
    kind, declaration, old = rotation
    original = files(old)
    config = tmp_path / "rotation.json"
    config.write_bytes(canonical(declaration))
    config.chmod(0o600)
    script = """
import json,os,sys
from gpu_platform_agent import runtime_allocation_material as c
original=c._write
def stopped(fd,name,raw):
 original(fd,name,raw)
 if name==sys.argv[3]:os._exit(91)
c._write=stopped
c._prepare(json.load(open(sys.argv[1])),sys.argv[2])
"""
    p = subprocess.run(
        [sys.executable, "-B", "-c", script, str(config), kind, stop_after],
        capture_output=True,
        timeout=30,
    )
    assert p.returncode == 91 and p.stdout == p.stderr == b""
    roots = [p for p in Path(declaration["parent"]).iterdir() if str(p) != old["directory"]]
    assert len(roots) == 1
    retained = {p.name: p.read_bytes() for p in roots[0].iterdir()}
    with pytest.raises(core.AllocationMaterialError):
        core._prepare(declaration, kind)
    assert retained == {p.name: p.read_bytes() for p in roots[0].iterdir()}
    assert files(old) == original
    if stop_after == core.NAME:
        manifest = json.loads(retained[core.NAME])
        pinned = {k: v for k, v in manifest.items() if k != "files"}
        pinned["manifest_sha256"] = hashlib.sha256(retained[core.NAME]).hexdigest()
        assert not core._show(pinned, kind)["current_registration_verified"]


def test_central_rotation_loss_stale_cas_revocation_and_gap_revision(
    rotation, h, tmp_path, monkeypatch
):
    kind, declaration, old = rotation
    old_bytes = files(old)
    opener = APIOpener(h)
    operator = tmp_path / "operator.token"
    operator.write_text(h.operator)
    operator.chmod(0o600)

    def remote(domain, server, token, **options):
        return AuthorityRemote(domain, server, token, opener=opener, **options)

    monkeypatch.setattr(core, "AuthorityRemote", remote)
    transport = dict(
        server="http://127.0.0.1", token_file=str(operator), ca_file=None, ca_sha256=None
    )
    core._register(dict(material=old, transport=transport), kind)
    new = core._prepare(declaration, kind)["material"]
    current_bytes = files(new)
    value = dict(material=new, transport=transport)
    opener.lost = True
    with pytest.raises(core.AllocationMaterialError):
        core._register(value, kind)
    result = core._register(value, kind)
    assert result["current_registration_verified"] and core._register(value, kind) == result
    posts = [p for p in opener.requests if p[0] == "POST"]
    assert posts[1] == posts[2] == posts[3]
    assert files(old) == old_bytes and files(new) == current_bytes
    prior_token = old_bytes["source.token"].decode()
    assert (
        h.client.get(
            f"/internal/v1/{kind}-authority-registration",
            headers={"Authorization": "Bearer " + prior_token},
        ).status_code
        == 401
    )
    competing = copy.deepcopy(declaration)
    competing["registration"]["registration"]["epoch"] = str(uuid4())
    competing_material = core._prepare(competing, kind)["material"]
    with pytest.raises(core.AllocationMaterialError):
        core._register(dict(material=competing_material, transport=transport), kind)
    r = declaration["registration"]["registration"]
    revoked = h.client.post(
        f"/api/v1/{kind}-authority-sources/{r['source_id']}:revoke",
        json={"project_id": h.project, "reason": "TEST revoke"},
        headers={
            "Authorization": "Bearer " + h.operator,
            "If-Match": '"2"',
            "Idempotency-Key": "TEST-rotation-revoke",
        },
    )
    assert revoked.status_code == 200 and revoked.json()["revision"] == 3
    with pytest.raises(core.AllocationMaterialError):
        core._register(value, kind)
    following = copy.deepcopy(declaration)
    following["previous_registration"] = core._load(new, kind)[0]
    following["registration"]["registration"].update(epoch=str(uuid4()), revision=4)
    next_material = core._prepare(following, kind)["material"]
    assert core._register(dict(material=next_material, transport=transport), kind)[
        "current_registration_verified"
    ]
    assert files(old) == old_bytes and files(new) == current_bytes
    with h.db.uow() as u:
        rows = u.conn.execute(
            f"SELECT revision,body FROM control.{kind}_authority_registrations "
            "WHERE source_id=%s ORDER BY revision",
            (r["source_id"],),
        ).fetchall()
        assert [row["revision"] for row in rows] == [1, 2, 4]
        assert rows[0]["body"] == declaration["previous_registration"]
        for table in ("usage_intervals", "ledger", "reservations", f"{kind}_authority_sessions"):
            assert u.conn.execute(f"SELECT count(*) AS n FROM control.{table}").fetchone()["n"] == 0
    operator.write_text(h.token)
    with pytest.raises(core.AllocationMaterialError):
        core._register(dict(material=next_material, transport=transport), kind)


def test_third_epoch_response_loss_preserves_two_prior_roots_and_has_no_runtime_facts(
    rotation, h, tmp_path, monkeypatch
):
    kind, declaration, first = rotation
    opener = APIOpener(h)
    operator = tmp_path / "operator.token"
    operator.write_text(h.operator)
    operator.chmod(0o600)

    def remote(domain, server, token, **options):
        return AuthorityRemote(domain, server, token, opener=opener, **options)

    monkeypatch.setattr(core, "AuthorityRemote", remote)
    transport = dict(
        server="http://127.0.0.1", token_file=str(operator), ca_file=None, ca_sha256=None
    )
    core._register(dict(material=first, transport=transport), kind)
    second = core._prepare(declaration, kind)["material"]
    core._register(dict(material=second, transport=transport), kind)
    preserved = [(root, files(root)) for root in (first, second)]
    third_declaration = copy.deepcopy(declaration)
    third_declaration["previous_registration"] = core._load(second, kind)[0]
    third_declaration["registration"]["registration"].update(
        epoch=str(uuid4()), revision=3, build_digest="d" * 64, authority_binding="e" * 64
    )
    third_declaration["registration"]["registration"]["scope"]["boot_id"] = str(uuid4())
    third = core._prepare(third_declaration, kind)["material"]
    preserved.append((third, files(third)))
    value = dict(material=third, transport=transport)
    opener.lost = True
    with pytest.raises(core.AllocationMaterialError):
        core._register(value, kind)
    result = core._register(value, kind)
    assert core._register(value, kind) == result and result["current_registration_verified"]
    assert not any(
        result[key] for key in ("execution_enabled", "release_verified", "accounting_eligible")
    )
    registered, request, token = core._load(third, kind)
    assert request["revision"] == 2 and registered["registration"]["revision"] == 3
    posts = [p for p in opener.requests if p[0] == "POST"]
    assert posts[-3] == posts[-2] == posts[-1]
    source_id = registered["registration"]["source_id"]
    for root in (first, second):
        prior_token = core._load(root, kind)[2]
        response = h.client.get(
            f"/internal/v1/{kind}-authority-registration",
            headers={"Authorization": "Bearer " + prior_token},
        )
        assert response.status_code == 401
    competing = copy.deepcopy(third_declaration)
    competing["registration"]["registration"]["epoch"] = str(uuid4())
    stale = core._prepare(competing, kind)["material"]
    with pytest.raises(core.AllocationMaterialError):
        core._register(dict(material=stale, transport=transport), kind)
    assert core._register(value, kind) == result
    assert all(files(root) == original for root, original in preserved)
    assert token not in canonical(result).decode()
    with h.db.uow() as u:
        rows = u.conn.execute(
            f"SELECT revision,body FROM control.{kind}_authority_registrations "
            "WHERE source_id=%s ORDER BY revision",
            (source_id,),
        ).fetchall()
        assert [row["revision"] for row in rows] == [1, 2, 3]
        assert rows[0]["body"] == declaration["previous_registration"]
        assert rows[1]["body"] == third_declaration["previous_registration"]
        assert rows[2]["body"] == registered
        for table in ("usage_intervals", "ledger", "reservations", f"{kind}_authority_sessions"):
            assert u.conn.execute(f"SELECT count(*) AS n FROM control.{table}").fetchone()["n"] == 0
