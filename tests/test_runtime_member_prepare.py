"""Pre-reservation authoring; central/Pod/native positives remain TEST only."""

import base64
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from gpu_platform_agent import runtime_member_compile as module
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent.runtime_gpu_host_execution import inputs
from gpu_platform_agent.runtime_termination_mount import approved_residue, residue
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_wire import message
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_member_compile import case, document


def pending(declaration):
    c = case(declaration)
    doc = deepcopy(document(c))
    member = dict(
        member_selector=doc["execution"].pop("member_selector"),
        pod_name=doc["execution"]["rpc"].pop("pod_name"),
    )
    return doc, member, c


def test_independent_plugin_controls_are_checked_before_future_member_or_IO(
    declaration, monkeypatch
):
    from gpu_platform_agent.runtime_device_plugin_environment import independent_environment

    doc, member, _ = pending(declaration)
    doc["execution"]["gpu"]["runtime_environment"] |= independent_environment(
        dict(gdrcopy_enabled=True, gds_enabled=True, mofed_enabled=True)
    )
    before = canonical(doc)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("RPC"))
    assert canonical(module.prepare_template(doc)) == before
    full = module.complete_template(doc, member)
    assert full["gpu"]["runtime_environment"] == doc["execution"]["gpu"]["runtime_environment"]
    assert canonical(doc) == before


@pytest.mark.parametrize("bad", [None, False, 1, "", "true", "disabled", "all"])
def test_invalid_plugin_controls_rejected_before_writable_startup_or_member_lookup(
    declaration, monkeypatch, bad
):
    doc, _, _ = pending(declaration)
    doc["execution"]["gpu"]["runtime_environment"]["NVIDIA_GDS"] = bad
    before = canonical(doc)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("RPC"))
    with pytest.raises(ValueError):
        module.prepare_template(doc)
    assert canonical(doc) == before


def test_prepare_without_future_identity_IO_or_mutation(declaration, monkeypatch):
    doc, member, c = pending(declaration)
    before = canonical(doc)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("RPC"))
    result = module.prepare_template(doc)
    assert canonical(result) == canonical(doc) == before and result is not doc
    assert (
        "member_selector" not in result["execution"]
        and "pod_name" not in result["execution"]["rpc"]
    )
    assert all(
        result["execution"][section][key] == ""
        for section, key in [
            ("sandbox", "options_base64"),
            ("gpu", "options_base64"),
            ("rpc", "sandbox_opaque_base64"),
            ("rpc", "create_opaque_base64"),
        ]
    )
    result["execution"]["gpu"]["runtime_environment"]["TEST"] = "detached"
    assert canonical(doc) == before
    full = module.complete_template(doc, member)
    assert canonical(full) == canonical(module.compile_member(c[0], **c[1]))


def test_preparation_is_never_a_declaration_or_member_lookup(declaration, monkeypatch):
    doc, member, c = pending(declaration)
    prepared = module.prepare_template(doc)
    remote, queries = c[-2:]
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda *_: pytest.fail("Pod IO"))
    for validate in (resolution.declaration, inputs):
        with pytest.raises(ValueError):
            validate(prepared["execution"])
    with pytest.raises(ValueError):
        resolution.bind_execution(
            prepared["execution"], remote, current=lambda: pytest.fail("current")
        )
    assert queries == []


@pytest.mark.parametrize("field", ["member_selector", "pod_name"])
@pytest.mark.parametrize("value", [None, False, "", {}])
def test_preparation_rejects_even_empty_future_identity_fields(declaration, field, value):
    doc, _, _ = pending(declaration)
    (doc["execution"] if field == "member_selector" else doc["execution"]["rpc"])[field] = value
    with pytest.raises(ValueError):
        module.prepare_template(doc)


@pytest.mark.parametrize(
    "bad",
    [
        "source",
        "permission",
        "native",
        "resource",
        "layout",
        "caller",
        "cluster",
        "Run-metadata",
        "Create-metadata",
        "namespace",
        "CDI",
        "termination",
        "path",
        "extra",
        "bound",
        "recipe",
        "mode",
        "slot",
        "config",
        "prefix",
        "handler",
    ],
)
def test_same_independent_guards_before_reservation_and_again_after_preparation(declaration, bad):
    doc, member, _ = pending(declaration)
    module.prepare_template(doc)
    v = doc["execution"]
    if bad == "source":
        v["source"]["directory_pin"]["owner"] += 1
    elif bad == "permission":
        v["permission"]["token_file"] = v["source"]["transport"]["token_file"]
    elif bad == "native":
        v["native"]["cri"]["no_pivot"] = False
    elif bad == "resource":
        v["allocation_plan"]["cpu"] = True
    elif bad == "layout":
        v["gpu"]["layout"]["directory"] = v["sandbox"]["layout"]["directory"]
    elif bad == "caller":
        v["caller"]["argv_prefix"] = ["relative"]
    elif bad == "cluster":
        v["kubernetes"]["cluster_uid"] = "0" * 36
    elif bad == "Run-metadata":
        doc["sandbox_config"]["metadata"] = {"uid": "future"}
    elif bad == "Create-metadata":
        doc["create_config"]["metadata"] = {"name": "engine"}
    elif bad == "namespace":
        doc["sandbox_config"]["linux"]["security_context"]["namespace_options"]["pid"] = 2
    elif bad == "CDI":
        doc["create_config"]["CDI_devices"][0]["name"] += "foreign"
    elif bad == "termination":
        doc["create_config"]["mounts"][2]["host_path"] = "/future"
    elif bad == "path":
        v["rpc"]["path"] = "relative"
    elif bad == "extra":
        v["factory"] = "foreign"
    elif bad == "bound":
        v["profile"] = v["bound_profile"]
    elif bad == "recipe":
        v["sandbox_member_fields"]["cgroup_driver"] = "cgroupfs"
    elif bad == "mode":
        del v["rpc"]["sandbox_mode"]
    elif bad == "slot":
        v["gpu"]["options_base64"] = "already-filled"
    elif bad == "config":
        doc["runtime_config_base64"] = base64.b64encode(b"invalid").decode()
    elif bad == "prefix":
        doc["prefix"] += "foreign"
    else:
        doc["handler"] = "foreign"
    before = canonical(doc)
    for operation in (
        lambda: module.prepare_template(doc),
        lambda: module.complete_template(doc, member),
    ):
        with pytest.raises(ValueError):
            operation()
        assert canonical(doc) == before


@pytest.mark.parametrize(
    "bad", ["missing", "extra", "cluster", "node", "boot", "rank", "name", "null"]
)
def test_completion_rejects_wrong_selector_without_rewriting_prepared_inputs(declaration, bad):
    doc, member, _ = pending(declaration)
    prepared = module.prepare_template(doc)
    before = canonical(prepared)
    if bad == "missing":
        del member["pod_name"]
    elif bad == "extra":
        member["deadline"] = "future"
    elif bad in {"cluster", "node", "boot"}:
        member["member_selector"][bad + ("_id" if bad == "boot" else "_uid")] = (
            "11111111-1111-1111-1111-111111111111"
        )
    elif bad == "rank":
        member["member_selector"]["rank"] = True
    elif bad == "name":
        member["pod_name"] = "../foreign"
    else:
        member["member_selector"] = None
    with pytest.raises(ValueError):
        module.complete_template(prepared, member)
    assert canonical(prepared) == before


def test_only_blank_termination_policy_has_no_Pod_requirement(declaration):
    doc, _, c = pending(declaration)
    compiled = module._compile_policies(doc["execution"], **c[1])
    rpc = compiled["rpc"]
    raw = base64.b64decode(rpc["create_opaque_base64"])
    assert approved_residue(raw, rpc["termination_mount"]) == raw
    for approved in (True, False):
        with pytest.raises(ValueError):
            residue(raw, rpc["termination_mount"], None, approved=approved)
    value = message("CreateContainerRequest").FromString(raw)
    next(
        m for m in value.config.mounts if m.container_path == "/dev/termination-log"
    ).host_path = "/received"
    with pytest.raises(ValueError):
        approved_residue(value.SerializeToString(deterministic=True), rpc["termination_mount"])


def private(tmp_path, doc, member):
    tmp_path.chmod(0o700)
    for name, value in [("template.json", doc), ("member.json", member)]:
        path = tmp_path / name
        path.write_bytes(canonical(value))
        path.chmod(0o600)
    return tmp_path / "template.json", tmp_path / "member.json"


def test_official_two_phase_CLI_and_restart_no_adoption(declaration, tmp_path):
    doc, member, c = pending(declaration)
    doc["execution"]["gpu"]["runtime_environment"]["TEST_PRIVATE"] = "TEST-not-a-secret"
    c[0]["gpu"]["runtime_environment"]["TEST_PRIVATE"] = "TEST-not-a-secret"
    template, selected = private(tmp_path, doc, member)
    prepared = tmp_path / "prepared.json"
    output = tmp_path / "compiled.json"
    base = [sys.executable, "-I", "-B", "-m", "gpu_platform_agent.runtime_member_compile"]
    commands = [
        base + ["--prepare", "--template", str(template), "--output", str(prepared)],
        base + ["--member", str(selected), "--template", str(prepared), "--output", str(output)],
    ]
    for command in commands:
        first = subprocess.run(command, capture_output=True)
        assert (
            first.returncode == 0 and not first.stderr and b"TEST-not-a-secret" not in first.stdout
        )
        assert json.loads(first.stdout)["published"]
    assert prepared.read_bytes() == canonical(doc)
    assert output.read_bytes() == canonical(module.compile_member(c[0], **c[1]))
    pins = {p: (p.stat().st_ino, p.read_bytes()) for p in (prepared, output)}
    for command in commands:
        retry = subprocess.run(command, capture_output=True)
        assert (
            retry.returncode == 2
            and not retry.stderr
            and json.loads(retry.stdout) == {"error": "RuntimeIndependentMemberCompilationFailed"}
        )
    assert pins == {p: (p.stat().st_ino, p.read_bytes()) for p in pins}


@pytest.mark.parametrize("stage", ["prepare", "complete"])
def test_32_competing_exports_one_original_and_no_partial_outputs(declaration, tmp_path, stage):
    doc, member, _ = pending(declaration)
    template, selected = private(tmp_path, doc, member)
    output = tmp_path / "result.json"
    expected = canonical(doc if stage == "prepare" else module.complete_template(doc, member))

    def export(_):
        try:
            return module.publish(
                str(template),
                str(output),
                **({"prepare": True} if stage == "prepare" else {"member": str(selected)}),
            )
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(export, range(32)))
    assert (
        sum(r is not None for r in results) == 1
        and output.read_bytes() == expected
        and output.stat().st_mode & 0o777 == 0o600
    )
    assert not list(tmp_path.glob(".node-export-*"))


def test_changed_member_custody_fails_before_publishing(declaration, tmp_path, monkeypatch):
    from gpu_platform_agent.runtime_host_owned_command import _Custody

    doc, member, _ = pending(declaration)
    template, selected = private(tmp_path, doc, member)
    output = tmp_path / "result.json"
    original = _Custody.current

    def changed(self):
        selected.chmod(0o644)
        return original(self)

    monkeypatch.setattr(_Custody, "current", changed)
    with pytest.raises(ValueError):
        module.publish(str(template), str(output), member=str(selected))
    assert not output.exists()


@pytest.mark.parametrize("operation", ["prepare", "complete"])
@pytest.mark.parametrize("boundary", ["file", "parent"])
def test_durability_failure_retains_originals_and_never_adopts(
    declaration, tmp_path, monkeypatch, operation, boundary
):
    doc, member, _ = pending(declaration)
    template, selected = private(tmp_path, doc, member)
    output = tmp_path / "result.json"
    kwargs = {"prepare": True} if operation == "prepare" else {"member": str(selected)}
    expected = canonical(doc if operation == "prepare" else module.complete_template(doc, member))
    original = os.fsync
    count = 0

    def fail(fd):
        nonlocal count
        count += 1
        if count == (1 if boundary == "file" else 2):
            raise OSError("TEST disk failure")
        return original(fd)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", fail)
        with pytest.raises(OSError):
            module.publish(str(template), str(output), **kwargs)
    assert template.read_bytes() == canonical(doc) and selected.read_bytes() == canonical(member)
    assert not list(tmp_path.glob(".node-export-*"))
    if boundary == "file":
        assert not output.exists()
    else:
        before = output.stat().st_ino
        assert output.read_bytes() == expected
        with pytest.raises(FileExistsError):
            module.publish(str(template), str(output), **kwargs)
        assert output.stat().st_ino == before and output.read_bytes() == expected


@pytest.mark.parametrize("bad", ["symlink", "public", "unknown", "duplicate"])
def test_member_file_not_coerced_or_adopted(declaration, tmp_path, bad):
    from gpu_platform_agent.journal import ProtocolError

    doc, member, _ = pending(declaration)
    template, selected = private(tmp_path, doc, member)
    output = tmp_path / "result.json"
    if bad == "symlink":
        original = tmp_path / "original.json"
        selected.rename(original)
        selected.symlink_to(original)
    elif bad == "public":
        selected.chmod(0o644)
    elif bad == "unknown":
        selected.write_bytes(canonical(member | {"factory": "received"}))
    else:
        selected.write_bytes(b'{"member_selector":{},"member_selector":{},"pod_name":"TEST"}')
    with pytest.raises((ValueError, OSError, ProtocolError)):
        module.publish(str(template), str(output), member=str(selected))
    assert not output.exists()


def test_completed_export_does_not_skip_current_central_permission(declaration, monkeypatch):
    from gpu_platform_agent.runtime_permission_reader import RuntimePermissionError

    doc, member, c = pending(declaration)
    remote = c[-2]
    queries = []
    compiled = module.complete_template(module.prepare_template(doc), member)

    def revoked(selector, *, current):
        current()
        queries.append(selector)
        raise RuntimePermissionError()

    remote.resolve_member = revoked
    monkeypatch.setattr(
        resolution, "KubernetesHTTPS", lambda *_: pytest.fail("graph before permission")
    )
    with pytest.raises(RuntimePermissionError):
        resolution.bind_execution(compiled, remote, current=lambda: None)
    assert queries == [member["member_selector"]]
