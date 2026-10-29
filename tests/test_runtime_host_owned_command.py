"""Official CLI, real original S1/signatures/flocks/ELF; OS/rights/Root TEST.

No actual host installation, GPU/current central credentials or settlement.
"""

import io
import json
from contextlib import contextmanager
from dataclasses import asdict, replace
from pathlib import Path

import pytest
import test_runtime_host_owned as original
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_host_owned_command as command
from gpu_platform_evidence import canonical, digest, runtime_permissions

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
joint = original.joint


@pytest.fixture
def declared(joint, tmp_path, monkeypatch):
    s = joint
    gs = s["s"]
    journal = gs["s1"]
    token = tmp_path / "current-TEST-token"
    token.write_text("TEST-operator-not-a-real-credential")
    token.chmod(0o600)
    manager = gs["installation"].manager
    value = dict(
        profile=command.PROFILE,
        startup=dict(
            journal=journal.read_view_args,
            manager={
                k: getattr(manager, k) for k in ("manager_sha256", "library", "library_sha256")
            },
            daemon=journal.host_read()["operations"]["daemon"]["request"],
        ),
        actor=asdict(s["actor"]),
        expected_snapshot_sha256=digest(journal.host_read()),
        permissions=dict(
            origin="http://127.0.0.1",
            kind="allocation",
            token_file=str(token),
            ca_file=None,
            ca_sha256=None,
            connect_address=None,
        ),
    )
    private = tmp_path / "owned-command-TEST.json"

    def write():
        private.write_bytes(canonical(value))
        private.chmod(0o600)

    write()
    port = dict(calls=[], hook=lambda _q: None, permission=True, ownership=True)

    class HTTP:
        def open(self, request, timeout):
            query = json.loads(request.data)
            runtime_permissions.request(query)
            assert request.full_url == "http://127.0.0.1/internal/v1/runtime-permissions:check"
            assert request.headers["Authorization"] == "Bearer TEST-operator-not-a-real-credential"
            port["calls"].append(query)
            port["hook"](query)
            ref = query["reference"]
            return io.BytesIO(
                canonical(
                    dict(
                        profile=query["profile"],
                        request_sha256=digest(query),
                        target_sha256=ref["target_sha256"],
                        custody_sha256=ref["custody_sha256"],
                        observed_at=gs["factory"]["clock"]().isoformat(),
                        permission_current=port["permission"],
                        ownership_current=port["ownership"],
                        **runtime_permissions.CEILING,
                    )
                )
            )

    init = command.AuthorityRemote.__init__

    def remote_init(self, *args, **kwargs):
        init(self, *args, **kwargs, opener=HTTP())  # TEST HTTP effect/rights only.

    restore = command.restore_owned_host

    @contextmanager
    def restored(*args, **kwargs):
        with restore(*args, **kwargs) as owner:
            owner.sandbox.runtime.handler.installer.run = s["cpu"]["run"]  # TEST OS effects.
            yield owner

    monkeypatch.setattr(command.AuthorityRemote, "__init__", remote_init)
    monkeypatch.setattr(command, "now", gs["factory"]["clock"])
    monkeypatch.setattr(command, "KernelProcessHandle", original.cpu.current.KernelProcessHandle)
    monkeypatch.setattr(command, "restore_owned_host", restored)
    return dict(s=s, value=value, path=str(private), token=token, write=write, port=port)


def call(d, action, capfd):
    code = runtime.main([action, d["path"]])
    out, err = capfd.readouterr()
    assert "TEST-operator-not-a-real-credential" not in out + err
    return code, out, err


@pytest.mark.parametrize("allowed", [True, False])
def test_original_parent_cleanup_reuses_existing_joint_Owned_without_new_input_file(
    declared, monkeypatch, allowed
):
    from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

    d = declared
    Path(d["path"]).unlink()  # Own TEST declaration only; original metadata remains.
    parent = object.__new__(OriginalNativeCustodian)
    parent.owned_declaration = lambda: d["value"]  # Privileged parent/S1 origin TEST port.
    parent.cleanup_snapshot = lambda: d["s"]["s"]["s1"].host_read()
    calls = []

    def cleanup(owner):
        calls.append(owner)
        result = owner.cleanup()  # Real original graph/locks/central masks; OS effects TEST.
        return result | dict(native_metadata_retired=False)

    parent.cleanup_owned = cleanup
    d["port"]["permission"] = allowed
    if allowed:
        result = command.execute("--cleanup-owned", None, original_native=parent)
        assert result["original_app_cleanup_recorded"] and calls
        assert not result["physical_release_verified"] and not result["settlement_authorized"]
    else:
        with pytest.raises(ValueError):
            command.execute("--cleanup-owned", None, original_native=parent)
        assert not calls
    assert d["port"]["calls"] and all(q["phase"] == "Owned" for q in d["port"]["calls"])


@pytest.mark.parametrize("invalid", [True, {}, object()])
def test_parent_cleanup_rejects_caller_provider_before_any_input_read(monkeypatch, invalid):
    monkeypatch.setattr(
        command._Custody, "retain", lambda *_a, **_k: pytest.fail("input/credentials")
    )
    with pytest.raises(ValueError):
        command.execute("--cleanup-owned", None, original_native=invalid)


@pytest.mark.parametrize("corrupt", [False, True])
def test_parent_inventory_cutoff_checks_actual_original_signed_members(retained, corrupt):
    import os
    import threading

    from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

    s = retained
    journal, plan = s["s"]["s1"], s["s"]["host_plan"]
    ref = original.gpu.original_reference(s["directory"], s["receipt"])
    journal.host_gpu_reference(plan.record(), ref)
    before = journal.host_read()
    parent = object.__new__(OriginalNativeCustodian)
    parent.pid, parent.lock = os.getpid(), threading.RLock()
    parent.startup = canonical(dict(journal=journal.read_view_args))
    parent.s1_pin = journal.read_view_pin
    # Original dead producer/retained native FD are TEST here; complete signed
    # member/bootstrap/key/native pins, SQLite and closure CAS remain actual.
    parent.cleanup_snapshot = lambda: journal.host_read()
    raw = Path(s["directory"]) / "runtime-bootstrap.json"
    if corrupt:
        raw.write_bytes(raw.read_bytes() + b" ")  # Own signed fixture only.
        with pytest.raises(ValueError):
            parent.seal_original_inventory()
        assert journal.host_read() == before
    else:
        assert parent.seal_original_inventory() == "AdmissionClosed"
        assert parent.seal_original_inventory() == "AlreadyRecorded"
        assert journal.host_read()["operations"]["gpu_references"]["response"]["closed"]


@pytest.mark.parametrize("allowed", [True, False])
def test_missing_pair_still_uses_actual_joint_Owned_cleanup_and_no_end_claim(declared, allowed):
    import os
    import threading
    from types import SimpleNamespace

    from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

    d = declared
    parent = object.__new__(OriginalNativeCustodian)
    parent.pid, parent.lock = os.getpid(), threading.RLock()
    parent.custody = SimpleNamespace(actor=command.identity(d["value"]["actor"]))
    parent.s1_pin = d["s"]["s"]["s1"].read_view_pin
    parent.held = parent.record = parent.native_pin = parent.cleanup_receipt = None
    parent.retired = False
    # Original producer exit/pre-effect custody is TEST here; actual complete
    # signed CPU/GPU graph/rights/leases/journals and cleanup method remain real.
    parent.owned_declaration = lambda: d["value"]
    parent.cleanup_snapshot = lambda: d["s"]["s"]["s1"].host_read()
    d["port"]["permission"] = allowed
    Path(d["path"]).unlink()  # No replacement Owned input file.
    if allowed:
        answer = command.execute("--cleanup-owned", None, original_native=parent)
        assert answer["original_app_cleanup_recorded"]
        assert answer["cleanup"]["original_native_pair_available"] is False
        assert answer["cleanup"]["retained_native_end"] is None
        assert not answer["cleanup"]["native_metadata_retired"]
        assert command.execute("--cleanup-owned", None, original_native=parent)[
            "original_app_cleanup_recorded"
        ]
    else:
        with pytest.raises(ValueError):
            command.execute("--cleanup-owned", None, original_native=parent)
    assert parent.held is None and parent.cleanup_receipt is None and not parent.retired
    assert d["port"]["calls"] and all(q["phase"] == "Owned" for q in d["port"]["calls"])


@pytest.mark.parametrize("allowed", [True, False])
@pytest.mark.parametrize("parent_retained", [True, False])
def test_no_CPU_reference_uses_original_GPU_cleanup_not_missing_CPU_adoption(
    retained, tmp_path, monkeypatch, allowed, parent_retained
):
    import os
    import threading
    from types import SimpleNamespace

    from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

    s = retained
    original.gpu.close_inventory(s, [original.gpu.original_reference(s["directory"], s["receipt"])])
    d = declared.__wrapped__(s, tmp_path, monkeypatch)
    monkeypatch.setattr(command, "KernelProcessHandle", original.gpu.o.owned.KernelProcessHandle)
    monkeypatch.setattr(
        command, "restore_owned_host", lambda *_a, **_k: pytest.fail("missing CPU adopted")
    )
    parent = object.__new__(OriginalNativeCustodian)
    parent.pid, parent.lock = os.getpid(), threading.RLock()
    parent.custody = SimpleNamespace(actor=command.identity(d["value"]["actor"]))
    parent.s1_pin = s["s"]["s1"].read_view_pin
    parent.held = parent.record = parent.cleanup_receipt = None
    parent.retired = False
    parent.owned_declaration = lambda: d["value"]  # Privileged origin/exit TEST port.
    parent.cleanup_snapshot = lambda: s["s"]["s1"].host_read()
    d["port"]["permission"] = allowed
    before = s["s"]["s1"].host_read()
    assert "sandbox_reference" not in before["operations"]

    def execute():
        return (
            command.execute("--cleanup-owned", None, original_native=parent)
            if parent_retained
            else command.execute("--cleanup-owned", d["path"])
        )

    if allowed:
        answer = execute()
        assert answer["current_owned_verified"] and answer["original_app_cleanup_recorded"]
        assert answer["sandbox_reference_sha256"] is None
        assert answer["cleanup_scope"] == "OriginalGPUOnly"
        assert not answer["physical_release_verified"] and not answer["settlement_authorized"]
        if parent_retained:
            assert answer["cleanup"]["cleanup_scope"] == "OriginalGPUOnly"
            assert not answer["cleanup"]["native_metadata_retired"]
        assert execute()["original_app_cleanup_recorded"]
    else:
        with pytest.raises(ValueError):
            execute()
    assert s["s"]["s1"].host_read() == before
    assert all(
        q["profile"] == runtime_permissions.PROFILE and q["phase"] == "Owned"
        for q in d["port"]["calls"]
    )


def test_no_CPU_fallback_is_not_a_new_private_CLI_input_option(retained, tmp_path, monkeypatch):
    s = retained
    original.gpu.close_inventory(s, [original.gpu.original_reference(s["directory"], s["receipt"])])
    d = declared.__wrapped__(s, tmp_path, monkeypatch)
    d["value"]["cleanup_scope"] = "OriginalGPUOnly"
    d["write"]()
    with pytest.raises(ValueError):
        command.execute("--cleanup-owned", d["path"])
    assert not d["port"]["calls"]  # No caller-selected omission flag.


@pytest.mark.parametrize("field", ["CPU", "GPU"])
@pytest.mark.parametrize("parent_retained", [True, False])
def test_present_but_invalid_reference_is_not_treated_as_absent(
    declared, monkeypatch, field, parent_retained
):
    from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian

    d = declared
    parent = object.__new__(OriginalNativeCustodian)
    parent.owned_declaration = lambda: d["value"]
    parent.cleanup_snapshot = lambda: d["s"]["s"]["s1"].host_read()
    parent.cleanup_gpu_owned = lambda *_: pytest.fail("invalid CPU downgraded to GPU-only")
    monkeypatch.setattr(
        command,
        "verify_reference" if field == "CPU" else "verify_inventory",
        lambda *_: (_ for _ in ()).throw(ValueError("TEST original CPU corrupt")),
    )
    with pytest.raises(ValueError):
        if parent_retained:
            command.execute("--cleanup-owned", None, original_native=parent)
        else:
            command.execute("--cleanup-owned", d["path"])
    assert not d["port"]["calls"]


def test_official_owned_inspection_no_actor_token_native_or_mutation(declared, capfd, monkeypatch):
    d = declared
    before = d["s"]["s"]["s1"].host_read()
    monkeypatch.setattr(
        command._Custody, "approve", lambda *_: pytest.fail("inspection opened actor")
    )
    d["value"]["permissions"]["token_file"] += ".missing"
    d["write"]()
    code, out, err = call(d, "--inspect-owned", capfd)
    result = json.loads(out)
    assert code == 0 and not err and result["snapshot_sha256"] == digest(before)
    assert not result["current_owned_verified"] and not result["original_app_cleanup_recorded"]
    assert d["s"]["s"]["s1"].host_read() == before and not d["port"]["calls"]


def test_check_then_cleanup_original_publication_restart_known_only(declared, capfd):
    d = declared
    assert call(d, "--check-owned", capfd)[0] == 0
    code, out, err = call(d, "--cleanup-owned", capfd)
    result = json.loads(out)
    assert code == 0 and not err and result["current_owned_verified"]
    assert result["original_app_cleanup_recorded"]
    assert not any(
        result[k]
        for k in (
            "parent_stopped",
            "root_detached",
            "execution_enabled",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    code, out, err = call(d, "--cleanup-owned", capfd)
    assert code == 0 and not err
    assert not json.loads(out)["cleanup"]["gpu"]["member_results"]
    assert not json.loads(out)["cleanup"]["sandbox_results"]
    assert all(q["phase"] == "Owned" for q in d["port"]["calls"])


@pytest.mark.parametrize("bad", ["origin", "kind", "snapshot", "actor", "extra", "profile"])
def test_bad_declaration_before_credentials_or_remote_effect(declared, capfd, bad):
    d = declared
    value = d["value"]
    if bad == "origin":
        value["permissions"]["origin"] = "http://localhost"
    elif bad == "kind":
        value["permissions"]["kind"] = "release"
    elif bad == "snapshot":
        value["expected_snapshot_sha256"] = "0" * 64
    elif bad == "actor":
        value["actor"]["start_ticks"] += 1
    else:
        value[bad] = "bad"
    d["write"]()
    code, out, err = call(d, "--check-owned", capfd)
    assert (code, out, err) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert not d["port"]["calls"]


@pytest.mark.parametrize("kind", ["mode", "symlink", "hardlink", "duplicate-json"])
def test_private_command_file_custody_denial_no_native_or_credential_output(declared, capfd, kind):
    d = declared
    path = Path(d["path"])
    if kind == "mode":
        path.chmod(0o644)
    elif kind == "symlink":
        original = path.with_suffix(".retained-TEST")
        path.rename(original)
        path.symlink_to(original)
    elif kind == "hardlink":
        path.with_suffix(".linked-TEST").hardlink_to(path)
    else:
        raw = path.read_bytes()
        path.write_bytes(b'{"profile":"bad",' + raw[1:])
    assert call(d, "--inspect-owned", capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert not d["port"]["calls"]


@pytest.mark.parametrize("bit", ["permission", "ownership"])
def test_current_central_denial_releases_both_original_flocks(declared, capfd, bit):
    d = declared
    d["port"][bit] = False
    assert call(d, "--cleanup-owned", capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    d["port"][bit] = True
    with original.restore(d["s"]) as owner:
        assert not owner.gpu.root_node.handler.authority.journal.state()["operations"].get(
            "deadline-stop-timer"
        )
        owner.current()


@pytest.mark.parametrize("file", ["command", "token"])
def test_input_or_token_replacement_during_central_io_fails_closed(declared, capfd, file):
    d = declared
    path = Path(d["path"]) if file == "command" else d["token"]

    def replace_input(_query):
        d["port"]["hook"] = lambda _q: None
        path.write_bytes(path.read_bytes() + b" ")  # Disposable TEST retained bytes only.

    d["port"]["hook"] = replace_input
    assert call(d, "--cleanup-owned", capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    with original.restore(d["s"]) as owner:
        assert (
            "deadline-stop-timer"
            not in owner.gpu.root_node.handler.authority.journal.state()["operations"]
        )


def test_owned_command_never_constructs_new_startup_or_source(declared, capfd, monkeypatch):
    def unexpected(*_args, **_kwargs):
        pytest.fail("Owned tried new admission/source/host installation")

    monkeypatch.setattr(runtime, "OriginalGPUHostRuntime", unexpected)
    monkeypatch.setattr(command, "GPUHostRecoveryPlan", command.GPUHostRecoveryPlan)
    monkeypatch.setattr(declared["s"]["cpu"]["remote"], "prepare_member", unexpected)
    assert call(declared, "--check-owned", capfd)[0] == 0


def test_owned_cli_known_receipt_output_loss_restart_not_reissued(declared, capfd, monkeypatch):
    d = declared
    original_print = print

    def lost(*_args, **_kwargs):
        raise OSError("TEST stdout lost after durable original receipts")

    with monkeypatch.context() as m:
        m.setattr(command, "print", lost, raising=False)
        assert call(d, "--cleanup-owned", capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    assert print is original_print
    code, out, err = call(d, "--cleanup-owned", capfd)
    assert code == 0 and not err
    result = json.loads(out)["cleanup"]
    assert not result["gpu"]["member_results"] and not result["sandbox_results"]


def test_owned_command_Unknown_CPU_create_exit2_not_completion(declared, capfd):
    from gpu_platform_evidence.runtime_dispatch import operation_id

    d = declared
    with original.restore(d["s"]) as owner:
        h = owner.sandbox.runtime.handler
        j = h.authority.journal
        j.append(
            "Dispatch",
            operation_id(j.binding, "create"),
            dict(operation="create", target_sha256=h.native.target.sha256),
        )
    code, out, err = call(d, "--cleanup-owned", capfd)
    result = json.loads(out)
    assert code == 2 and not err and not result["original_app_cleanup_recorded"]
    assert result["cleanup"]["sandbox_receipt"]["unresolved_operations"] == ["create"]


def test_inspect_help_owned_flags_without_opening_any_input(capfd):
    assert runtime.main(["--help"]) == 0
    assert "--cleanup-owned PRIVATE_RECOVERY" in capfd.readouterr().out


def test_competing_official_command_retains_existing_owner_no_partial_effect(declared, capfd):
    with original.restore(declared["s"]) as owner:
        assert call(declared, "--cleanup-owned", capfd) == (
            1,
            "",
            "RuntimeHostOwnedCommandRejected\n",
        )
        owner.current()
        assert (
            "deadline-stop-timer"
            not in owner.gpu.root_node.handler.authority.journal.state()["operations"]
        )


def test_approved_actor_birth_changed_during_central_io_denies_effect(declared, capfd):
    d = declared
    fixture = d["s"]["cpu"]["current_fixture"]
    actor = fixture["controller"]
    changes = []

    def changed(_query):
        d["port"]["hook"] = lambda _q: None
        fixture["controller"] = replace(actor, start_ticks=actor.start_ticks + 1)
        changes.append(fixture["controller"])

    d["port"]["hook"] = changed
    try:
        assert call(d, "--cleanup-owned", capfd) == (1, "", "RuntimeHostOwnedCommandRejected\n")
    finally:
        fixture["controller"] = actor
    assert len(changes) == 1 and changes[0] != actor
    with original.restore(d["s"]) as owner:
        assert (
            "deadline-stop-timer"
            not in owner.gpu.root_node.handler.authority.journal.state()["operations"]
        )


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_original_signed_pin_destination_constructed_no_discovery_or_new_pin(declared, monkeypatch):
    d = declared
    original_port = d["s"]["pin_fixture"]["port"]
    native = d["s"]["pin_fixture"]["native"]
    monkeypatch.setattr(command, "BpfDeviceKernel", lambda: native.kernel)  # TEST BPF syscall port.
    monkeypatch.setattr(command, "BpfCgroupDeviceLink", lambda _k: native.port)
    object_call = original_port._object
    monkeypatch.setattr(
        command.OriginalLinkPinPort, "_object", lambda _self, *a, **k: object_call(*a, **k)
    )
    inventory = d["s"]["s"]["s1"].host_read()["operations"]["gpu_references"]["response"]
    before = list(d["s"]["pin_fixture"]["state"]["calls"])
    port = command._link_port(inventory)
    assert (
        port.directory == original_port.directory
        and port.directory_pin == original_port.directory_pin
    )
    assert port.leaf == original_port.leaf
    assert before == d["s"]["pin_fixture"]["state"]["calls"]
    assert not port.attempted  # Constructor is no BPF_OBJ_PIN/GET or adoption.
