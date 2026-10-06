"""Original Python OCI -> actual Go store serialization/upstream bundle bytes.

Store/Pod/central/native/OS authority is TEST-only; no pilot/host/GPU effect.
"""

import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_sandbox_execution as execution
from gpu_platform_agent.oci_deadline import OCIDeadline
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_sandbox_execution import (
    SandboxExecutionError,
    SandboxExecutionTarget,
    prepare,
)
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxSourceTarget,
)
from gpu_platform_agent.runtime_sandbox_oci import SandboxOCIApproval, SandboxOCIApprovalError
from gpu_platform_agent.scoped_runc import ScopedRunc
from gpu_platform_agent.systemd_deadline import DeadlinePlan, sandbox_service
from gpu_platform_evidence import canonical, digest

target = execution.target
elf = execution.elf
setup = execution.setup


def original(s):
    old = s["original"]
    return OriginalSandboxMemberPreparation(
        old.target,
        old.remote,
        old.graph.upstream,
        creation_lease=old.creation_lease,
        current=old.original_current,
    )


def policy(s, **changes):
    return SandboxOCIApproval(
        **(
            {
                "member_sha256": s["original"].target.sha256,
                "image_config": s["inputs"]["image_config"],
                "network_namespace": s["inputs"]["network_namespace"],
                "cpu_milli": s["inputs"]["cpu_milli"],
                "memory_bytes": s["inputs"]["memory_bytes"],
                "deadline_parent": True,
                "deadline_naming": "original-cid-v1",
            }
            | changes
        )
    )


def test_original_store_spec_receipt_cycle_removed_with_actual_upstream_bundle(setup, tmp_path):
    s, p, fresh, cid = setup, policy(setup), original(setup), "a" * 64
    raw = p.original(fresh, cid)
    assert fresh.graph.receipt is None and not fresh.graph.attempted
    fixture = tmp_path / "original-oci.json"
    fixture.write_bytes(raw)
    metadata = tmp_path / "original-pod-metadata.json"
    metadata.write_bytes(s["original"].graph.receipt)
    receipt = tmp_path / "accepted-go-receipt.json"
    repo = Path(__file__).resolve().parents[1]
    env = dict(
        os.environ,
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        GOMODCACHE=os.environ.get(
            "GPU_PLATFORM_NATIVE_GO_MODCACHE", str(repo / ".local/runtime-native-go-mod")
        ),
        GOCACHE=str(tmp_path / "go-cache"),
        GPU_PLATFORM_ORIGINAL_SANDBOX_OCI_FIXTURE=str(fixture),
        GPU_PLATFORM_ORIGINAL_SANDBOX_METADATA_FIXTURE=str(metadata),
        GPU_PLATFORM_ORIGINAL_SANDBOX_RECEIPT_FIXTURE=str(receipt),
    )
    result = subprocess.run(
        [
            str(repo / ".local/serving-v045/research/go/bin/go"),
            "test",
            "-mod=readonly",
            "-modfile=ociproducer/build.mod",
            "./ociproducer",
            "-run",
            "^TestOriginalSandboxSpecStoreReceiptAndUpstreamBundlePreserveExactBytes$",
            "-count=1",
        ],
        cwd=repo / "packages/agent/native",
        env=env,
        capture_output=True,
        timeout=240,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    accepted = json.loads(receipt.read_bytes())
    fresh.accept(accepted)
    source = SandboxSourceTarget(fresh.target, cid, digest(accepted))
    assert p.resolve(source, fresh) == hashlib.sha256(raw).hexdigest()
    assert p._render(source.member, cid, source.receipt_sha256) == raw
    assert fixture.read_bytes() == raw  # No rewrite after receipt acceptance.
    assert (
        accepted["container_record_sha256"]
        != json.loads(metadata.read_bytes())["container_record_sha256"]
    )
    assert execution.native_fixture.calls(s["root"]) == []


def test_same_parent_not_same_authority_and_legacy_unit_target_bytes_unchanged(setup):
    s, p, fresh = setup, policy(setup), original(setup)
    cid = s["target"].container_id
    raw = p.original(fresh, cid)
    fresh.accept(json.loads(s["original"].graph.receipt))
    source = SandboxSourceTarget(fresh.target, cid, s["target"].receipt_sha256)
    parent = "/system.slice/" + sandbox_service(fresh.target, None, cid, naming=p.deadline_naming)
    inputs = s["inputs"] | {
        "raw_spec": raw,
        "deadline_parent_group": parent,
        "deadline_naming": p.deadline_naming,
    }
    new, spec = prepare(fresh, **inputs)
    spec.spec(raw, new, bundle=spec.bundle)
    plan = DeadlinePlan(new, "f" * 64)
    assert "/system.slice/" + plan.service == parent
    assert new.receipt_sha256 == source.receipt_sha256 and new.spec_sha256 == p.resolve(
        source, fresh
    )
    assert SandboxExecutionTarget.from_record(new.record()) == new
    other = replace(new, receipt_sha256="b" * 64)
    assert DeadlinePlan(other, "f" * 64).service == plan.service
    assert other.sha256 != new.sha256
    assert DeadlinePlan(other, "f" * 64).sha256 != plan.sha256
    with pytest.raises(SandboxExecutionError):
        spec.spec(raw, other, bundle=spec.bundle)
    legacy = s["target"]
    before = legacy.record()
    assert "deadline_naming" not in before
    assert legacy.sha256 == digest(before)
    assert SandboxExecutionTarget.from_record(before).record() == before
    assert DeadlinePlan(legacy, "f" * 64).service == sandbox_service(
        legacy.member, legacy.receipt_sha256, legacy.container_id
    )
    assert plan.service != DeadlinePlan(legacy, "f" * 64).service
    assert execution.native_fixture.calls(s["root"]) == []


def test_new_naming_same_signed_dispatch_known_restart_without_recreate(setup, tmp_path):
    s, p, fresh = setup, policy(setup), original(setup)
    cid = s["target"].container_id
    raw = p.original(fresh, cid)
    fresh.accept(json.loads(s["original"].graph.receipt))
    parent = "/system.slice/" + sandbox_service(fresh.target, None, cid, naming=p.deadline_naming)
    t, spec = prepare(
        fresh,
        **(
            s["inputs"]
            | {
                "raw_spec": raw,
                "deadline_parent_group": parent,
                "deadline_naming": p.deadline_naming,
            }
        ),
    )
    (s["bundle"] / "config.json").write_bytes(raw)  # Own TEST original bytes before new custody.
    s["authority"].close()
    options = s["options"] | {
        "sandbox_spec": spec,
        "oci_deadline": OCIDeadline(DeadlinePlan(t, "f" * 64), parent),
    }
    adapter = ScopedRunc(t, authority=object(), **options)
    state = replace(s["state"][0], target_sha256=t.sha256)
    kwargs = dict(current_reader=lambda *_: state, sandbox_preparation=fresh)
    directory = tmp_path / "original-naming-dispatch"
    owner = RuntimeDispatchAuthority(
        directory, t, adapter.custody_sha256, s["key"], create=True, **kwargs
    )
    adapter.authority = owner
    try:
        result = adapter.invoke("create", clock=lambda: execution.NOW)
        assert result["native_invoked"] and result["native_exit_code"] == 0
        assert result["physical_release_verified"] is False
        history = owner.journal.bundle()
    finally:
        owner.close()
    with RuntimeDispatchAuthority(
        directory, t, adapter.custody_sha256, s["key"], **kwargs
    ) as restored:
        adapter.authority = restored
        assert restored.journal.bundle() == history
        assert not adapter.invoke("create", clock=lambda: execution.NOW)["native_invoked"]
        assert adapter.invoke("start", clock=lambda: execution.NOW)["native_exit_code"] == 0
    assert execution.native_fixture.calls(s["root"]) == ["create", "start"]


@pytest.mark.parametrize(
    "bad",
    [
        "receipt-present",
        "attempted",
        "recovery",
        "lost",
        "member",
        "architecture",
        "PID",
        "CID",
        "legacy-deadline",
    ],
)
def test_original_producer_denies_missing_custody_or_late_rewrite(setup, bad):
    s, fresh, p, cid = setup, original(setup), policy(setup), "a" * 64
    if bad == "receipt-present":
        fresh = s["original"]
    elif bad == "attempted":
        fresh.graph.attempted = True
    elif bad == "recovery":
        fresh.recovery_only = True
    elif bad == "lost":
        fresh.lost = True
    elif bad == "member":
        object.__setattr__(p, "member_sha256", "f" * 64)
    elif bad == "architecture":
        value = json.loads(s["inputs"]["image_config"])
        value["architecture"] = "arm64"
        p = policy(s, image_config=canonical(value))
    elif bad == "PID":
        object.__setattr__(p, "_pid", os.getpid() + 1)
    elif bad == "CID":
        cid = "unknown"
    else:
        p = policy(s, deadline_naming="receipt-v1")
    before = (s["bundle"] / "config.json").read_bytes()
    with pytest.raises(SandboxOCIApprovalError):
        p.original(fresh, cid)
    assert (s["bundle"] / "config.json").read_bytes() == before
    assert execution.native_fixture.calls(s["root"]) == []


@pytest.mark.parametrize(
    "changes",
    [{"deadline_naming": "unknown"}, {"deadline_naming": True}, {"deadline_parent": False}],
)
def test_naming_is_explicit_closed_installer_input_not_default_migration(setup, changes):
    with pytest.raises(SandboxOCIApprovalError):
        policy(setup, **changes)


@pytest.mark.parametrize("bad", ["unknown", "receipt-v1", None, True])
def test_signed_execution_target_refuses_noncanonical_explicit_naming(setup, bad):
    value = setup["target"].record() | {"deadline_naming": bad}
    with pytest.raises(SandboxExecutionError):
        SandboxExecutionTarget.from_record(value)


def test_32_original_results_do_not_accept_receipt_or_read_incoming_config(setup):
    s, p, fresh = setup, policy(setup), original(setup)
    (s["bundle"] / "config.json").write_bytes(b"{}")  # Only own TEST leaf.
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: p.original(fresh, "a" * 64), range(32)))
    assert len(set(results)) == 1
    assert fresh.graph.receipt is None and not fresh.graph.attempted
    assert (s["bundle"] / "config.json").read_bytes() == b"{}"
    assert s["held"][0] == 0 and execution.native_fixture.calls(s["root"]) == []


@pytest.mark.parametrize("bad", ["receipt", "policy", "current"])
def test_original_post_refresh_drift_never_returns_approved_bytes(setup, monkeypatch, bad):
    s, p, fresh = setup, policy(setup), original(setup)
    refresh, count = fresh._refresh, []

    def changed():
        refresh()
        count.append(None)
        if len(count) == 2:
            if bad == "receipt":
                fresh.graph.attempted = True
                fresh.graph.receipt = s["original"].graph.receipt
            elif bad == "policy":
                object.__setattr__(p, "cpu_milli", 500)
            else:
                raise RuntimeError("TEST current revoked")

    monkeypatch.setattr(fresh, "_refresh", changed)
    with pytest.raises(SandboxOCIApprovalError):
        p.original(fresh, "a" * 64)
    assert execution.native_fixture.calls(s["root"]) == []
