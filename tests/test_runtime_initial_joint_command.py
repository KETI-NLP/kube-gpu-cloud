"""Official same-declaration initial CPU cleanup -> parent -> root; TEST OS."""

import io
import json
from contextlib import contextmanager

import pytest
import test_runtime_initial_joint_cleanup as f
from gpu_platform_agent import runtime_host_owned_command as command
from gpu_platform_agent import runtime_initial_joint_cleanup as initial
from gpu_platform_evidence import canonical, digest, runtime_permissions
from test_runtime_parent_owned_command import call

elf = f.elf
gpu_setup = f.gpu_setup
handler_setup = f.handler_setup
head = f.head
image_native = f.image_native
inputs = f.inputs
native_os = f.native_os
native_setup = f.native_setup
prepared = f.prepared
retained = f.retained
setup = f.setup
target = f.target
joint = f.joint
ORIGINAL_AUTH_INIT = command.AuthorityRemote.__init__


@pytest.fixture
def declared(joint, tmp_path, monkeypatch):
    d = f.declared.__wrapped__(joint, tmp_path, monkeypatch)

    # The reused parent fixture grants TEST state reads only. CPU cleanup must
    # request its OWN operation's Owned mask, not silently reuse that read mask.
    class HTTP:
        def open(self, request, timeout):
            query = json.loads(request.data)
            runtime_permissions.request(query)
            assert query["phase"] == "Owned"
            assert query["operation"] == "state" or (
                query["profile"] == runtime_permissions.SANDBOX_PROFILE
                and query["operation"]
                in {
                    "kill",
                    "delete",
                    "deadline-stop-timer",
                    "deadline-stop-helper",
                    "deadline-stop-anchor",
                }
            )
            d["port"]["calls"].append(query)
            d["port"]["hook"](query)
            ref = query["reference"]
            return io.BytesIO(
                canonical(
                    dict(
                        profile=query["profile"],
                        request_sha256=digest(query),
                        target_sha256=ref["target_sha256"],
                        custody_sha256=ref["custody_sha256"],
                        observed_at=d["s"]["s"]["factory"]["clock"]().isoformat(),
                        permission_current=d["port"]["allowed"],
                        ownership_current=d["port"]["allowed"],
                        **runtime_permissions.CEILING,
                    )
                )
            )

    def init(self, *args, **kwargs):
        ORIGINAL_AUTH_INIT(self, *args, **kwargs, opener=HTTP())

    monkeypatch.setattr(command.AuthorityRemote, "__init__", init)
    restore = initial.restore_owned_sandbox

    @contextmanager
    def restored(*args, **kwargs):
        with restore(*args, **kwargs) as sandbox:
            sandbox.runtime.handler.installer.run = d["s"]["cpu"]["run"]
            yield sandbox

    monkeypatch.setattr(initial, "restore_owned_sandbox", restored)
    return d


@pytest.mark.parametrize("retained", ["pin-known", "pin-program-only"], indirect=True)
def test_official_same_file_initial_CPU_cleanup_then_parent_then_root(declared, capfd):
    d = declared
    # Parent must refuse pending CPU cleanup, not kill the parent first.
    assert call(d, capfd)[0] == 1
    before = d["journal"].host_read()
    code, out, err = call(d, capfd, "--cleanup-owned")
    assert code == 0 and not err
    result = json.loads(out)
    assert result["cleanup_scope"] == "OriginalInitialInstallationSandbox"
    assert result["original_app_cleanup_recorded"] and not result["parent_stopped"]
    assert not result["physical_release_verified"] and not result["settlement_authorized"]
    assert d["journal"].host_read() == before
    assert call(d, capfd, "--cleanup-owned")[0] == 0
    assert call(d, capfd)[0] == 0
    assert call(d, capfd, "--detach-owned-root")[0] == 0
    assert call(d, capfd, "--detach-owned-root")[0] == 0
    assert d["s"]["parent_controls"]["dispatched"] == 1
    assert d["s"]["pin_fixture"]["native"].state["calls"].count(34) == 1


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
@pytest.mark.parametrize("fault", ["revoked", "snapshot", "extra", "credential"])
def test_official_initial_CPU_cleanup_rejects_unapproved_or_changed_input(declared, capfd, fault):
    d = declared
    before = d["journal"].host_read()
    if fault == "revoked":
        d["port"]["allowed"] = False
    elif fault == "snapshot":
        d["value"]["expected_snapshot_sha256"] = "f" * 64
        d["write"]()
    elif fault == "extra":
        d["value"]["cri_execution_sha256"] = "f" * 64
        d["write"]()
    else:
        d["port"]["hook"] = lambda _: d["token"].write_text("TEST changed during IO")
    assert call(d, capfd, "--cleanup-owned") == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert d["journal"].host_read() == before
    assert d["s"]["parent_controls"]["dispatched"] == 0


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_normal_ready_cleanup_does_not_inherit_initial_SELF_permission(declared, capfd):
    assert declared["value"]["actor"] == "current-self"
    assert call(declared, capfd, "--cleanup-owned") == (1, "", "RuntimeHostOwnedCommandRejected\n")


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
def test_two_initial_cleanup_callers_keep_original_CPU_effects_single(declared):
    import threading
    from concurrent.futures import ThreadPoolExecutor

    d = declared
    # Synchronize BEFORE any original flock; a loser can fail at routing or
    # later replay Known cleanup, neither may resend a CPU effect.
    barrier = threading.Barrier(2)

    def invoke(_):
        barrier.wait(timeout=30)
        try:
            return command.execute("--cleanup-owned", str(d["path"]))
        except (ValueError, OSError):
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        answers = list(pool.map(invoke, range(2)))
    completed = [a for a in answers if a is not None]
    assert completed
    assert sum(len(a["cleanup"]["sandbox_results"]) for a in completed) == 2
    assert command.execute("--cleanup-owned", str(d["path"]))["cleanup"]["sandbox_results"] == []


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
def test_official_initial_CPU_Unknown_create_never_becomes_parent_or_release_permission(
    declared, capfd
):
    from gpu_platform_agent import runtime_bootstrap as bootstrap
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal
    from gpu_platform_evidence import runtime_dispatch

    d = declared
    ref = d["journal"].host_read()["operations"]["sandbox_reference"]["response"]
    _, key, _, _ = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
    with SignedDispatchJournal(
        ref["directory"], ref["binding"], key, contract=runtime_dispatch, create=False
    ) as raw:
        raw.append(
            "Dispatch",
            runtime_dispatch.operation_id(raw.binding, "create"),
            dict(operation="create", target_sha256=ref["binding"]["target_sha256"]),
        )
    before = d["journal"].host_read()
    code, out, err = call(d, capfd, "--cleanup-owned")
    assert code == 2 and not err
    result = json.loads(out)
    assert not result["original_app_cleanup_recorded"]
    assert result["cleanup"]["sandbox_receipt"]["unresolved_operations"] == ["create"]
    assert call(d, capfd)[0] == 1
    assert d["journal"].host_read() == before
    assert d["s"]["parent_controls"]["dispatched"] == 0


@pytest.mark.parametrize("retained", ["pin-known"], indirect=True)
def test_completed_official_CPU_cleanup_output_loss_replays_without_resending(
    declared, monkeypatch, capfd
):
    with monkeypatch.context() as m:
        m.setattr(
            "builtins.print",
            lambda *_args, **_kwargs: (_ for _ in ()).throw(OSError("TEST lost stdout")),
        )
        assert call(declared, capfd, "--cleanup-owned")[0] == 1
    code, out, err = call(declared, capfd, "--cleanup-owned")
    assert code == 0 and not err
    assert json.loads(out)["cleanup"]["sandbox_results"] == []
