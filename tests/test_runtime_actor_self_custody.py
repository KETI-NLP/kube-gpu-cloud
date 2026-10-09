"""Real local pidfds/S1/child; SELF/root/PID1 placements are TEST projections.

No actual host unit, kubelet movement, native GPU, return or accounting proof.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import replace

import pytest
from gpu_platform_agent import runtime_host_owned_command as command
from gpu_platform_agent.runtime_cri_peer import CRIPeerError, KernelProcessHandle
from gpu_platform_agent.runtime_gpu_host_runtime import startup_diagnostic
from gpu_platform_agent.systemd_private_manager import PrivateManagerError
from test_runtime_gpu_host_runtime import case as case
from test_runtime_gpu_host_runtime import codec as codec
from test_runtime_gpu_host_runtime import daemon_elf as daemon_elf
from test_runtime_gpu_host_runtime import host as host
from test_runtime_gpu_host_runtime import installed as installed
from test_runtime_gpu_host_runtime import startup as startup
from test_runtime_gpu_host_runtime import target as target

DENIED = (ValueError, CRIPeerError, OSError, PrivateManagerError)


@pytest.fixture
def custody(host):
    with ExitStack() as stack:
        guard = command._Custody(stack)
        guard.approve(host.plan.controller)
        yield guard


def placed(host, custody):
    host.owner.install("parent")
    host.owner.install("creator")
    custody.place_self(host.owner)
    return custody.self_placement[1]


def test_same_held_actor_fd_after_known_SELF_without_rewriting_actor_or_S1(host, custody):
    before, old_fd = custody.actor, custody.handle.fd
    held = placed(host, custody)
    head = host.journal.host_read()["event_head"]
    assert custody.actor is before and custody.handle.fd == old_fd
    assert held.fd != old_fd and held.original == replace(before, cgroup=host.plan.group("creator"))
    assert custody.handle.original == before
    with pytest.raises(CRIPeerError):
        custody.handle.inspect()  # Old full identity is NOT silently rewritten.
    for _ in range(3):
        custody.current()
        custody.clock()
    assert host.journal.host_read()["event_head"] == head
    assert [r[0] for r in host.controls["starts"]] == ["parent", "creator"]
    assert not host.journal.host_read()["unknown_request_outcome"]


def test_no_automatic_cgroup_exception_without_explicit_known_binding(host, custody):
    host.owner.install("parent")
    host.owner.install("creator")
    with pytest.raises(DENIED):
        custody.current()
    assert custody.self_placement is None


@pytest.mark.parametrize("phase", ["none", "parent", "creator-unknown"])
def test_missing_or_unknown_creator_never_adopted(host, custody, phase):
    if phase != "none":
        host.owner.install("parent")
    if phase == "creator-unknown":
        host.controls["loss"] = "creator"
        with pytest.raises(PrivateManagerError):
            host.owner.install("creator")
    before = host.journal.host_read()
    with pytest.raises(DENIED):
        custody.place_self(host.owner)
    assert custody.self_placement is None and host.journal.host_read() == before


@pytest.mark.parametrize(
    "field,value",
    [
        ("start_ticks", 102),
        ("parent_pid", 987654),
        ("uid", 1),
        ("gid", 1),
        ("boot_id", "11111111-1111-1111-1111-111111111111"),
        ("executable_sha256", "d" * 64),
        ("cgroup", "/foreign"),
        ("namespaces", ((101, 102), (103, 104), (105, 106))),
    ],
)
@pytest.mark.parametrize("bound", [False, True])
def test_every_incarnation_field_stays_exact_across_SELF(host, custody, field, value, bound):
    host.owner.install("parent")
    host.owner.install("creator")
    if bound:
        custody.place_self(host.owner)
    host.controls["controller"] = replace(host.controls["controller"], **{field: value})
    before = host.journal.host_read()
    with pytest.raises(DENIED):
        custody.current() if bound else custody.place_self(host.owner)
    assert host.journal.host_read() == before


@pytest.mark.parametrize("fault", ["original-fd", "placed-fd", "group", "peer", "binding"])
def test_original_or_placed_custody_replacement_denies_without_repair(host, custody, fault):
    held = placed(host, custody)
    if fault == "original-fd":
        custody.handle.close()
    elif fault == "placed-fd":
        held.close()
    elif fault == "group":
        host.controls["changed_group"] = "/sys/fs/cgroup" + host.plan.group("creator")
    elif fault == "peer":
        host.s.state["peer"] = replace(host.s.original, start_ticks=host.s.original.start_ticks + 1)
    else:
        custody.self_placement = tuple(list(custody.self_placement))
    before = host.journal.host_read()
    with pytest.raises(DENIED):
        custody.current()
    assert host.journal.host_read() == before


def test_one_time_binding_reapproval_and_concurrent_current_readonly(host, custody):
    placed(host, custody)
    before = host.journal.host_read()
    with pytest.raises(DENIED):
        custody.place_self(host.owner)
    with pytest.raises(DENIED):
        custody.approve(host.controls["controller"])
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(lambda _: custody.current(), range(16))) == [None] * 16
    assert host.journal.host_read() == before


def test_concurrent_explicit_binding_has_exactly_one_winner(host, custody):
    host.owner.install("parent")
    host.owner.install("creator")

    def bind(_):
        try:
            custody.place_self(host.owner)
        except DENIED:
            return False
        return True

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(bind, range(16)))
    assert results.count(True) == 1
    custody.current()


def test_both_creator_and_custody_duplicate_existing_fd_never_reopen_SELF(
    host, custody, monkeypatch
):
    host.owner.install("parent")
    host.owner.install("creator")
    original = KernelProcessHandle.__init__
    supplied = []

    def duplicate(self, actor, *, kernel_fd=None):
        assert kernel_fd is not None
        supplied.append(kernel_fd)
        original(self, actor, kernel_fd=kernel_fd)

    monkeypatch.setattr(KernelProcessHandle, "__init__", duplicate)
    custody.place_self(host.owner)
    held = custody.self_placement[1]
    with host.owner.creator_handle(kernel_handle=held) as creator:
        assert creator.inspect() == held.inspect()
    assert supplied == [custody.handle.fd, held.fd]


def test_binding_current_loss_keeps_published_duplicate_deny_only(host, custody, monkeypatch):
    host.owner.install("parent")
    host.owner.install("creator")
    with monkeypatch.context() as patch:
        patch.setattr(
            custody, "current", lambda: (_ for _ in ()).throw(OSError("TEST current loss"))
        )
        with pytest.raises(OSError):
            custody.place_self(host.owner)
    assert custody.self_placement is custody.self_pin
    custody.current()
    with pytest.raises(DENIED):
        custody.place_self(host.owner)


def test_uncertain_stack_retains_original_and_placed_fds_until_explicit_drain(host):
    stack = ExitStack()
    guard = command._Custody(stack)
    guard.approve(host.plan.controller)
    held = placed(host, guard)
    retained = stack.pop_all()
    stack.close()
    guard.current()
    original_fd, placed_fd = guard.handle.fd, held.fd
    os.fstat(original_fd)
    os.fstat(placed_fd)
    retained.close()
    assert guard.handle.fd is held.fd is None
    with pytest.raises(DENIED):
        guard.current()


def test_full_original_runtime_start_AFTER_SELF_keeps_same_custody_and_real_child(startup):
    s = startup
    with ExitStack() as stack:
        guard = command._Custody(stack)
        guard.approve(s.host.plan.controller)
        owner = s.session.start(self_custody=guard, **s.inputs)
        guard.current()
        assert owner is s.session.owner
        assert owner.creator.original == guard.self_placement[1].original
        assert owner.daemon_handle.inspect().parent_pid == os.getpid()
        assert s.session.startup_stage == "ready"
        assert s.session.stop() == 0
        guard.current()  # Child exit is NOT SELF or physical GPU return.
        assert all(
            s.session.status()[k] is False
            for k in (
                "allocation_authority_verified",
                "physical_release_verified",
                "settlement_authorized",
            )
        )


@pytest.mark.parametrize("durable", [False, True])
def test_creator_response_loss_never_self_bind_or_daemon_retry(startup, monkeypatch, durable):
    s = startup
    record = s.host.journal.record_host_response

    def loss(plan, role, value):
        if role == "creator":
            if durable:
                record(plan, role, value)
            raise OSError("TEST Known response lost")
        return record(plan, role, value)

    with ExitStack() as stack:
        guard = command._Custody(stack)
        guard.approve(s.host.plan.controller)
        monkeypatch.setattr(s.host.journal, "record_host_response", loss)
        with pytest.raises(OSError):
            s.session.start(self_custody=guard, **s.inputs)
        assert guard.self_placement is None and s.session.process is None
        with pytest.raises(DENIED):
            s.session.start(self_custody=guard, **s.inputs)
        assert [r[0] for r in s.host.controls["starts"]] == ["parent", "creator"]


def test_SELF_custody_stage_is_closed_non_authority_diagnostic():
    assert startup_diagnostic("self-custody") == {
        "event": "RuntimeGPUHostStartupDiagnostic",
        "stage": "self-custody",
        "authority": False,
    }


def test_new_guard_cannot_adopt_post_SELF_actor_as_original_owner(host, custody):
    placed(host, custody)
    before = host.journal.host_read()
    with ExitStack() as stack:
        new = command._Custody(stack)
        with pytest.raises(DENIED):
            new.approve(host.plan.controller)
        newer = command._Custody(stack)
        newer.approve(host.controls["controller"])
        with pytest.raises(DENIED):
            newer.place_self(host.owner)
    assert host.journal.host_read() == before


def test_current_does_not_invert_host_bootstrap_callback_lock_order(host, custody):
    placed(host, custody)

    def callback():
        with host.owner.lock:
            custody.current()

    with ThreadPoolExecutor(max_workers=1) as pool:
        with custody.self_lock:
            pool.submit(callback).result(timeout=5)


@pytest.mark.parametrize("fault", ["bytes", "inode", "mode"])
def test_retained_private_input_stays_pinned_after_SELF(startup, tmp_path, fault):
    path = tmp_path / "private-input.json"
    path.write_bytes(b"TEST original input")
    path.chmod(0o600)
    with ExitStack() as stack:
        guard = command._Custody(stack)
        assert guard.retain(str(path), 100) == b"TEST original input"
        guard.approve(startup.host.plan.controller)
        placed(startup.host, guard)
        if fault == "bytes":
            path.write_bytes(b"TEST changed input")
        elif fault == "mode":
            path.chmod(0o644)
        else:
            replacement = tmp_path / "replacement.json"
            replacement.write_bytes(path.read_bytes())
            replacement.chmod(0o600)
            replacement.replace(path)
        with pytest.raises(DENIED):
            guard.current()


def test_placed_binding_failure_closes_only_own_duplicate(host, custody, monkeypatch):
    host.owner.install("parent")
    host.owner.install("creator")
    inspect = host.owner.inspect_known
    calls = 0
    captured = []
    create = KernelProcessHandle.__init__

    def capture(self, actor, *, kernel_fd=None):
        create(self, actor, kernel_fd=kernel_fd)
        captured.append(self)

    def changed(role):
        nonlocal calls
        calls += 1
        if calls == 3:
            raise OSError("TEST metadata response lost after duplicate")
        return inspect(role)

    monkeypatch.setattr(KernelProcessHandle, "__init__", capture)
    monkeypatch.setattr(host.owner, "inspect_known", changed)
    with pytest.raises(OSError):
        custody.place_self(host.owner)
    assert len(captured) == 1 and captured[0].fd is None
    assert custody.self_placement is None and custody.handle.fd is not None
    os.fstat(custody.handle.fd)


@pytest.mark.parametrize("durable", [False, True])
def test_changed_private_input_at_daemon_intent_denies_spawn_and_retry(
    startup, tmp_path, monkeypatch, durable
):
    s = startup
    path = tmp_path / "retained.json"
    path.write_bytes(b"TEST original input")
    path.chmod(0o600)
    record = s.host.journal.host_daemon_event

    def change(plan, request, phase, value=None):
        if phase == "HostDaemonIntent":
            if durable:
                result = record(plan, request, phase, value)
            else:
                result = "IntentDurable"  # TEST reply loss; no fabricated S1 record.
            path.write_bytes(b"TEST changed input")
            return result
        return record(plan, request, phase, value)

    with ExitStack() as stack:
        guard = command._Custody(stack)
        guard.retain(str(path), 100)
        guard.approve(s.host.plan.controller)
        monkeypatch.setattr(s.host.journal, "host_daemon_event", change)
        with pytest.raises(DENIED):
            s.session.start(self_custody=guard, **s.inputs)
        assert s.session.process.child is None and guard.self_placement is not None
        assert s.session.attempted
        with pytest.raises(DENIED):
            s.session.start(self_custody=guard, **s.inputs)


def test_foreign_process_denied_before_possibly_inherited_mutex(host, custody, monkeypatch):
    placed(host, custody)

    class MustNotEnter:
        def __enter__(self):
            raise AssertionError("Inherited mutex touched")

        def __exit__(self, *_):
            raise AssertionError("Inherited mutex touched")

    custody.self_lock = MustNotEnter()
    with monkeypatch.context() as patch:
        patch.setattr(command.os, "getpid", lambda: custody.pid + 1)
        with pytest.raises(ValueError):
            custody.place_self(host.owner)
        with pytest.raises(ValueError):
            custody.current()
