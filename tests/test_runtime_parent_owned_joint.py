"""Original joint CPU journal must be clean/current/locked before parent stop."""

import pytest
import test_runtime_gpu_parent_stop as parent_fixture
import test_runtime_host_owned as joint_fixture
import test_runtime_parent_owned_command as cli
from gpu_platform_evidence import runtime_permissions

elf = joint_fixture.elf
gpu_setup = joint_fixture.gpu_setup
handler_setup = joint_fixture.handler_setup
head = joint_fixture.head
image_native = joint_fixture.image_native
inputs = joint_fixture.inputs
native_os = joint_fixture.native_os
native_setup = joint_fixture.native_setup
prepared = joint_fixture.prepared
retained = joint_fixture.retained
setup = joint_fixture.setup
target = joint_fixture.target
joint = joint_fixture.joint


@pytest.fixture
def declared(joint, tmp_path, monkeypatch):
    s = parent_fixture.ready.__wrapped__(joint, monkeypatch)
    return cli.declaration(s, tmp_path, monkeypatch)


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize(
    "condition", ["pending", "clean", "revoked", "unknown", "intent", "effect"]
)
def test_joint_CPU_prerequisite_and_current_rights_are_not_skipped(declared, capfd, condition):
    d = declared
    if condition not in {"pending", "unknown"}:
        from gpu_platform_agent.runtime_host_owned import restore_owned_host

        s = d["s"]
        with restore_owned_host(
            s["s"]["s1"],
            s["s"]["host_plan"],
            actor=s["actor"],
            permission_remotes={
                r["binding"]["target_sha256"]: s["remote"] for r in s["member_refs"]
            },
            sandbox_permission_remote=s["cpu"]["remote"],
            clock=s["s"]["factory"]["clock"],
            link_pin_port=s["pin_fixture"]["port"],
        ) as owner:
            owner.sandbox.runtime.handler.installer.run = s["cpu"]["run"]
            assert owner.cleanup()["original_app_cleanup_recorded"]
    if condition == "revoked":

        def revoke_cpu(query):
            if query["profile"] == runtime_permissions.SANDBOX_PROFILE:
                d["port"]["allowed"] = False

        d["port"]["hook"] = revoke_cpu
    elif condition == "unknown":
        from gpu_platform_agent import runtime_bootstrap as bootstrap
        from gpu_platform_agent.boundary_journal import SignedDispatchJournal
        from gpu_platform_evidence import runtime_dispatch

        ref = d["journal"].host_read()["operations"]["sandbox_reference"]["response"]
        _, key, _, _ = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
        with SignedDispatchJournal(
            ref["directory"], ref["binding"], key, contract=runtime_dispatch, create=False
        ) as raw:
            raw.append(
                "Dispatch",
                runtime_dispatch.operation_id(raw.binding, "create"),
                dict(operation="create", target_sha256=raw.binding["target_sha256"]),
            )
    elif condition in {"intent", "effect"}:

        def revoke_after_transition(query):
            state = d["journal"].host_read()["operations"].get("parent_stop")
            effect = d["s"]["parent_controls"]["dispatched"] > 0
            if query["profile"] == runtime_permissions.SANDBOX_PROFILE and (
                condition == "intent" and state is not None or condition == "effect" and effect
            ):
                d["port"]["allowed"] = False

        d["port"]["hook"] = revoke_after_transition
    before = d["journal"].host_read()
    code, out, err = cli.call(d, capfd)
    assert code == (0 if condition == "clean" else 1)
    assert d["s"]["parent_controls"]["dispatched"] == int(condition in {"clean", "effect"})
    if condition != "clean":
        assert out == "" and err == "RuntimeHostOwnedCommandRejected\n"
        after = d["journal"].host_read()
        if condition in {"intent", "effect"}:
            assert after["operations"]["parent_stop"]["response"] is None
            count = d["s"]["parent_controls"]["dispatched"]
            assert cli.call(d, capfd)[0] == 1
            assert d["s"]["parent_controls"]["dispatched"] == count
        else:
            assert after == before
