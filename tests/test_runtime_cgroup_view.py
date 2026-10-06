"""Real FD custody, explicit TEST kernel/Root/manager/namespace operations only.

No actual setns, elevated rights, PID1 or native/OS/allocation authority grants.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from gpu_platform_agent import runtime_cgroup_view as module


@pytest.fixture
def setup(monkeypatch, tmp_path):
    # Actual disposable regular FDs only; namespace/Root/type rights are TEST doubles.
    # Monkeypatching getuid does NOT grant permission to open the actual host PID1.
    for name in ("original", "target"):
        (tmp_path / name).touch()
    state = {"view": (4, 101), "target": (4, 102), "calls": [], "fds": {}, "manager": True}
    policy = module.OriginalCgroupViewPolicy(
        "11111111-1111-4111-8111-111111111111", "a" * 64, state["target"]
    )
    original_open = module.OriginalCgroupView._open

    def opened(self, path):
        fd = original_open(
            self, str(tmp_path / ("original" if "thread-self" in path else "target"))
        )
        state["fds"][fd] = state["view"] if "thread-self" in path else state["target"]
        return fd

    def namespace(fd):
        os.fstat(fd)  # Real descriptor must still be held.
        return state["fds"][fd]

    def enter(fd, kind):
        assert kind == module.CLONE_NEWCGROUP and not os.get_inheritable(fd)
        state["calls"].append(namespace(fd))
        state["view"] = namespace(fd)

    def manager(_policy):
        module.check(state["manager"])

    monkeypatch.setattr(module.OriginalCgroupView, "_open", opened)
    monkeypatch.setattr(module, "_namespace", namespace)
    monkeypatch.setattr(module, "_view", lambda: state["view"])
    monkeypatch.setattr(module, "_other_views", lambda: ((4, 1),) * 4)
    monkeypatch.setattr(module, "_manager", manager)
    monkeypatch.setattr(module, "_admin", lambda: state["calls"].append("admin"))
    monkeypatch.setattr(module.os, "setns", enter)
    for name in ("getuid", "geteuid", "getgid", "getegid"):
        monkeypatch.setattr(module.os, name, lambda: 0)
    return state, policy


def closed(fds):
    for fd in fds:
        with pytest.raises(OSError):
            os.fstat(fd)


def test_original_two_held_FDs_enter_current_and_restore_no_authority(setup):
    state, policy = setup
    with module.OriginalCgroupView(policy) as view:
        view.current()
        assert state["view"] == policy.namespace
        fds = tuple(view.held)
        assert len(fds) == 2 and not hasattr(view, "native_permissions")
    assert state["calls"] == ["admin", policy.namespace, (4, 101)]
    assert state["view"] == (4, 101) and view.closed
    closed(fds)


def test_already_same_view_does_not_require_admin_or_setns(setup):
    state, policy = setup
    state["view"] = policy.namespace
    with module.OriginalCgroupView(policy) as view:
        view.current()
    assert state["calls"] == []


@pytest.mark.parametrize("cause", ["callback", "manager", "other-view", "cgroup-view"])
def test_failure_restores_original_thread_and_closes_handles(setup, monkeypatch, cause):
    state, policy = setup
    with pytest.raises((module.CgroupViewError, RuntimeError)):
        with module.OriginalCgroupView(policy) as view:
            fds = tuple(view.held)
            if cause == "callback":
                raise RuntimeError("TEST caller failed")
            if cause == "manager":
                state["manager"] = False
            if cause == "other-view":
                monkeypatch.setattr(module, "_other_views", lambda: ((4, 9),) * 4)
            if cause == "cgroup-view":
                state["view"] = (4, 999)
    assert state["view"] == (4, 101)
    closed(fds)


@pytest.mark.parametrize("cause", ["unprivileged", "manager", "namespace", "admin", "setns"])
def test_preentry_failure_never_adopts_or_leaks_new_FDs(setup, monkeypatch, cause):
    state, policy = setup
    if cause == "unprivileged":
        monkeypatch.setattr(module.os, "geteuid", lambda: 1000)
    elif cause == "manager":
        state["manager"] = False
    elif cause == "namespace":
        policy = replace(policy, namespace=(4, 777))
    elif cause == "admin":
        monkeypatch.setattr(module, "_admin", lambda: module.check(False))
    else:
        monkeypatch.setattr(module.os, "setns", lambda *_: module.check(False))
    with pytest.raises(module.CgroupViewError):
        with module.OriginalCgroupView(policy):
            pytest.fail("not permitted")
    assert state["view"] == (4, 101)
    closed(tuple(state["fds"]))


@pytest.mark.parametrize("operation", ["enter", "current", "exit"])
def test_foreign_thread_cannot_use_or_close_original_handles(setup, operation):
    state, policy = setup
    with module.OriginalCgroupView(policy) as view:
        funcs = {
            "enter": view.__enter__,
            "current": view.current,
            "exit": lambda: view.__exit__(None, None, None),
        }
        with ThreadPoolExecutor(max_workers=1) as pool:
            with pytest.raises(module.CgroupViewError):
                pool.submit(funcs[operation]).result()
        view.current()
        assert len(view.held) == 2
    assert state["view"] == (4, 101)


def test_reentry_and_closed_scope_rejected_without_namespace_calls(setup):
    state, policy = setup
    view = module.OriginalCgroupView(policy)
    with view:
        with pytest.raises(module.CgroupViewError):
            view.__enter__()
        view.current()
    calls = list(state["calls"])
    for action in [view.__enter__, view.current, lambda: view.__exit__(None, None, None)]:
        with pytest.raises(module.CgroupViewError):
            action()
    assert state["calls"] == calls


def test_fork_owner_rejected_before_any_handle_or_namespace_access(setup, monkeypatch):
    state, policy = setup
    view = module.OriginalCgroupView(policy)
    monkeypatch.setattr(module.os, "getpid", lambda: view.pid + 1)
    with pytest.raises(module.CgroupViewError):
        view.__enter__()
    assert state["fds"] == {} and state["calls"] == []


@pytest.mark.parametrize(
    "namespace", [[4, 100], (True, 100), (4, False), (4, 0), (-1, 10), (4,), "4:100"]
)
def test_policy_namespace_closed_shape_and_integer_types(namespace):
    with pytest.raises(module.CgroupViewError):
        module.OriginalCgroupViewPolicy("11111111-1111-4111-8111-111111111111", "a" * 64, namespace)


def test_policy_cannot_change_during_context(setup):
    state, policy = setup
    with pytest.raises(module.CgroupViewError):
        with module.OriginalCgroupView(policy) as view:
            # Same trusted process deliberately mutates identity: reject, don't adopt.
            view.policy = replace(policy, manager_sha256="b" * 64)
    assert view.closed and not view.held
    assert state["view"] == (4, 101)


def test_lost_target_still_restores_held_original_view(setup):
    state, policy = setup
    with pytest.raises(module.CgroupViewError):
        with module.OriginalCgroupView(policy) as view:
            os.close(view.target)
    assert state["view"] == (4, 101) and view.closed


def test_replaced_field_FD_is_not_closed_or_used_for_restore(setup, tmp_path):
    state, policy = setup
    with (tmp_path / "foreign").open("wb") as foreign:
        with pytest.raises(module.CgroupViewError):
            with module.OriginalCgroupView(policy) as view:
                view.target = foreign.fileno()
        os.fstat(foreign.fileno())
    assert state["view"] == (4, 101) and view.closed


@pytest.mark.parametrize("field", ["boot_id", "manager_sha256"])
def test_bad_independent_identity_is_typed_redacted(field):
    values = {
        "boot_id": "11111111-1111-4111-8111-111111111111",
        "manager_sha256": "a" * 64,
        "namespace": (4, 100),
    }
    values[field] = "TEST-secret-must-not-appear"
    with pytest.raises(module.CgroupViewError) as caught:
        module.OriginalCgroupViewPolicy(**values)
    assert str(caught.value) == "RuntimeOriginalCgroupViewRejected"


def test_wrong_context_type_never_opens_or_joins():
    with pytest.raises(module.CgroupViewError):
        module.OriginalCgroupView(object())


@pytest.mark.parametrize("error", [KeyboardInterrupt, SystemExit])
@pytest.mark.parametrize("phase", ["enter", "current"])
def test_process_control_exception_restores_owned_thread_and_FDs(setup, monkeypatch, error, phase):
    state, policy = setup
    original_setns = module.os.setns
    view = module.OriginalCgroupView(policy)

    def interrupted_setns(fd, kind):
        original_setns(fd, kind)
        if state["view"] == policy.namespace:
            raise error()

    def interrupted_manager(_policy):
        raise error()

    if phase == "enter":
        monkeypatch.setattr(module.os, "setns", interrupted_setns)
    with pytest.raises(module.CgroupViewError):
        with view:
            monkeypatch.setattr(module, "_manager", interrupted_manager)
    assert state["view"] == (4, 101) and view.closed
    closed(tuple(state["fds"]))
