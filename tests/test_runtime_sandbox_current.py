"""Actual local first/restore/API/PG/journal; Root/PID1/OS/native are TEST fixtures.

No actual rootful runc, OS deadline enforcement, GPU or pilot acceptance.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import RLock

import pytest
import test_runtime_sandbox_deadline_install as deadline
import test_runtime_sandbox_provision as first
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_sandbox_current as current
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_provision import ProvisionError
from gpu_platform_agent.systemd_private_manager import PrivateManagerError
from gpu_platform_evidence import canonical
from test_administration import OPERATOR, membership
from test_runtime_sandbox_member import placement_case as placement_case
from test_runtime_sandbox_member import registry_case as registry_case
from test_runtime_sandbox_member import sandbox as sandbox

elf = first.elf
base = deadline.base


@pytest.fixture
def setup(base, monkeypatch):
    s = deadline.configure(base, monkeypatch)
    original_inspect = ShimIdentity.inspect_kernel
    controller = replace(
        original_inspect(os.getpid()),
        uid=0,
        gid=0,
        boot_id=s["target"].scope.boot_id,
        namespaces=((1, 2), (3, 4), (5, 6)),
    )
    manager = replace(
        controller, pid=1, parent_pid=0, start_ticks=111, executable_sha256="a" * 64, cgroup="/"
    )
    installation = current.SandboxNativeInstallation(
        controller,
        current.PrivateManagerPolicy(manager, "a" * 64, "/approved/libsystemd.so", "b" * 64),
        s["target"].member.sha256,
        s["target"].receipt_sha256,
        s["target"].container_id,
        s["target"].spec_sha256,
        s["kwargs"]["binary"],
        s["kwargs"]["binary_sha256"],
        str(s["root"]),
        s["kwargs"]["root_pin"],
        str(s["bundle"]),
        s["kwargs"]["bundle_pin"],
    )
    fixture = dict(
        controller=controller,
        manager=manager,
        live=True,
        caps=current.ADMISSION_CAPS,
        instances=[],
        held=[],
        reads=0,
        read_hook=lambda: None,
    )

    class Held:
        def __init__(self, original):
            assert original == fixture["controller"]
            self.closed = False
            fixture["held"].append(self)

        def inspect(self):
            assert not self.closed
            return fixture["controller"]

        def close(self):
            self.closed = True

    def inspect(pid):
        return fixture["controller"] if pid == os.getpid() else original_inspect(pid)

    def init(self, plan, policy, *, controller, worker=None):
        assert policy == s["installation"].manager
        assert controller == fixture["controller"]
        assert worker == s["native_current"].original_shim
        self.plan, self.policy, self.owner_pid, self.lock = plan, policy, os.getpid(), RLock()
        self.host = False  # Explicit TEST deadline port; never a host install profile.
        self.closed = False
        fixture["instances"].append(self)

    def manager_current(self):
        if (
            self.closed
            or not fixture["live"]
            or fixture["manager"] != s["installation"].manager.original
        ):
            raise PrivateManagerError()

    def read(self, argv):
        manager_current(self)
        fixture["reads"] += 1
        fixture["read_hook"]()
        return s["reader"].run(argv)

    def close(self):
        self.closed = True

    monkeypatch.setattr(current, "KernelProcessHandle", Held)
    monkeypatch.setattr(current.ShimIdentity, "inspect_kernel", inspect)
    monkeypatch.setattr(
        current, "thread_namespaces", lambda: fixture.get("view", fixture["controller"].namespaces)
    )
    monkeypatch.setattr(current, "capabilities", lambda: (fixture["caps"],) * 3)
    monkeypatch.setattr(current, "root_directory", lambda _fd: None)  # TEST Root projection.
    monkeypatch.setattr(current.PrivateSystemdManager, "__init__", init)
    monkeypatch.setattr(current.PrivateSystemdManager, "_current", manager_current)
    monkeypatch.setattr(
        current.PrivateSystemdManager, "_boot", lambda self: self.policy.original.boot_id
    )
    monkeypatch.setattr(current.PrivateSystemdManager, "__call__", read)
    monkeypatch.setattr(current.PrivateSystemdManager, "close", close)
    s["installation"], s["current_fixture"] = installation, fixture
    s["native_current"] = current.InstalledSandboxCurrent(installation, s["original"])
    s["kwargs"].update(current_reader=s["native_current"])
    s["kwargs"].pop("os_reader")
    try:
        yield s
    finally:
        s["native_current"].close()


def create(s, original, scope):
    handler, receipt = first.create(s, original, scope)
    handler.installer.run = s["run"]
    return handler, receipt


def restored(s, receipt, **kwargs):
    reader = current.InstalledSandboxCurrent(
        s["installation"], s["original"], original_shim=s.get("approved_worker")
    )
    options = dict(
        current_reader=reader,
        sandbox_preparation=s["original"],
        permission_remote=s["remote"],
        clock=lambda: s["now"],
    )
    try:
        result = bootstrap.restore(s["directory"], receipt, **(options | kwargs))
        result.handler.installer.run = s["run"]
        return result
    except Exception:
        reader.close()
        raise


@pytest.mark.parametrize("separate_mount", [False, True])
def test_first_installer_then_native_without_positive_callback_signed_exact_restore(
    setup, separate_mount
):
    s = setup
    if separate_mount:
        s["native_current"].close()
        controller = replace(s["installation"].controller, namespaces=((1, 99), (3, 4), (5, 6)))
        s["current_fixture"]["controller"] = controller
        s["installation"] = replace(s["installation"], controller=controller)
        s["native_current"] = current.InstalledSandboxCurrent(s["installation"], s["original"])
        s["kwargs"]["current_reader"] = s["native_current"]
    assert not s["native_current"](s["target"], "create").independent_deadline_current
    with first.caller(s) as (original, scope):
        h, receipt = create(s, original, scope)
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
        assert not h.authority.journal.state()["operations"]
        deadline.install(h)
        assert h.invoke("create")["native_invoked"]
        assert s["state"][0].independent_deadline_current is False  # Old callback never grants.
        assert h.invoke("start")["native_invoked"]
        body, _, _, _ = bootstrap.load(s["directory"], receipt)
        descriptor = body["sandbox_native_installation"]
        assert descriptor["installation"] == s["installation"].record()
        assert s["remote"].transport.token.encode() not in canonical(descriptor)
        history = h.authority.journal.bundle()
        h.authority.close()
        assert all(v.closed for v in s["current_fixture"]["instances"])
        s["original"].lost = True
        s["process_fixture"]["live"] = False
        with restored(s, receipt) as r:
            assert r.authority.journal.bundle() == history
            assert not r.invoke("create")["native_invoked"]
            assert not r.invoke("start")["native_invoked"]
            assert r.invoke("kill")["native_invoked"]
    assert [v for v in first.calls(s["root"]) if v != "state"] == ["create", "start", "kill"]


@pytest.mark.parametrize("bad", ["callback", "reader", "controller", "manager", "binary"])
def test_signed_restore_cannot_omit_substitute_or_rebase_installation(setup, bad):
    s = setup
    with first.caller(s) as (original, scope):
        h, receipt = create(s, original, scope)
        h.authority.close()
        options = {}
        if bad == "callback":
            options["current_reader"] = lambda *_: s["state"][0]
        elif bad == "reader":
            options["os_reader"] = s["reader"]
        elif bad == "controller":
            s["installation"] = replace(
                s["installation"], controller=replace(s["installation"].controller, start_ticks=222)
            )
            s["current_fixture"]["controller"] = s["installation"].controller
        elif bad == "manager":
            policy = s["installation"].manager
            s["installation"] = replace(
                s["installation"], manager=replace(policy, library_sha256="c" * 64)
            )
        else:
            s["installation"] = replace(s["installation"], binary_sha256="c" * 64)
        with pytest.raises((bootstrap.RuntimeBootstrapError, current.SandboxCurrentError)):
            restored(s, receipt, **options)
        assert bootstrap.inspect(s["directory"], receipt)["operations"] == {}
        assert not first.calls(s["root"])


@pytest.mark.parametrize("loss", ["source", "manager", "caps", "kernel", "reader"])
def test_new_start_revoked_but_same_owned_cleanup_does_not_require_source_or_timer(setup, loss):
    s = setup
    with first.caller(s) as (original, scope):
        h, _ = create(s, original, scope)
        deadline.install(h)
        h.invoke("create")
        history = h.authority.journal.bundle()
        fixture = s["current_fixture"]
        if loss == "source":
            s["original"].lost = True
        elif loss == "manager":
            fixture["live"] = False
        elif loss == "caps":
            fixture["caps"] = current.OWNED_CAPS
        elif loss == "kernel":
            s["kernel_fixture"]["live"] = False
        else:
            s["native_current"].reader.run = lambda *_: b""
        with pytest.raises(RuntimeHandlerError):
            h.invoke("start")
        assert h.authority.journal.bundle() == history
        assert h.invoke("kill")["native_invoked"]
    assert "start" not in first.calls(s["root"])


def test_current_operator_revocation_cannot_be_masked_by_native_CPU_access(h, setup):
    s = setup
    with first.caller(s) as (original, scope):
        handler, _ = create(s, original, scope)
        deadline.install(handler)
        handler.invoke("create")
        assert membership(h, target=OPERATOR).status_code == 200
        history = handler.authority.journal.bundle()
        for operation in ("start", "kill"):
            with pytest.raises(RuntimeHandlerError):
                handler.invoke(operation)
        assert handler.authority.journal.bundle() == history


def test_one_original_create_under_competing_calls_no_current_State_recursion(setup):
    s = setup
    with first.caller(s) as (original, scope):
        h, _ = create(s, original, scope)
        deadline.install(h)
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: h.invoke("create"), range(8)))
        assert sum(v["native_invoked"] for v in results) == 1
        assert first.calls(s["root"]).count("create") == 1


def test_receipt_loss_retains_original_unresolved_no_create_reexecution(setup, monkeypatch):
    s = setup
    with first.caller(s) as (original, scope):
        h, receipt = create(s, original, scope)
        deadline.install(h)
        append = h.authority.journal.append

        def loss(kind, *args):
            if kind == "Receipt" and args[-1].get("operation") == "create":
                raise OSError("TEST lost original receipt response")
            return append(kind, *args)

        with monkeypatch.context() as patch:
            patch.setattr(h.authority.journal, "append", loss)
            with pytest.raises(RuntimeHandlerError):
                h.invoke("create")
        assert h.authority.journal.state()["operations"]["create"]["exit_code"] is None
        history = h.authority.journal.bundle()
        h.authority.close()
        with restored(s, receipt) as r:
            with pytest.raises(RuntimeHandlerError):
                r.invoke("create")
            assert r.authority.journal.bundle() == history
            assert r.invoke("delete")["native_invoked"]
        assert first.calls(s["root"]).count("create") == 1


def test_actual_unprivileged_thread_status_is_not_root_CPU_authority():
    assert os.getuid() != 0
    with pytest.raises(current.SandboxCurrentError):
        current.capabilities()


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"CapEff: ffffffffffffffff\n",
        b"Uid: 0 0 0 0\nGid: 0 0 0 0\nCapEff: ffffffffffffffff\nCapPrm: ffffffffffffffff\nCapBnd: ffffffffffffffff\nCapEff: ffffffffffffffff\n",
    ],
)
def test_incomplete_duplicate_status_never_grants_root_authority(monkeypatch, raw):
    monkeypatch.setattr(current, "bounded_read", lambda path: raw)
    with pytest.raises(current.SandboxCurrentError):
        current.capabilities()


def test_complete_kernel_status_effective_permitted_bounding_are_all_required(monkeypatch):
    raw = b"Uid: 0 0 0 0\nGid: 0 0 0 0\nCapEff: 0000000000000002\nCapPrm: 0000000000000000\nCapBnd: 0000000000000022\n"
    monkeypatch.setattr(current, "bounded_read", lambda path: raw)
    assert current.capabilities() == (2, 0, 34)


def test_actual_user_owned_directory_is_not_privileged_custody(tmp_path):
    fd = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        with pytest.raises(current.SandboxCurrentError):
            current.root_directory(fd)
    finally:
        os.close(fd)


def test_revocation_during_authenticated_OS_read_is_checked_again_before_native_effect(setup):
    s = setup
    with first.caller(s) as (original, scope):
        h, _ = create(s, original, scope)
        deadline.install(h)
        h.invoke("create")
        history = h.authority.journal.bundle()
        fixture = s["current_fixture"]
        fixture["read_hook"] = lambda: fixture.update(caps=0)
        with pytest.raises(RuntimeHandlerError):
            h.invoke("start")
        assert h.authority.journal.bundle() == history
        fixture.update(read_hook=lambda: None, caps=current.OWNED_CAPS)
        assert h.invoke("kill")["native_invoked"]
        assert "start" not in first.calls(s["root"])


@pytest.mark.parametrize("field", ["installation", "original-reader", "controller-handle"])
def test_bound_reader_and_original_kernel_handle_cannot_be_dropped_or_swapped(setup, field):
    s = setup
    with first.caller(s) as (original, scope):
        h, _ = create(s, original, scope)
        history = h.authority.journal.bundle()
        if field == "installation":
            h.authority.sandbox_installation_reader = None
        elif field == "original-reader":
            h.authority.sandbox_native_reader.original_reader = lambda *_: s["state"][0]
        else:
            s["native_current"].controller = type(s["native_current"].controller)(
                s["installation"].controller
            )
        with pytest.raises(RuntimeHandlerError):
            h.invoke("kill")
        assert h.authority.journal.bundle() == history
        assert first.calls(s["root"]) == []


@pytest.fixture
def installation():
    controller = ShimIdentity(
        10,
        1,
        20,
        "11111111-1111-4111-8111-111111111111",
        0,
        0,
        "a" * 64,
        "/controller.service",
        ((1, 2), (3, 4), (5, 6)),
    )
    manager = replace(controller, pid=1, parent_pid=0, cgroup="/", start_ticks=30)
    pin = current.DirectoryPin(1, 2, 0, 0o40700)
    return current.SandboxNativeInstallation(
        controller,
        current.PrivateManagerPolicy(manager, "a" * 64, "/approved/libsystemd.so", "b" * 64),
        "c" * 64,
        "d" * 64,
        "e" * 64,
        "f" * 64,
        "/approved/runc",
        "0" * 64,
        "/approved/state",
        pin,
        "/approved/bundle",
        pin,
    )


def test_closed_credential_free_policy_roundtrip_is_not_a_grant(installation):
    value = installation.record()
    assert current.SandboxNativeInstallation.from_record(value) == installation
    assert set(value) == {"profile", *current.SandboxNativeInstallation.__dataclass_fields__}
    assert not any(n in canonical(value).decode() for n in ("token", "secret", "password"))
    with pytest.raises(current.SandboxCurrentError):
        current.InstalledSandboxCurrent(installation, object())


@pytest.mark.parametrize(
    "field",
    [
        "profile",
        "extra",
        "manager-extra",
        "manager-uid",
        "controller-uid",
        "controller-namespace",
        "root-extra",
        "spec",
        "binary",
    ],
)
def test_closed_installation_descriptor_rejects_unknown_or_rebased_identity(installation, field):
    raw = installation.record()
    if field == "profile":
        raw["profile"] += "-unknown"
    elif field == "extra":
        raw["permission_current"] = True
    elif field == "manager-extra":
        raw["manager"]["current"] = True
    elif field == "manager-uid":
        raw["manager"]["original"]["uid"] = 1000
    elif field == "controller-uid":
        raw["controller"]["uid"] = 1000
    elif field == "controller-namespace":
        raw["controller"]["namespaces"] = [[1, 2], [3, 4], [5, 7]]
    elif field == "root-extra":
        raw["root_pin"]["approved"] = True
    elif field == "spec":
        raw["spec_sha256"] = "bad"
    else:
        raw["binary"] = "/approved/../runc"
    with pytest.raises(current.SandboxCurrentError):
        current.SandboxNativeInstallation.from_record(raw)


def test_fork_owner_rejected_before_touching_any_inherited_lock():
    # TEST malformed object only; no fabricated kernel/root production policy.
    reader = object.__new__(current.InstalledSandboxCurrent)
    reader.owner_pid = os.getpid() + 1
    for invoke in (
        lambda: reader(None, "create"),
        lambda: reader.os_reader(None),
        lambda: reader.bind(None, None, None),
        reader.close,
    ):
        with pytest.raises(current.SandboxCurrentError):
            invoke()


def test_private_OS_connection_is_only_after_held_original_caller_authentication(setup):
    s = setup
    with first.caller(s) as (original, scope):
        scope.close()
        with pytest.raises(ProvisionError):
            create(s, original, scope)
        assert not s["current_fixture"]["instances"]
        first.unclaimed(s)


def test_different_native_installation_directory_is_rejected_before_claim(setup):
    s = setup
    with first.caller(s) as (original, scope):
        with pytest.raises(ProvisionError):
            first.create(
                s,
                original,
                scope,
                runtime_root=str(s["bundle"]),
                root_pin=s["kwargs"]["bundle_pin"],
            )
        first.unclaimed(s)


def test_closed_installer_controller_mount_namespace_is_independent_of_PID1(installation):
    original = installation.record()
    original["controller"]["namespaces"][0] = [1, 99]
    restored = current.SandboxNativeInstallation.from_record(original)
    assert restored.controller.namespaces[0] != restored.manager.original.namespaces[0]
    assert restored.record() == original  # Same signed descriptor, no new authority field.


def test_actual_thread_mount_view_change_denies_new_launch_without_re_adoption(setup, monkeypatch):
    s = setup
    with first.caller(s) as (original, scope):
        h, _ = create(s, original, scope)
        try:
            deadline.install(h)
            monkeypatch.setattr(current, "thread_namespaces", lambda: ((1, 99), (3, 4), (5, 6)))
            with pytest.raises(RuntimeHandlerError):
                h.invoke("create")
            assert not first.calls(s["root"])
        finally:
            h.authority.close()


def worker_view(s, original):
    """TEST Root projection; actual local caller handles remain unchanged."""
    s["native_current"].close()
    controller = replace(
        s["installation"].controller, namespaces=((1, 99), *original.namespaces[1:])
    )
    manager = replace(
        s["installation"].manager.original, namespaces=((1, 2), *original.namespaces[1:])
    )
    s["installation"] = replace(
        s["installation"],
        controller=controller,
        manager=replace(s["installation"].manager, original=manager),
    )
    s["current_fixture"].update(controller=controller, manager=manager)
    s["approved_worker"] = original
    s["native_current"] = current.InstalledSandboxCurrent(
        s["installation"], s["original"], original_shim=original
    )
    s["kwargs"]["current_reader"] = s["native_current"]
    s["current_fixture"]["view"] = original.namespaces


def test_preapproved_different_worker_view_first_signed_reopen_and_controller_owned(setup):
    s = setup
    with first.caller(s) as (original, scope):
        worker_view(s, original)
        h, receipt = create(s, original, scope)
        deadline.install(h)
        assert h.invoke("create")["native_invoked"]
        assert h.invoke("start")["native_invoked"]
        body, _, _, _ = bootstrap.load(s["directory"], receipt)
        assert body["sandbox_native_installation"]["worker_sha256"] == original.sha256
        assert bootstrap.shim_identity(body) == original
        history = h.authority.journal.bundle()
        h.authority.close()
    # Exited original shim/source is not a new Owned admission requirement.
    s["original"].lost = True
    s["process_fixture"]["live"] = False
    s["current_fixture"]["view"] = s["installation"].controller.namespaces
    with restored(s, receipt) as r:
        assert r.authority.journal.bundle() == history
        assert not r.invoke("create")["native_invoked"]
        assert r.invoke("kill")["native_invoked"]
    assert [v for v in first.calls(s["root"]) if v != "state"] == ["create", "start", "kill"]


@pytest.mark.parametrize("bad", ["pid", "start", "mount", "boot", "pid-ns", "user-ns"])
def test_preapproved_worker_cannot_be_rebased_from_first_authenticated_request(setup, bad):
    s = setup
    with first.caller(s) as (original, scope):
        worker_view(s, original)
        reader = s["native_current"]
        values = {
            "pid": {"pid": original.pid + 1},
            "start": {"start_ticks": original.start_ticks + 1},
            "mount": {"namespaces": ((1, 100), *original.namespaces[1:])},
            "boot": {"boot_id": "99999999-9999-4999-8999-999999999999"},
            "pid-ns": {"namespaces": (original.namespaces[0], (1, 101), original.namespaces[2])},
            "user-ns": {"namespaces": (*original.namespaces[:2], (1, 102))},
        }
        with pytest.raises(current.SandboxCurrentError):
            reader.original_view(replace(original, **values[bad]))
        assert not s["current_fixture"]["instances"]
        first.unclaimed(s)


@pytest.mark.parametrize("bad", ["omitted", "changed"])
def test_signed_worker_view_restore_cannot_omit_or_substitute_installer_input(setup, bad):
    s = setup
    with first.caller(s) as (original, scope):
        worker_view(s, original)
        h, receipt = create(s, original, scope)
        h.authority.close()
        path = h.authority.journal.directory / "boundary.sqlite3"
        history = path.read_bytes()
        s["approved_worker"] = (
            None if bad == "omitted" else replace(original, start_ticks=original.start_ticks + 1)
        )
        before = len(s["current_fixture"]["instances"])
        s["current_fixture"]["view"] = s["installation"].controller.namespaces
        with pytest.raises(bootstrap.RuntimeBootstrapError):
            restored(s, receipt)
        assert len(s["current_fixture"]["instances"]) == before
        assert path.read_bytes() == history


def test_switch_between_two_approved_views_during_OS_io_still_rejects(setup):
    s = setup
    with first.caller(s) as (original, scope):
        worker_view(s, original)
        h, _ = create(s, original, scope)
        try:
            deadline.install(h)
            h.authority.native_deadline_gate = h.installer.launch_gate()
            s["current_fixture"]["read_hook"] = lambda: s["current_fixture"].update(
                view=s["installation"].controller.namespaces
            )
            with pytest.raises(current.SandboxCurrentError):
                s["native_current"](s["target"], "create")
            assert not first.calls(s["root"])
        finally:
            h.authority.close()


@pytest.mark.parametrize("bad", ["pid", "start"])
def test_first_authentication_cannot_replace_preapproved_worker_before_OS_connect(setup, bad):
    s = setup
    with first.caller(s) as (original, scope):
        worker_view(s, original)
        s["native_current"].close()
        substitute = replace(
            original,
            **{
                ("pid" if bad == "pid" else "start_ticks"): getattr(
                    original, "pid" if bad == "pid" else "start_ticks"
                )
                + 1
            },
        )
        s["native_current"] = current.InstalledSandboxCurrent(
            s["installation"], s["original"], original_shim=substitute
        )
        s["kwargs"]["current_reader"] = s["native_current"]
        with pytest.raises(ProvisionError):
            create(s, original, scope)
        assert not s["current_fixture"]["instances"]
        first.unclaimed(s)
