"""Original GPU restoration/controller port; positive OS/BPF/provider are fixtures."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_gpu_device_spec as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_node as node

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.setup


@pytest.fixture
def prepared(gpu_setup, tmp_path):
    h, a, native, device, *_ = gpu_setup
    key = tmp_path / "original-key"
    key.write_bytes(bytes.fromhex(a.journal.key))
    key.chmod(0o600)
    receipt = bootstrap.retain(h, key_file=str(key))
    a.close()
    return gpu_setup, receipt


def reopened(prepared, *, recovery_only=False):
    s, receipt = prepared
    return node.restore(
        str(s[1].journal.directory),
        receipt,
        current_reader=lambda *_: s[4][0],
        head_reader=None if recovery_only else s[0].head_reader,
        recovery_only=recovery_only,
        os_reader=s[0].installer.reader,
        clock=s[0].clock,
        kernel=s[3].kernel,
    )


def request(n, op):
    return {"operation": op, "target_sha256": n.target_sha256, "custody_sha256": n.custody_sha256}


def test_restored_GPU_node_reuses_exact_policy_and_original_success_pins(prepared):
    s, _ = prepared
    reads = len(s[7])
    with reopened(prepared) as n:
        assert len(s[7]) == reads  # no automatic mapping read/install
        assert n.spec_sha256 == s[2].gpu_spec.sha256
        assert n.device.policy_sha256 == s[3].policy_sha256
        assert not n.dispatch(request(n, "device-allow"))["native_invoked"]
        assert n.dispatch(request(n, "create"))["native_invoked"]
        assert n.dispatch(request(n, "start"))["native_invoked"]
        assert not n.dispatch(request(n, "start"))["native_invoked"]
        assert not n.handler.authority.journal.state()["accounting_eligible"]


def test_32_controller_calls_have_one_original_native_effect(prepared):
    with reopened(prepared) as n:
        with ThreadPoolExecutor(max_workers=16) as p:
            results = list(p.map(lambda _: n.dispatch(request(n, "create")), range(32)))
        assert sum(r["native_invoked"] for r in results) == 1


@pytest.mark.parametrize("loss", ["operation", "extra", "target", "custody", "bool", "path"])
def test_request_cannot_select_privileged_paths_flags_or_new_target(prepared, loss):
    with reopened(prepared) as n:
        r = request(n, "create")
        if loss == "operation":
            r["operation"] = "device-replace"
        elif loss == "extra":
            r["execution_enabled"] = True
        elif loss in {"target", "custody"}:
            r[loss + "_sha256"] = "a" * 64
        elif loss == "bool":
            r["operation"] = True
        else:
            r["root"] = "/"
        with pytest.raises(node.GPUNodeError):
            n.dispatch(r)
        assert "create" not in n.handler.authority.journal.state()["operations"]


@pytest.mark.parametrize("loss", ["permission", "mapping", "gate"])
def test_last_currentness_loss_keeps_guard_fail_closed(prepared, monkeypatch, loss):
    s, _ = prepared
    with reopened(prepared) as n:
        if loss == "permission":
            s[4][0] = replace(s[4][0], permission_current=False)
        elif loss == "mapping":
            monkeypatch.setattr(
                fixtures.gpu, "capture_mapping", lambda *_: replace(s[5], binary_sha256="b" * 64)
            )
        else:
            n.handler.authority.device_gate = None
        with pytest.raises(node.GPUNodeError):
            n.dispatch(request(n, "create"))


def test_explicit_recovery_only_never_launches_but_keeps_owned_kill_delete(prepared):
    with reopened(prepared, recovery_only=True) as n:
        with pytest.raises(node.GPUNodeError):
            n.dispatch(request(n, "create"))
        assert n.dispatch(request(n, "kill"))["native_invoked"]
        assert n.dispatch(request(n, "delete"))["native_invoked"]


def test_success_and_unresolved_native_outcomes_survive_next_process_reopen(prepared, monkeypatch):
    with reopened(prepared) as n:
        assert n.dispatch(request(n, "create"))["native_invoked"]
        old = n.handler.authority.journal.append

        def lost(kind, *args):
            if kind == "Receipt" and args[-1].get("operation") == "start":
                raise OSError("lost")
            return old(kind, *args)

        monkeypatch.setattr(n.handler.authority.journal, "append", lost)
        with pytest.raises(node.GPUNodeError):
            n.dispatch(request(n, "start"))
    with reopened(prepared, recovery_only=True) as n:
        assert not n.dispatch(request(n, "create"))["native_invoked"]
        with pytest.raises(node.GPUNodeError):
            n.dispatch(request(n, "start"))
        assert n.dispatch(request(n, "kill"))["native_invoked"]


def test_GPU_node_cannot_overwrite_an_existing_gate(gpu_setup):
    with pytest.raises(node.GPUNodeError):
        node.GPUNode(gpu_setup[0])


def test_missing_current_provider_cannot_restore(prepared):
    s, r = prepared
    with (
        pytest.raises(node.GPUNodeError),
        node.restore(str(s[1].journal.directory), r, current_reader=None),
    ):
        pass


@pytest.mark.parametrize("operation", ["create", "kill", "delete"])
def test_known_and_owned_operations_still_require_current_permission(prepared, operation):
    s, _ = prepared
    with reopened(prepared) as n:
        assert n.dispatch(request(n, "create"))["native_invoked"]
        s[4][0] = replace(s[4][0], permission_current=False)
        with pytest.raises(node.GPUNodeError):
            n.dispatch(request(n, operation))


def test_CPU_descriptor_is_not_silently_upgraded_to_GPU_node(handler_setup, tmp_path):
    h, a, *_ = handler_setup
    key = tmp_path / "original-cpu-key"
    key.write_bytes(bytes.fromhex(a.journal.key))
    key.chmod(0o600)
    receipt = bootstrap.retain(h, key_file=str(key))
    a.close()
    with (
        pytest.raises(node.GPUNodeError),
        node.restore(
            str(a.journal.directory),
            receipt,
            current_reader=lambda *_: handler_setup[5][0],
            head_reader=h.head_reader,
            os_reader=h.installer.reader,
            clock=h.clock,
        ),
    ):
        pass


def test_lost_launch_gate_does_not_block_known_or_owned_recovery(prepared):
    with reopened(prepared) as n:
        assert n.dispatch(request(n, "create"))["native_invoked"]
        n.handler.authority.device_gate = None
        assert not n.dispatch(request(n, "create"))["native_invoked"]
        assert n.dispatch(request(n, "kill"))["native_invoked"]
        assert n.dispatch(request(n, "delete"))["native_invoked"]
