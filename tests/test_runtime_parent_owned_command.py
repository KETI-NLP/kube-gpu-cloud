"""Official parent/root chain, original S1/raw/locks; TEST PID1/BPF/HTTP."""

import json

import pytest
import test_runtime_root_owned_command as root_fixture
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_host_owned_command as command
from gpu_platform_agent import runtime_parent_owned_command as parent
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_evidence import digest

elf = root_fixture.elf
gpu_setup = root_fixture.gpu_setup
handler_setup = root_fixture.handler_setup
head = root_fixture.head
image_native = root_fixture.image_native
inputs = root_fixture.inputs
members = root_fixture.members
native_os = root_fixture.native_os
native_setup = root_fixture.native_setup
prepared = root_fixture.prepared
ready = root_fixture.ready
retained = root_fixture.retained
setup = root_fixture.setup
shared = root_fixture.shared
target = root_fixture.target


def declaration(s, tmp_path, monkeypatch):
    from gpu_platform_agent.runtime_gpu_app_cleanup import cleanup_apps

    def cleaned(original):
        # The command does NOT manufacture missing app cleanup. Normal Ready
        # fixtures must first perform their existing original app cleanup.
        from gpu_platform_agent import runtime_bootstrap as bootstrap
        from gpu_platform_agent.boundary_journal import SignedDispatchJournal
        from gpu_platform_evidence import runtime_dispatch

        ref = original["member_refs"][0]
        _, key, _, _ = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
        with SignedDispatchJournal(
            ref["directory"], ref["binding"], key, contract=runtime_dispatch, create=False
        ) as raw:
            ready = raw.state()["gpu_kernel_boundary"]["ready"]
        if ready:
            with root_fixture.original.f.restore(original) as graph:
                assert cleanup_apps(graph)["original_app_cleanup_recorded"]

    monkeypatch.setattr(root_fixture.original, "stopped", cleaned)
    d = root_fixture.declared.__wrapped__(s, tmp_path, monkeypatch)
    manager = s["parent_manager"]

    def create(plan, policy):
        assert plan == manager.plan and policy.original == plan.original.init
        return manager

    monkeypatch.setattr(parent, "PrivateSystemdManager", create)
    manager.close = lambda: None  # TEST borrowed manager, no real stream opened.
    d["value"]["actor"] = "current-self"
    d["write"]()
    return d


@pytest.fixture
def declared(ready, tmp_path, monkeypatch):
    return declaration(ready, tmp_path, monkeypatch)


def call(d, capfd, flag="--stop-owned-parent"):
    code = runtime.main([flag, str(d["path"])])
    out, err = capfd.readouterr()
    assert "TEST-only-not-an-actual-credential" not in out + err
    return code, out, err


@pytest.mark.parametrize("retained", ["pin-ready", "pin-known", "pin-program-only"], indirect=True)
def test_same_declaration_parent_then_root_then_lost_output_replay(declared, monkeypatch, capfd):
    d = declared
    code, out, err = call(d, capfd)
    assert code == 0 and not err
    first = json.loads(out)
    assert first["parent_stopped"] and first["parent_cleanup"]["stop_dispatched"]
    assert not first["physical_release_verified"] and not first["settlement_authorized"]
    assert d["s"]["parent_controls"]["dispatched"] == 1
    # Exact SAME file/hash replay before root; no writer/manager/BPF.
    init = S1InstallJournal.__init__
    with monkeypatch.context() as m:

        def no_writer(self, *args, **kwargs):
            assert kwargs.get("read_only") is True
            init(self, *args, **kwargs)

        m.setattr(S1InstallJournal, "__init__", no_writer)
        m.setattr(parent, "PrivateSystemdManager", lambda *_: pytest.fail("no manager"))
        m.setattr(command, "_link_port", lambda *_: pytest.fail("no pin"))
        code, out, err = call(d, capfd)
        assert code == 0 and not err
        assert json.loads(out)["parent_cleanup"]["historical_metadata_only"]
    code, out, err = call(d, capfd, "--detach-owned-root")
    assert code == 0 and not err
    assert json.loads(out)["root_cleanup"]["native_invoked"]
    code, out, err = call(d, capfd, "--detach-owned-root")
    assert code == 0 and not err
    assert json.loads(out)["root_cleanup"]["historical_metadata_only"]
    assert d["s"]["pin_fixture"]["native"].state["calls"].count(34) == 1


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("loss", ["intent", "reply", "job", "result", "output"])
def test_lost_parent_stages_never_reissue_and_only_durable_result_replays(
    declared, monkeypatch, capfd, loss
):
    d = declared
    append = S1InstallJournal.host_parent_stop_event

    def losing(self, *args, **kwargs):
        phase = args[3]
        if loss == "result" and phase.endswith("Result"):
            raise OSError("TEST result not durable")
        answer = append(self, *args, **kwargs)
        if (
            (loss == "intent" and phase.endswith("Intent"))
            or (loss == "job" and phase.endswith("Job"))
            or (loss == "output" and phase.endswith("Result"))
        ):
            raise OSError("TEST durable response lost")
        return answer

    monkeypatch.setattr(S1InstallJournal, "host_parent_stop_event", losing)
    d["s"]["parent_controls"]["reply_loss"] = loss == "reply"
    assert call(d, capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    before = d["journal"].host_read()
    count = d["s"]["parent_controls"]["dispatched"]
    code, out, err = call(d, capfd)
    assert code == (0 if loss == "output" else 1)
    if loss == "output":
        assert not json.loads(out)["parent_cleanup"]["stop_dispatched"] and not err
    else:
        assert out == "" and err == "RuntimeHostOwnedCommandRejected\n"
    assert d["journal"].host_read() == before
    assert d["s"]["parent_controls"]["dispatched"] == count == (0 if loss == "intent" else 1)


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("fault", ["revoked", "snapshot", "earlier", "cri", "credential"])
def test_current_authority_cas_and_private_input_fail_without_parent_effect(
    declared, monkeypatch, capfd, fault
):
    d = declared
    before = d["journal"].host_read()
    if fault == "revoked":
        d["port"]["allowed"] = False
    elif fault in {"snapshot", "earlier"}:
        d["value"]["expected_snapshot_sha256"] = "f" * 64
        if fault == "earlier":
            earlier = json.loads(json.dumps(before))
            earlier["operations"].pop("creator_stop")
            earlier["event_head"] = (
                d["journal"]
                .c.execute("SELECT previous_hash FROM events ORDER BY seq DESC LIMIT 1 OFFSET 2")
                .fetchone()[0]
            )
            d["value"]["expected_snapshot_sha256"] = digest(earlier)
        d["write"]()
    elif fault == "cri":
        d["value"]["cri_execution_sha256"] = "f" * 64
        d["write"]()
    else:
        d["port"]["hook"] = lambda _: d["token"].write_text("TEST rotated during IO")
    assert call(d, capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert d["journal"].host_read() == before
    assert d["s"]["parent_controls"]["dispatched"] == 0


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_failed_terminal_parent_is_not_root_permission(declared, capfd):
    d = declared
    d["s"]["parent_controls"]["result"] = "failed"
    code, out, err = call(d, capfd)
    assert code == 2 and not err
    assert not json.loads(out)["parent_stopped"]
    assert call(d, capfd, "--detach-owned-root") == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert 34 not in d["s"]["pin_fixture"]["native"].state["calls"]


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_current_owned_revocation_rejects_known_parent_without_effect(declared, capfd):
    d = declared
    assert call(d, capfd)[0] == 0
    before = d["journal"].host_read()
    d["port"]["allowed"] = False
    assert call(d, capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert d["journal"].host_read() == before
    assert d["s"]["parent_controls"]["dispatched"] == 1


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_two_official_parent_callers_dispatch_once_on_original_locks(declared):
    import threading
    from concurrent.futures import ThreadPoolExecutor

    d = declared
    barrier = threading.Barrier(2)
    entered = threading.local()

    def together(_):
        if not getattr(entered, "checked", False):
            entered.checked = True
            barrier.wait(timeout=30)

    d["port"]["hook"] = together

    def invoke(_):
        try:
            return command.execute("--stop-owned-parent", str(d["path"]))
        except (ValueError, OSError):
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        answers = list(pool.map(invoke, range(2)))
    assert sum(a is not None for a in answers) == 1
    assert d["s"]["parent_controls"]["dispatched"] == 1
