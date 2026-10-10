"""Real original signed CPU/GPU custody; native/host/rights are TEST only.

No new frame/admission or actual whole kubelet/GPU/central settlement claim.
"""

import hashlib
from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_host_owned as original
import test_runtime_host_owned_command as cli
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_host_owned as owned
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_evidence import canonical, digest
from test_runtime_host_cri_custody import EXECUTION, packet_pair

target = original.target
elf = original.elf
native_setup = original.native_setup
native_os = original.native_os
head = original.head
handler_setup = original.handler_setup
gpu_setup = original.gpu_setup
image_native = original.image_native
inputs = original.inputs
prepared = original.prepared
setup = original.setup
retained = original.retained
declared = cli.declared


@pytest.fixture
def joint(retained, tmp_path, elf, monkeypatch, request):
    close = original.gpu.close_inventory
    change = getattr(request, "param", None)

    def before_seal(g, refs):
        j, plan = g["s"]["s1"], g["s"]["host_plan"]
        ref = j.host_read()["operations"]["sandbox_reference"]["response"]
        cpu = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])[2].target
        gpu = g["s"]["bundle"].target
        sid, cid = cpu.container_id, gpu.container_id
        if change == "sandbox-id":
            sid = "f" * 64
        elif change == "container-id":
            cid = "f" * 64
        pair = packet_pair(cpu.member, sid, cid)
        for index, method in enumerate(("RunPodSandbox", "CreateContainer", "StartContainer")):
            for phase, packets in zip(("HostCRIIntent", "HostCRIResult"), pair, strict=True):
                if change == "pending" and index == 2 and phase == "HostCRIResult":
                    continue
                j.host_cri_event(
                    plan.record(), EXECUTION, cpu.member.record(), method, phase, packets[index]
                )
        g["cri_pair"] = pair
        close(g, refs)

    monkeypatch.setattr(original.gpu, "close_inventory", before_seal)
    fixture = original.joint.__wrapped__(
        retained, tmp_path, elf, monkeypatch, SimpleNamespace(param=None)
    )
    try:
        yield next(fixture)
    finally:
        fixture.close()


def test_same_existing_reopened_store_signed_native_members_current_and_no_mutation(joint):
    j = joint["s"]["s1"]
    before = j.host_read()
    with original.restore(joint) as owner:
        view = owner.cri_view(EXECUTION)
        assert (view.sandbox_raw, view.create_raw, view.start_raw) == joint["cri_pair"][0]
        assert view.sandbox_id == owner.sandbox.runtime.handler.native.target.container_id
        assert view.container_id == owner.gpu.root_node.handler.native.target.container_id
        assert "TEST-not-a-real-secret" not in repr(view)
        reader = S1InstallJournal(**j.read_view_args, read_only=True)
        try:
            assert reader.host_read() == before
            assert (
                reader.host_cri_wire(EXECUTION, "CreateContainer", "HostCRIIntent")
                == view.create_raw
            )
        finally:
            reader.close()
    assert j.host_read() == before
    with pytest.raises(owned.HostOwnedRecoveryError):
        owner.cri_view(EXECUTION)


@pytest.mark.parametrize("joint", ["sandbox-id", "container-id", "pending"], indirect=True)
def test_well_formed_wire_or_pending_result_is_not_signed_original_native_authority(joint):
    before = joint["s"]["s1"].host_read()
    with pytest.raises(owned.HostOwnedRecoveryError):
        with original.restore(joint) as owner:
            owner.cri_view(EXECUTION)
    assert joint["s"]["s1"].host_read() == before


@pytest.mark.parametrize("side", ["cpu", "gpu"])
def test_fresh_Owned_revocation_before_private_view_no_native_effect(joint, side):
    with original.restore(joint) as owner:
        remote = joint["cpu"]["remote"] if side == "cpu" else joint["remote"]
        before = deepcopy(joint["s"]["s1"].host_read())
        inspect = remote.inspect
        remote.inspect = lambda *a, **kw: inspect(*a, **kw) | {"permission_current": False}
        with pytest.raises(owned.HostOwnedRecoveryError):
            owner.cri_view(EXECUTION)
        assert joint["s"]["s1"].host_read() == before


def test_foreign_execution_no_discovery_or_new_store(joint):
    before = joint["s"]["s1"].host_read()
    with original.restore(joint) as owner:
        with pytest.raises(owned.HostOwnedRecoveryError):
            owner.cri_view("f" * 64)
    assert joint["s"]["s1"].host_read() == before


def test_official_current_check_publishes_hashes_only_no_raw_or_authority(declared, capfd):
    d = declared
    d["value"]["cri_execution_sha256"] = EXECUTION
    d["write"]()
    code, out, err = cli.call(d, "--check-owned", capfd)
    assert code == 0 and not err
    value = cli.json.loads(out)
    view = value["original_cri_view"]
    assert view["signed_original_members_verified"]
    assert view["request_sha256"] == [
        hashlib.sha256(raw).hexdigest() for raw in d["s"]["cri_pair"][0]
    ]
    assert (
        not view["execution_enabled"]
        and not view["physical_release_verified"]
        and not view["settlement_authorized"]
    )
    assert b"TEST-not-a-real-secret" not in canonical(value)
    assert b"wire_base64" not in canonical(value)
    assert digest(d["s"]["s"]["s1"].host_read()) == d["value"]["expected_snapshot_sha256"]


def test_official_foreign_expected_execution_rejected_before_cleanup(declared, capfd):
    d = declared
    d["value"]["cri_execution_sha256"] = "f" * 64
    d["write"]()
    before = d["s"]["s"]["s1"].host_read()
    code, out, err = cli.call(d, "--cleanup-owned", capfd)
    assert code == 1 and not out and "Rejected" in err
    assert d["s"]["s"]["s1"].host_read() == before
