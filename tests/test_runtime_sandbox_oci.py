"""Real expected bytes/original store/kernel transport; TEST native/Root rights.

No actual CRI rewrite, runc/pause/OS/GPU or pilot allocation/fence acceptance.
"""

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import fields, replace

import pytest
import test_runtime_sandbox_execution as execution
import test_runtime_sandbox_installation as installation
import test_runtime_sandbox_launch as launch
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxSourceTarget,
)
from gpu_platform_agent.runtime_sandbox_oci import SandboxOCIApproval, SandboxOCIApprovalError
from gpu_platform_agent.systemd_deadline import sandbox_service
from gpu_platform_evidence import canonical

target = execution.target
elf = execution.elf
setup = execution.setup
launch_setup = launch.setup
base = launch.setup
installed_setup = installation.setup
oracle = launch.oracle
original_go_manager = launch.original_go_manager


def approval(s, **changes):
    return SandboxOCIApproval(
        **(
            dict(
                member_sha256=s["original"].target.sha256,
                image_config=s["inputs"]["image_config"],
                network_namespace=s["inputs"]["network_namespace"],
                cpu_milli=s["inputs"]["cpu_milli"],
                memory_bytes=s["inputs"]["memory_bytes"],
                deadline_parent=False,
            )
            | changes
        )
    )


def source(s):
    return SandboxSourceTarget(
        s["original"].target, s["target"].container_id, s["target"].receipt_sha256
    )


def test_pre_CID_constructor_has_no_CID_or_fake_execution_target_and_exact_hash(setup):
    s = setup
    p = approval(s)
    assert not ({"container_id", "receipt_sha256", "spec_sha256"} & {f.name for f in fields(p)})
    assert (
        repr(p)
        == "<gpu_platform_agent.runtime_sandbox_oci.SandboxOCIApproval object at "
        + hex(id(p))
        + ">"
    )
    before = (s["bundle"] / "config.json").read_bytes()
    inode = (s["bundle"] / "config.json").stat().st_ino
    assert p.resolve(source(s), s["original"]) == s["target"].spec_sha256
    assert (s["bundle"] / "config.json").read_bytes() == before
    assert (s["bundle"] / "config.json").stat().st_ino == inode
    assert execution.native_fixture.calls(s["root"]) == []


def test_missing_original_receipt_never_adopts_supplied_source_CID(setup):
    s = setup
    original = s["original"]
    fresh = OriginalSandboxMemberPreparation(
        original.target,
        original.remote,
        original.graph.upstream,
        creation_lease=original.creation_lease,
        current=original.original_current,
    )
    assert fresh.graph.receipt is None
    p = approval(s)
    with pytest.raises(SandboxOCIApprovalError):
        p.resolve(source(s), fresh)
    assert fresh.graph.receipt is None
    fresh.accept(json.loads(original.graph.receipt))
    assert p.resolve(source(s), fresh) == s["target"].spec_sha256


@pytest.mark.parametrize("version", ["1.0.2", "1.1.0"])
def test_original_deadline_parent_is_derived_after_receipt_not_spec_adoption(setup, version):
    s = setup
    p = approval(s, deadline_parent=True, oci_version=version)
    body = json.loads(s["inputs"]["raw_spec"])
    body["ociVersion"] = version
    t = source(s)
    body["linux"]["cgroupsPath"] = (
        "/system.slice/"
        + sandbox_service(t.member, t.receipt_sha256, t.container_id)
        + "/pause-"
        + t.container_id
    )
    assert p.resolve(t, s["original"]) == hashlib.sha256(canonical(body)).hexdigest()
    assert p.resolve(t, s["original"]) != s["target"].spec_sha256


@pytest.mark.parametrize("bad", ["CID", "receipt", "member", "lost", "recovery"])
def test_current_original_receipt_member_and_NewAdmission_required(setup, bad):
    s = setup
    p, t = approval(s), source(s)
    if bad == "CID":
        t = replace(t, container_id="a" * 64)
    elif bad == "receipt":
        t = replace(t, receipt_sha256="a" * 64)
    elif bad == "member":
        t = replace(t, member=replace(t.member, generation=t.member.generation + 1))
    elif bad == "lost":
        s["original"].lost = True
    else:
        s["original"].recovery_only = True
    with pytest.raises(SandboxOCIApprovalError):
        p.resolve(t, s["original"])
    assert execution.native_fixture.calls(s["root"]) == []


@pytest.mark.parametrize(
    "changes",
    [
        {"cpu_milli": True},
        {"cpu_milli": 1001},
        {"memory_bytes": 0},
        {"network_namespace": "/run/../netns/foreign"},
        {"network_namespace": "relative"},
        {"deadline_parent": 1},
        {"oci_version": "1.0.2\n"},
        {"image_config": b"{}"},
    ],
)
def test_invalid_approval_rejected_without_original_IO(setup, changes):
    with pytest.raises(SandboxOCIApprovalError):
        approval(setup, **changes)


@pytest.mark.parametrize("bad", ["User", "WorkingDir", "Env", "Entrypoint"])
def test_same_bounded_program_policy_refuses_unsafe_image_config(setup, bad):
    s = setup
    config = json.loads(s["inputs"]["image_config"])
    config["config"][bad] = {
        "User": "10001",
        "WorkingDir": "relative",
        "Env": ["A=1", "A=2"],
        "Entrypoint": ["relative"],
    }[bad]
    with pytest.raises(SandboxOCIApprovalError):
        approval(s, image_config=canonical(config))


def test_resolving_does_not_read_or_adopt_incoming_config_and_32_results_equal(setup):
    s = setup
    p, t = approval(s), source(s)
    (s["bundle"] / "config.json").write_bytes(b"{}")  # Own TEST config only.
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: p.resolve(t, s["original"]), range(32)))
    assert set(results) == {s["target"].spec_sha256}
    assert (s["bundle"] / "config.json").read_bytes() == b"{}"
    assert s["held"][0] == 0 and execution.native_fixture.calls(s["root"]) == []


@pytest.mark.parametrize("bad", ["policy", "foreign_pid", "post_refresh_receipt"])
def test_retained_approval_and_original_receipt_drift_rejected(setup, monkeypatch, bad):
    s = setup
    p = approval(s)
    if bad == "policy":
        object.__setattr__(p, "cpu_milli", 200)
    elif bad == "foreign_pid":
        object.__setattr__(p, "_pid", os.getpid() + 1)
    else:
        refresh = s["original"]._refresh
        count = []

        def changed():
            refresh()
            count.append(None)
            if len(count) == 2:
                s["original"].graph.receipt = b"{}"

        monkeypatch.setattr(s["original"], "_refresh", changed)
    with pytest.raises(SandboxOCIApprovalError):
        p.resolve(source(s), s["original"])
    assert s["held"][0] == 0


def test_original_source_publication_pins_resolved_hash_without_OS_or_new_claim(launch_setup):
    s = launch_setup
    p = approval(s)
    s["arguments"]["expected_spec_sha256"] = p
    with launch.source(s) as (member, owner, records, _launches, _client, _genesis):
        assert member.launch_assembly.expected_spec_sha256 is p
        with launch.supply_f.serving(
            owner, finish=lambda: launch.c.command(s["process"], operation="supply-finish")
        ):
            assert launch.begin(s, records) == {"rejected": False}
            assert launch.c.command(s["process"], operation="supply-publish") == {"rejected": False}
        assert member.plan.expected_spec_sha256 == s["target"].spec_sha256
        assert member.control.first is None
        assert member.original.current() is not None
        launch.unclaimed(s)


@pytest.mark.parametrize("bad", ["member", "config", "network", "cpu", "memory", "anchor"])
def test_declared_policy_matches_the_same_pre_CID_launch_inputs(setup, bad):
    s = setup
    p = approval(s)
    values = {
        name: s["inputs"][name]
        for name in ("image_config", "network_namespace", "cpu_milli", "memory_bytes")
    } | {"deadline_anchor_sha256": None}
    original = s["original"]
    if bad == "member":
        object.__setattr__(p, "member_sha256", "f" * 64)
    else:
        key, value = {
            "config": ("image_config", b"{}"),
            "network": ("network_namespace", "/run/netns/foreign"),
            "cpu": ("cpu_milli", 200),
            "memory": ("memory_bytes", 64 * 1024**2),
            "anchor": ("deadline_anchor_sha256", "a" * 64),
        }[bad]
        values[key] = value
    with pytest.raises(SandboxOCIApprovalError):
        p.declared(original, **values)


def test_typed_installer_and_capture_share_the_original_resolved_hash(installed_setup):
    s = installed_setup
    p = approval(s, deadline_parent=True)
    expected = p.resolve(s["source"], s["original"])
    s["arguments"]["expected_spec_sha256"] = p
    with launch.source(s) as (member, owner, records, _launches, _client, _genesis):
        assert s["held"] == []
        with launch.supply_f.serving(
            owner, finish=lambda: launch.c.command(s["process"], operation="supply-finish")
        ):
            assert launch.begin(s, records) == {"rejected": False}
            assert launch.c.command(s["process"], operation="supply-publish") == {"rejected": False}
        reader = member.control.factory["current_reader"]
        assert reader.installation.spec_sha256 == member.plan.expected_spec_sha256 == expected
        assert reader.authority is reader.manager is None
        assert member.control.first is None
        assert member.launch_assembly.expected_spec_sha256 is p
        launch.unclaimed(s)
