"""Actual local original Connect/kernel/store/ELF/metadata transport.

Root/controller capabilities and central/Pod/native rights are TEST projections;
no host namespace, OS unit, rootful runc, GPU or actual pilot acceptance.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Event
from types import SimpleNamespace

import pytest
import test_runtime_sandbox_launch as launch
from gpu_platform_agent import runtime_sandbox_current as current
from gpu_platform_agent import runtime_sandbox_inputs as inputs
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_sandbox_installation import OriginalSandboxInstaller
from gpu_platform_agent.runtime_sandbox_launch import OriginalSandboxLaunchInputs
from gpu_platform_agent.systemd_private_manager import PrivateManagerPolicy

target = launch.target
elf = launch.elf
base = launch.setup
oracle = launch.oracle
original_go_manager = launch.original_go_manager


@pytest.fixture
def setup(base, monkeypatch):
    s = base
    controller = replace(ShimIdentity.inspect_kernel(os.getpid()), uid=0, gid=0)
    manager = replace(controller, pid=1, parent_pid=0, executable_sha256="a" * 64)
    held = []

    class Held:
        def __init__(self, identity):
            assert identity == controller
            self.closed = False
            held.append(self)

        def inspect(self):
            assert not self.closed
            return controller

        def close(self):
            self.closed = True

    monkeypatch.setattr(current, "KernelProcessHandle", Held)
    monkeypatch.setattr(current, "capabilities", lambda: (current.ADMISSION_CAPS,) * 3)
    monkeypatch.setattr(current, "root_directory", lambda _fd: None)  # TEST Root only.

    def no_os(*_a, **_k):
        pytest.fail("publication opened OS connection before authenticated first caller")

    monkeypatch.setattr(current.PrivateSystemdManager, "__init__", no_os)
    factory = s["factory"]
    installer = OriginalSandboxInstaller(
        controller,
        PrivateManagerPolicy(manager, "a" * 64, "/approved/libsystemd.so", "b" * 64),
        factory["binary"],
        factory["binary_sha256"],
        factory["runtime_root"],
        factory["root_pin"],
    )
    factory.update(
        current_reader=installer,
        permission_remote=s["original"].remote,
        deadline_anchor_sha256="c" * 64,
    )
    s.update(installer=installer, held=held)
    return s


def resolve(s, original):
    return s["installer"].resolve(
        s["source"], s["original"], original, s["arguments"]["expected_spec_sha256"]
    )


def test_pre_CID_inputs_have_no_placeholder_target_or_current_callback(setup):
    s = setup
    assert not callable(s["installer"])
    inputs.validate_factory(s["factory"])
    assert s["held"] == []  # No PID1/controller IO before original publication.
    with pytest.raises(inputs.SandboxInputsError):
        inputs.capture(
            s["source"], s["original"], **(s["arguments"] | {"current_reader": s["installer"]})
        )
    launch.unclaimed(s)


def test_resolve_only_original_receipt_Connect_bundle_and_same_existing_factory(setup):
    s = setup
    before = len(os.listdir("/proc/self/fd"))
    with launch.origin_scope(s) as original:
        reader = resolve(s, original)
        try:
            assert type(reader) is current.InstalledSandboxCurrent
            assert reader.original_shim == original.identity
            assert reader.authority is reader.manager is None
            installation = reader.installation
            assert installation.member_sha256 == s["source"].member.sha256
            assert installation.receipt_sha256 == s["source"].receipt_sha256
            assert installation.container_id == s["source"].container_id
            assert installation.bundle == original.endpoint.bundle
            assert installation.bundle_pin == original.endpoint.bundle_pin
            assert installation.spec_sha256 == s["arguments"]["expected_spec_sha256"]
            inputs.validate_factory(s["factory"] | {"current_reader": reader})
            assert s["factory"]["current_reader"] is s["installer"]
            launch.unclaimed(s)
        finally:
            reader.close_unbound()
    assert len(os.listdir("/proc/self/fd")) == before
    assert all(h.closed for h in s["held"])


@pytest.mark.parametrize(
    "bad", ["binary", "binary_sha256", "runtime_root", "root_pin", "remote", "anchor", "os"]
)
def test_closed_template_factory_rejects_substitution_before_any_handle(setup, bad):
    s = setup
    factory = dict(s["factory"])
    if bad == "remote":
        factory["permission_remote"] = object()
    elif bad == "anchor":
        factory.pop("deadline_anchor_sha256")
    elif bad == "os":
        factory["os_reader"] = object()
    else:
        factory[bad] = object()
    with pytest.raises((inputs.SandboxInputsError, current.SandboxCurrentError)):
        inputs.validate_factory(factory)
    assert s["held"] == []
    launch.unclaimed(s)


@pytest.mark.parametrize("bad", ["receipt", "CID", "boot", "origin", "closed", "policy"])
def test_original_custody_mismatch_never_adopts_or_claims(setup, bad):
    s = setup
    with launch.origin_scope(s) as original:
        source, installer, value = s["source"], s["installer"], original
        if bad == "receipt":
            source = replace(source, receipt_sha256="d" * 64)
        elif bad == "CID":
            source = replace(source, container_id="d" * 64)
        elif bad == "boot":
            source = replace(
                source,
                member=replace(source.member, boot_id="11111111-1111-4111-8111-111111111111"),
            )
        elif bad == "origin":
            value = SimpleNamespace(identity=original.identity, endpoint=original.endpoint)
        elif bad == "closed":
            original.close()
        else:
            object.__setattr__(installer, "binary_sha256", "d" * 64)
        with pytest.raises(ValueError):
            installer.resolve(source, s["original"], value, s["arguments"]["expected_spec_sha256"])
    assert s["held"] == []
    launch.unclaimed(s)


def test_post_IO_origin_loss_closes_only_new_unbound_handle(setup, monkeypatch):
    s = setup
    actual = current.InstalledSandboxCurrent._access

    def access(self, admission):
        actual(self, admission)
        original.close()

    monkeypatch.setattr(current.InstalledSandboxCurrent, "_access", access)
    with launch.origin_scope(s) as original:
        with pytest.raises(ValueError):
            resolve(s, original)
    assert len(s["held"]) == 1 and s["held"][0].closed
    launch.unclaimed(s)


def test_unbound_cleanup_idempotent_but_bound_custody_remains_manager_owned(setup):
    s = setup
    with launch.origin_scope(s) as original:
        reader = resolve(s, original)
        authority = object()  # TEST ownership handover, not native authority/grant.
        reader.authority = authority
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda _: reader.close_unbound(), range(32)))
        assert not reader.closed and not s["held"][-1].closed
        assert reader.authority is authority
        reader.close()
        reader.close_unbound()
        assert s["held"][-1].closed


@pytest.mark.parametrize("failure", [None, "capture", "control", "ACK"])
def test_original_launch_assembly_resolves_before_capture_no_OS_or_new_genesis(
    setup, monkeypatch, failure
):
    s = setup
    with launch.source(s) as (member, owner, records, launches, _client, _genesis):
        assembly = member.launch_assembly
        assert type(assembly) is OriginalSandboxLaunchInputs
        assert assembly.factory["current_reader"] is s["installer"]
        # Existing source begins with the original held store bytes.
        if failure == "capture":

            def fail(*_a, **_k):
                raise inputs.SandboxInputsError()

            monkeypatch.setattr("gpu_platform_agent.runtime_sandbox_launch.capture", fail)
        elif failure == "control":

            def fail(*_a, **_k):
                raise inputs.SandboxInputsError()

            monkeypatch.setattr("gpu_platform_agent.runtime_sandbox_launch.PreCreateControl", fail)
        elif failure == "ACK":
            send = launch.supply.send

            def lost(channel, value, limit):
                if value.get("state") == "publish":
                    raise ValueError("TEST lost original publication ACK")
                return send(channel, value, limit)

            monkeypatch.setattr(launch.supply, "send", lost)
        finish = (
            (lambda: launch.c.command(s["process"], operation="supply-finish"))
            if failure is None
            else None
        )
        with launch.supply_f.serving(owner, allow_rejection=bool(failure), finish=finish):
            assert launch.begin(s, records) == {"rejected": False}
            assert launch.c.command(s["process"], operation="supply-publish") == {
                "rejected": bool(failure)
            }
        if failure in {"capture", "control"}:
            assert member.attempted
            assert member.control is None
            member.close()
            assert all(h.closed for h in s["held"])
        else:
            reader = member.control.factory["current_reader"]
            assert type(reader) is current.InstalledSandboxCurrent
            assert reader is member.plan.current_reader
            assert reader.original_shim == member.original.identity
            assert reader.authority is reader.manager is None
            assert member.control.first is None
            assert assembly.factory["current_reader"] is s["installer"]
            assert member.original.current() == reader.original_shim
            assert owner.member is member
            assert launches.is_dir()
            if failure == "ACK":
                source_record = records / "k8s.io" / (s["source"].container_id + ".json")
                raw, inode = source_record.read_bytes(), source_record.stat().st_ino
                handles = tuple(s["held"])
                with pytest.raises(launch.supply.DaemonSupplyError):
                    member.prepare(member.approved, {})
                assert (source_record.read_bytes(), source_record.stat().st_ino) == (raw, inode)
                assert tuple(s["held"]) == handles and member.plan.current_reader is reader
            member.close()
            assert reader.closed
        launch.unclaimed(s)


def test_binding_and_source_close_are_one_atomic_ownership_handover(setup, monkeypatch):
    s = setup
    entered, release, closing = Event(), Event(), Event()
    with launch.origin_scope(s) as original:
        reader = resolve(s, original)
        authority = SimpleNamespace(current_reader=reader, sandbox_preparation=s["original"])
        plan = SimpleNamespace(sha256="d" * 64)
        authority.sandbox_deadline_plan = plan
        native = SimpleNamespace(authority=authority)

        def os_reader(_plan):
            entered.set()
            assert release.wait(5)  # TEST barrier, not a native timeout or cancellation.

        def cleanup():
            closing.set()
            reader.close_unbound()

        monkeypatch.setattr(reader, "os_reader", os_reader)  # TEST ownership only; no OS grant.
        monkeypatch.setattr(reader, "descriptor", lambda *_a: {})
        with ThreadPoolExecutor(2) as pool:
            binding = pool.submit(reader.bind, authority, native, plan)
            assert entered.wait(5)
            close = pool.submit(cleanup)
            assert closing.wait(5) and not close.done()
            release.set()
            binding.result()
            close.result()
        assert reader.authority is authority and not reader.closed
        assert authority.sandbox_installation_reader is reader
        assert not s["held"][-1].closed
        reader.close()


def test_template_foreign_PID_denied_before_creator_lock(setup, monkeypatch):
    s = setup
    monkeypatch.setattr("gpu_platform_agent.runtime_sandbox_installation.os.getpid", lambda: 1)
    with pytest.raises(current.SandboxCurrentError):
        s["installer"].current()
