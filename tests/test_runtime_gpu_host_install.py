"""Real existing S1 SQLite/pidfds/OS codec; PID1/root/cgroup positives TEST-only.

No real unit creation, self/task placement, BPF/GPU/fence/return/settlement.
"""

import ctypes as c
import os
import socket
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_host_install as install
from gpu_platform_agent import runtime_sandbox_kernel as kernel
from gpu_platform_agent import systemd_private_manager as m
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan
from gpu_platform_evidence import canonical
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from test_nri_s1_install_journal import fixture, response
from test_systemd_private_manager import case as case
from test_systemd_private_manager import codec as codec
from test_systemd_private_manager import installed as installed
from test_systemd_private_manager import target as target


@pytest.fixture
def host(installed, tmp_path, monkeypatch):
    s = installed
    directory, registered, items, attempt = fixture(tmp_path)
    journal = S1InstallJournal(directory, registered, items, attempt)
    for row in journal.items:
        journal.begin_create(row)
        journal.record_response(row, response(row))
    scope = NodeScope(*(journal.header[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    s.original = replace(s.original, boot_id=scope.boot_id)
    s.policy = replace(s.policy, original=s.original)
    controller = ShimIdentity(
        os.getpid(),
        os.getppid(),
        101,
        scope.boot_id,
        0,
        0,
        "c" * 64,
        "/TEST-install",
        s.original.namespaces,
    )
    plan = GPUHostPlan(scope, attempt, journal.header["manifest_digest"], controller, s.original)
    s.plan = plan
    s.state["peer"] = s.original
    controls = dict(
        controller=controller,
        loss=None,
        changed_group=None,
        new=True,
        starts=[],
        pending=False,
        job="/org/freedesktop/systemd1/job/123",
        peer_loss=False,
    )
    original_bus = m._Bus
    real_fstat = os.fstat
    previous_stat = os.stat

    def stat(path, **kwargs):
        if path in {"/proc/1/ns/cgroup", "/proc/thread-self/ns/cgroup"}:
            return SimpleNamespace(
                st_ino=77
            )  # Explicit TEST host namespace, not actual Root access.
        return previous_stat(path, **kwargs)

    monkeypatch.setattr(install.os, "stat", stat)
    dirs = {}
    for role, group in [
        ("root", "/"),
        ("parent", plan.group("parent")),
        ("creator", plan.group("creator")),
    ]:
        path = tmp_path / ("cgroup-TEST-" + role)
        path.mkdir()
        dirs["/sys/fs/cgroup" + (group if group != "/" else "")] = (
            path,
            {"root": 1, "parent": 222, "creator": 333}[role],
        )

    class Bus(original_bus):
        def call(self, path, iface, method, arguments, signature, *, variant):
            if method != "StartTransientUnit":
                return super().call(path, iface, method, arguments, signature, variant=variant)
            name, props = arguments
            role = "parent" if name == plan.parent_unit else "creator"
            assert name == plan.unit(role) and props == plan.properties(role)
            assert (
                path == m.BASE and iface == m.IFACE + "Manager" and signature == "o" and not variant
            )
            assert journal.host_status()["operations"][role]["response"] is None
            assert not any(r[0] == role for r in controls["starts"])
            controls["starts"].append((role, name, props))
            unit = "/org/freedesktop/systemd1/unit/" + role + "TEST"
            s.paths[name] = unit
            for interface, prop, sig, value in [
                ("Unit", "Id", "s", name),
                ("Unit", "Description", "s", plan.description(role)),
                ("Unit", "InvocationID", "ay", [4 if role == "parent" else 5] * 16),
                ("Unit", "ActiveState", "s", "activating" if controls["pending"] else "active"),
                ("Unit", "SubState", "s", "active" if role == "parent" else "running"),
                ("Slice" if role == "parent" else "Scope", "ControlGroup", "s", plan.group(role)),
            ]:
                s.values[unit, interface, prop] = {"type": sig, "data": value}
            if role == "creator":
                controls["controller"] = replace(controller, cgroup=plan.group(role))
                for prop, kind, value in (
                    ("KillMode", "s", "control-group"),
                    ("KillSignal", "i", 15),
                    ("SendSIGKILL", "b", False),
                    ("TimeoutStopUSec", "t", 5_000_000),
                ):
                    s.values[unit, "Scope", prop] = {"type": kind, "data": value}
            if controls["loss"] == role:
                raise OSError("TEST accepted create reply lost")
            if controls["peer_loss"]:
                s.state["peer"] = replace(s.original, start_ticks=s.original.start_ticks + 1)
            return canonical({"type": "o", "data": [controls["job"]]})

    @contextmanager
    def opened(path, *, directory):
        assert directory and path in dirs
        fd = os.open(dirs[path][0], os.O_RDONLY | os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)

    def group(fd):
        inode = real_fstat(fd).st_ino
        role = next((r for r, (p, _) in dirs.items() if p.stat().st_ino == inode), None)
        assert role is not None
        value = dirs[role][1]
        if controls["changed_group"] == role:
            value += 1
        return kernel.CgroupIdentity(17, value, 0, 0, 0o40755)

    monkeypatch.setattr(m, "_Bus", Bus)
    monkeypatch.setattr(m, "thread_namespaces", lambda: controller.namespaces)
    monkeypatch.setattr(
        ShimIdentity,
        "inspect_kernel",
        lambda pid: s.original if pid == 1 else controls["controller"],
    )
    monkeypatch.setattr(install.os, "getuid", lambda: 0)
    monkeypatch.setattr(install.os, "getgid", lambda: 0)
    monkeypatch.setattr(install, "opened", opened)
    monkeypatch.setattr(kernel, "opened", opened)
    monkeypatch.setattr(kernel.CgroupIdentity, "read", group)
    monkeypatch.setattr(
        install.OriginalGPUHostInstaller,
        "_single_new_installer",
        lambda self: install.check(controls["new"]),
    )
    manager = m.PrivateSystemdManager(plan, s.policy)
    owner = install.OriginalGPUHostInstaller(journal, manager)
    state = SimpleNamespace(
        journal=journal,
        manager=manager,
        owner=owner,
        controls=controls,
        plan=plan,
        s=s,
        directory=directory,
        registered=registered,
        items=items,
        attempt=attempt,
    )
    try:
        yield state
    finally:
        owner.close()
        manager.close()
        journal.close()


def test_pre_CID_parent_then_SELF_scope_and_original_handle_not_authority(host):
    h = host
    assert "target_sha256" not in h.plan.record() and "container_id" not in h.plan.record()
    for role in ("parent", "creator"):
        result = h.owner.install(role)
        assert result["native_invoked"]
        assert all(result[k] is False for k in result if k.endswith(("verified", "authorized")))
        assert not h.owner.install(role)["native_invoked"]
    with h.owner.creator_handle() as held:
        assert held.inspect().cgroup == h.plan.group("creator")
        assert held.inspect().pid == os.getpid()
    assert [r[0] for r in h.controls["starts"]] == ["parent", "creator"]
    assert h.journal.host_status()["unknown_request_outcome"] is False
    assert h.journal.durable_status()["host_installation_pending"]
    with pytest.raises(ValueError, match="S1HostCleanupRequired"):
        h.journal.rollback_review()  # Kube UID cleanup cannot silently ignore live host units.


def test_pending_parent_unknown_never_creates_creator_or_adopts_matching_unit(host):
    h = host
    h.controls["loss"] = "parent"
    with pytest.raises(m.PrivateManagerError):
        h.owner.install("parent")
    assert h.journal.host_status()["unknown_request_outcome"]
    assert h.journal.durable_status()["unknown_request_outcome"]
    assert len(h.controls["starts"]) == 1
    h.manager.close()
    manager = m.PrivateSystemdManager(h.plan, h.s.policy)
    owner = install.OriginalGPUHostInstaller(h.journal, manager)
    try:
        with pytest.raises(ValueError):
            owner.install("parent")
        with pytest.raises(ValueError):
            owner.install("creator")
        with pytest.raises(ValueError):
            owner.creator_handle()
        assert len(h.controls["starts"]) == 1
    finally:
        owner.close()
        manager.close()


@pytest.mark.parametrize("role", ["parent", "creator"])
@pytest.mark.parametrize("durable", [False, True])
def test_Known_write_loss_preserves_original_intent_and_never_repeats_create(
    host, monkeypatch, role, durable
):
    h = host
    if role == "creator":
        h.owner.install("parent")
    record = h.journal.record_host_response

    def loss(*args):
        if durable:
            record(*args)
        raise OSError("TEST Known response lost")

    with monkeypatch.context() as patch:
        patch.setattr(h.journal, "record_host_response", loss)
        with pytest.raises(OSError):
            h.owner.install(role)
    count = len(h.controls["starts"])
    if durable:
        assert not h.owner.install(role)["native_invoked"]
    else:
        with pytest.raises(ValueError):
            h.owner.install(role)
    assert len(h.controls["starts"]) == count


@pytest.mark.parametrize("role", ["parent", "creator"])
def test_durable_Known_port_restart_uses_original_invocation_inode_birth_not_recapture(host, role):
    h = host
    h.owner.install("parent")
    if role == "creator":
        h.owner.install("creator")
    manager = m.PrivateSystemdManager(h.plan, h.s.policy)
    owner = install.OriginalGPUHostInstaller(h.journal, manager)
    try:
        assert not owner.install(role)["native_invoked"]
        h.controls["changed_group"] = "/sys/fs/cgroup" + h.plan.group(role)
        with pytest.raises(ValueError):
            owner.install(role)
    finally:
        owner.close()
        manager.close()


def test_old_creator_or_children_cannot_be_moved_and_creator_capture_requires_Known(host):
    h = host
    h.controls["new"] = False
    with pytest.raises(ValueError):
        h.owner.install("parent")
    assert h.journal.host_status()["operations"] == {} and h.controls["starts"] == []
    with pytest.raises(ValueError):
        h.owner.creator_handle()


def test_host_plan_cannot_rebind_attempt_scope_controller_or_namespace(host):
    h = host
    h.owner.install("parent")
    changed = replace(h.plan, controller=replace(h.plan.controller, start_ticks=102))
    with pytest.raises(ValueError, match="S1HostPlanChanged"):
        h.journal.begin_host_install(changed.record(), "parent")
    h.controls["controller"] = replace(h.plan.controller, namespaces=((1, 2), (3, 4), (5, 8)))
    with pytest.raises(m.PrivateManagerError):
        h.owner.install("creator")
    assert len(h.controls["starts"]) == 1


def test_unknown_host_intent_survives_real_S1_database_reopen(host):
    h = host
    h.journal.begin_host_install(h.plan.record(), "parent")
    head = h.journal.host_status()["event_head"]
    h.journal.close()
    h.journal.c = S1InstallJournal(h.directory, h.registered, h.items, h.attempt).c
    assert h.journal.host_status()["event_head"] == head
    assert h.journal.begin_host_install(h.plan.record(), "parent") == "UnknownRequestOutcome"
    with pytest.raises(ValueError):
        h.owner.install("parent")
    assert h.controls["starts"] == []


def test_atomic_original_S1_two_writer_host_intent_only_one_winner(host):
    h = host

    def begin(_):
        journal = S1InstallJournal(h.directory, h.registered, h.items, h.attempt)
        try:
            return journal.begin_host_install(h.plan.record(), "parent")
        finally:
            journal.close()

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(begin, range(32)))
    assert results.count("IntentDurable") == 1 and results.count("UnknownRequestOutcome") == 31
    assert h.controls["starts"] == []


@pytest.mark.parametrize("durable", [False, True])
def test_intent_write_failure_never_dispatches_and_durable_unknown_survives(
    host, monkeypatch, durable
):
    h = host
    begin = h.journal.begin_host_install

    def loss(*args):
        if durable:
            begin(*args)
        raise OSError("TEST intent reply lost")

    with monkeypatch.context() as patch:
        patch.setattr(h.journal, "begin_host_install", loss)
        with pytest.raises(OSError):
            h.owner.install("parent")
    assert h.controls["starts"] == []
    assert h.journal.host_status()["unknown_request_outcome"] is durable
    if durable:
        with pytest.raises(ValueError):
            h.owner.install("parent")
    else:
        assert h.owner.install("parent")["native_invoked"]


def test_creator_before_parent_rejected_without_intent_or_effect(host):
    with pytest.raises(ValueError):
        host.owner.install("creator")
    assert host.journal.host_status()["operations"] == {} and host.controls["starts"] == []


@pytest.mark.parametrize(
    "job",
    ["/org/freedesktop/systemd1/unit/test", "/org/freedesktop/systemd1/job/0", "/other/123", 123],
)
def test_untrusted_job_reply_does_not_become_Known_or_allow_retry(host, job):
    host.controls["job"] = job
    with pytest.raises(m.PrivateManagerError):
        host.owner.install("parent")
    assert host.journal.host_status()["unknown_request_outcome"]
    assert len(host.controls["starts"]) == 1
    assert host.journal.host_status()["operations"]["parent"]["response"] is None


def test_original_peer_lost_during_create_rejects_response_preserves_intent(host):
    host.controls["peer_loss"] = True
    with pytest.raises(m.PrivateManagerError):
        host.owner.install("parent")
    assert host.journal.host_status()["unknown_request_outcome"]
    assert len(host.controls["starts"]) == 1


def test_pending_metadata_timeout_retains_unknown_never_recreates(host):
    host.controls["pending"] = True
    owner = install.OriginalGPUHostInstaller(host.journal, host.manager, timeout=0.01)
    try:
        with pytest.raises(ValueError):
            owner.install("parent")
        host.controls["pending"] = False
        with pytest.raises(ValueError):
            owner.install("parent")
        assert len(host.controls["starts"]) == 1
        assert host.journal.host_status()["unknown_request_outcome"]
    finally:
        owner.close()


@pytest.mark.parametrize("field", ["start_ticks", "executable_sha256", "cgroup"])
def test_original_SELF_changed_before_effect_rejected(host, field):
    values = {"start_ticks": 102, "executable_sha256": "d" * 64, "cgroup": "/other"}
    host.controls["controller"] = replace(host.plan.controller, **{field: values[field]})
    with pytest.raises(ValueError):
        host.owner.install("parent")
    assert host.controls["starts"] == [] and host.journal.host_status()["operations"] == {}


def test_original_root_inode_changed_before_effect_rejected(host):
    host.controls["changed_group"] = "/sys/fs/cgroup"
    with pytest.raises(ValueError):
        host.owner.install("parent")
    assert host.controls["starts"] == [] and host.journal.host_status()["operations"] == {}


@pytest.mark.parametrize("property,value", [("InvocationID", [6] * 16), ("Description", "foreign")])
def test_Known_unit_identity_change_not_adopted_or_recreated(host, property, value):
    host.owner.install("parent")
    path = host.s.paths[host.plan.parent_unit]
    host.s.values[path, "Unit", property]["data"] = value
    with pytest.raises(ValueError):
        host.owner.install("parent")
    assert len(host.controls["starts"]) == 1
    assert not host.journal.host_status()["unknown_request_outcome"]


def test_host_journal_readonly_detached_results_conflict_and_immutable_history(host):
    h = host
    h.owner.install("parent")
    status = h.journal.host_status()
    result = status["operations"]["parent"]["response"]
    assert h.journal.record_host_response(h.plan.record(), "parent", result) == "AlreadyRecorded"
    result["invocation"] = "7" * 32
    with pytest.raises(ValueError, match="S1HostResponseConflict"):
        h.journal.record_host_response(h.plan.record(), "parent", result)
    assert h.journal.host_status()["event_head"] == status["event_head"]
    readonly = S1InstallJournal(h.directory, h.registered, h.items, h.attempt, read_only=True)
    try:
        assert readonly.host_status() == h.journal.host_status()
        with pytest.raises(ValueError, match="ReadOnly"):
            readonly.begin_host_install(h.plan.record(), "creator")
        with pytest.raises(sqlite3.DatabaseError):
            readonly.c.execute("DELETE FROM events")
    finally:
        readonly.close()
    for sql in ("DELETE FROM events", "UPDATE events SET body='{}'", "DELETE FROM scope"):
        with pytest.raises(sqlite3.IntegrityError):
            h.journal.c.execute(sql)


def test_host_manager_has_no_deadline_reader_or_general_unit_mutation(host):
    with pytest.raises(m.PrivateManagerError):
        host.manager.reader()
    with pytest.raises(m.PrivateManagerError):
        host.manager(
            [
                "/usr/bin/busctl",
                "--address=" + host.plan.address,
                "--json=short",
                "--timeout=5s",
                "call",
                m.DEST,
                m.BASE,
                m.IFACE + "Manager",
                "StartTransientUnit",
                "s",
                host.plan.parent_unit,
            ]
        )
    assert host.controls["starts"] == []


def test_private_cgroup_namespace_cannot_supply_host_root_installation(host, monkeypatch):
    previous = os.stat

    def stat(path, **kwargs):
        if path == "/proc/thread-self/ns/cgroup":
            return SimpleNamespace(st_ino=88)
        return previous(path, **kwargs)

    monkeypatch.setattr(install.os, "stat", stat)
    with pytest.raises(ValueError):
        install.OriginalGPUHostInstaller(host.journal, host.manager)
    with pytest.raises(ValueError):
        host.owner.install("parent")
    assert host.controls["starts"] == [] and host.journal.host_status()["operations"] == {}


@pytest.mark.parametrize(
    "which,fields",
    [
        ("controller", {"uid": 1000}),
        ("init", {"pid": 2}),
        ("controller", {"boot_id": "11111111-1111-4111-8111-111111111111"}),
    ],
)
def test_nonoriginal_host_plan_root_PID1_boot_constraints(host, which, fields):
    with pytest.raises(ValueError):
        replace(host.plan, **{which: replace(getattr(host.plan, which), **fields)})
    assert host.controls["starts"] == []


def test_creator_cannot_reuse_parent_invocation_in_durable_response(host):
    h = host
    h.owner.install("parent")
    h.owner.install("creator")
    current = h.journal.host_status()
    # A new local journal replays only the parent, then rejects reused invocation.
    directory = h.directory.parent / "other-TEST-journal"
    directory.mkdir(mode=0o700)
    journal = S1InstallJournal(directory, h.registered, h.items, h.attempt)
    try:
        for row in journal.items:
            journal.begin_create(row)
            journal.record_response(row, response(row))
        journal.begin_host_install(h.plan.record(), "parent")
        journal.record_host_response(
            h.plan.record(), "parent", current["operations"]["parent"]["response"]
        )
        journal.begin_host_install(h.plan.record(), "creator")
        result = dict(current["operations"]["creator"]["response"])
        result["invocation"] = current["operations"]["parent"]["response"]["invocation"]
        before = journal.host_status()
        with pytest.raises(ValueError, match="S1HostInvocationReused"):
            journal.record_host_response(h.plan.record(), "creator", result)
        assert journal.host_status() == before
    finally:
        journal.close()


def test_real_OS_transient_codec_closed_SELF_properties_without_PID1_mutation(codec):
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    with left, right:
        # The real codec only builds/reads a message. No sd_bus_call/host effect.
        bus = m._Bus(codec, left)
        msg = c.c_void_p()
        try:
            assert (
                codec.sd_bus_message_new_method_call(
                    bus.bus,
                    c.byref(msg),
                    m.DEST.encode(),
                    m.BASE.encode(),
                    (m.IFACE + "Manager").encode(),
                    b"StartTransientUnit",
                )
                >= 0
            )
            props = [
                ("Description", "s", "TEST"),
                ("Slice", "s", "TEST.slice"),
                ("Delegate", "b", True),
                ("PIDs", "au", [os.getpid()]),
                ("KillMode", "s", "control-group"),
                ("KillSignal", "i", 15),
                ("SendSIGKILL", "b", False),
                ("TimeoutStopUSec", "t", 5_000_000),
            ]
            bus._transient_arguments(msg, "TEST.scope", props)
            assert codec.sd_bus_message_get_signature(msg, 1) == b"ssa(sv)a(sa(sv))"
            assert codec.sd_bus_message_seal(msg, 1, 5_000_000) >= 0
            assert codec.sd_bus_message_rewind(msg, 1) >= 0
            assert bus._basic(msg, "s") == "TEST.scope" and bus._basic(msg, "s") == "fail"
            bus._enter(msg, "a", "(sv)")
            for prop, signature, value in props:
                bus._enter(msg, "r", "sv")
                assert bus._basic(msg, "s") == prop
                bus._enter(msg, "v", signature)
                decoded = (
                    bus._array(msg, "u", 1, lambda: bus._basic(msg, "u"))
                    if signature == "au"
                    else bus._basic(msg, signature)
                )
                assert decoded == value
                bus._exit(msg)
                bus._exit(msg)
            bus._exit(msg)
            assert bus._array(msg, "(sa(sv))", 0, lambda: None) == []
            assert codec.sd_bus_message_at_end(msg, 1) > 0
        finally:
            if msg.value:
                codec.sd_bus_message_unref(msg)
            bus.close()
