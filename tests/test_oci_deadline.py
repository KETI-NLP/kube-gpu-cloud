"""OCI binding and process-pin failure/race tests, not actual allocation/fence."""

import errno
import hashlib
import json
import os
from dataclasses import replace

import pytest
import test_scoped_runc as native_fixture
import test_scoped_runtime_guard as guard_fixture
from gpu_platform_agent import oci_deadline as o
from gpu_platform_agent.scoped_runc import ScopedRunc
from gpu_platform_agent.systemd_deadline import DeadlinePlan

target = guard_fixture.target
elf = native_fixture.elf
native_setup = native_fixture.setup


@pytest.fixture
def scope(target):
    plan = DeadlinePlan(target, "a" * 64, diagnostic=True)
    parent = "/user.slice/" + plan.service
    initial = o.OCIDeadline(plan, parent)
    raw = json.dumps({"linux": {"cgroupsPath": initial.group}}).encode()
    bound = replace(plan, target=replace(target, spec_sha256=hashlib.sha256(raw).hexdigest()))
    assert bound.service == plan.service and bound.sha256 != plan.sha256
    return o.OCIDeadline(bound, parent), raw


def test_resource_name_no_OCI_hash_fixed_point_and_full_plan_still_bound(scope):
    value, raw = scope
    result = value.spec(raw)
    assert result["cgroup_binding_matches"]
    assert not any(v for k, v in result.items() if k.endswith(("verified", "authorized")))
    assert replace(value.plan, anchor_sha256="b" * 64).service == value.plan.service
    assert replace(value.plan, anchor_sha256="b" * 64).sha256 != value.plan.sha256


@pytest.mark.parametrize(
    "group", [None, "", "relative", "/", "/../escape", "/outside/payload", "s:c:n"]
)
def test_wrong_OCI_path_rejected_even_if_new_bytes_hash_is_known(scope, group):
    value, _ = scope
    raw = json.dumps({"linux": {"cgroupsPath": group}}).encode()
    value = replace(
        value,
        plan=replace(
            value.plan,
            target=replace(value.plan.target, spec_sha256=hashlib.sha256(raw).hexdigest()),
        ),
    )
    with pytest.raises(o.OCIError):
        value.spec(raw)


@pytest.mark.parametrize(
    "raw",
    [
        b"[]",
        b"{}",
        b'{"linux":{},"linux":{}}',
        b'{"v":NaN}',
        b"x",
        pytest.param(b"x" * 1048577, id="oversized"),
    ],
)
def test_invalid_or_duplicate_OCI_spec_rejected(scope, raw):
    value, _ = scope
    value = replace(
        value,
        plan=replace(
            value.plan,
            target=replace(value.plan.target, spec_sha256=hashlib.sha256(raw).hexdigest()),
        ),
    )
    with pytest.raises(o.OCIError, match="^OCIDeadlineRejected$"):
        value.spec(raw)


@pytest.fixture
def files(scope):
    scope, _ = scope
    parent, leaf = "/sys/fs/cgroup" + scope.parent_group, "/sys/fs/cgroup" + scope.group
    values = {
        leaf + "/cgroup.type": b"domain\n",
        leaf + "/cgroup.procs": b"123\n124\n123\n",
        parent + "/cgroup.type": b"domain threaded\n",
        parent + "/cgroup.procs": b"99\n123\n124\n",
        "/proc/99/cgroup": ("0::" + scope.parent_group + "\n").encode(),
        "/proc/123/cgroup": ("0::" + scope.group + "\n").encode(),
        "/proc/124/cgroup": ("0::" + scope.group + "\n").encode(),
    }
    return scope, values, parent, leaf


def test_domain_members_deduplicate_kernel_migration_list(files):
    scope, values, _, _ = files
    assert o.members(scope, read=values.__getitem__) == [123, 124]


def test_threaded_uses_domain_root_not_unreadable_leaf_procs(files):
    scope, values, _, leaf = files
    values[leaf + "/cgroup.type"] = b"threaded\n"

    def read(path):
        if path == leaf + "/cgroup.procs":
            raise OSError(errno.EOPNOTSUPP, "not readable")
        return values[path]

    assert o.members(scope, read=read) == [123, 124]


@pytest.mark.parametrize("kind", [b"domain invalid\n", b"unknown\n", b"domain", b""])
def test_invalid_topology_never_empty_release(files, kind):
    scope, values, _, leaf = files
    values[leaf + "/cgroup.type"] = kind
    with pytest.raises(o.OCIError):
        o.members(scope, read=values.__getitem__)


@pytest.mark.parametrize(
    "raw", [b"0\n", b"-1\n", b"1", b"01\n", b"2147483648\n", b"token\n", b"1\n" * 1025]
)
def test_PID_enumeration_is_bounded_strict(raw):
    with pytest.raises(o.OCIError):
        o.pids(raw)


def test_missing_or_inaccessible_kernel_data_not_absence(files):
    scope, values, _, leaf = files
    del values[leaf + "/cgroup.procs"]
    with pytest.raises(o.OCIError):
        o.members(scope, read=values.__getitem__)


def test_leaf_change_during_readback_rejected(files):
    scope, values, _, leaf = files

    def read(path):
        result = values[path]
        if path == leaf + "/cgroup.procs":
            values[leaf + "/cgroup.type"] = b"threaded\n"
        return result

    with pytest.raises(o.OCIError):
        o.members(scope, read=read)


def stat(pid=123, ticks=987):
    return (
        str(pid).encode() + b" (comm with ) inside) R " + b"0 " * 18 + str(ticks).encode() + b"\n"
    )


def test_original_PID1_tick_zero_is_exact_not_an_unknown_sentinel():
    assert o.start_ticks(stat(pid=1, ticks=0), 1) == 0


@pytest.mark.parametrize("pid", [2, 123])
def test_non_PID1_tick_zero_remains_rejected(pid):
    with pytest.raises(o.OCIError):
        o.start_ticks(stat(pid=pid, ticks=0), pid)


@pytest.fixture
def pin(scope):
    scope, _ = scope
    rd, wr = os.pipe()
    values = {"/proc/123/stat": stat(), "/proc/123/cgroup": ("0::" + scope.group + "\n").encode()}
    options = {
        "read": values.__getitem__,
        "boot": lambda: scope.plan.target.boot_id,
        "open_pid": lambda p: os.dup(rd),
        "executable": lambda: "a" * 64,
    }
    try:
        yield scope, values, options, wr
    finally:
        os.close(rd)
        os.close(wr)


def test_pinned_live_process_metadata_never_release_authority(pin):
    scope, _, options, _ = pin
    with o.ProcessPin(scope, 123, "a" * 64, **options) as process:
        result = process.inspect()
        assert result["start_ticks"] == 987 and result["process_identity_matches"]
        assert not any(v for k, v in result.items() if k.endswith(("verified", "authorized")))
    with pytest.raises(o.OCIError):
        process.inspect()


@pytest.mark.parametrize("change", ["boot", "ticks", "cgroup", "exe", "exited", "missing"])
def test_PID_reuse_boot_exec_move_exit_read_failure_rejected(pin, change):
    scope, values, options, wr = pin
    with o.ProcessPin(scope, 123, "a" * 64, **options) as process:
        if change == "boot":
            process.boot = lambda: "00000000-0000-0000-0000-000000000000"
        elif change == "ticks":
            values["/proc/123/stat"] = stat(ticks=988)
        elif change == "cgroup":
            values["/proc/123/cgroup"] = b"0::/outside\n"
        elif change == "exe":
            process.executable = lambda: "b" * 64
        elif change == "exited":
            os.write(wr, b"exited")
        else:
            del values["/proc/123/stat"]
        with pytest.raises(o.OCIError):
            process.inspect()


def test_starttime_changed_during_exe_read_rejected(pin):
    scope, values, options, _ = pin
    with o.ProcessPin(scope, 123, "a" * 64, **options) as process:

        def changed():
            values["/proc/123/stat"] = stat(ticks=988)
            return "a" * 64

        process.executable = changed
        with pytest.raises(o.OCIError):
            process.inspect()


@pytest.mark.parametrize("fd", [-1, True, None])
def test_invalid_PID_handle_no_numeric_fallback(pin, fd):
    scope, _, options, _ = pin
    options["open_pid"] = lambda p: fd
    with pytest.raises(o.OCIError):
        o.ProcessPin(scope, 123, "a" * 64, **options)


def test_failed_pin_constructor_closes_acquired_FD(pin):
    scope, _, options, _ = pin
    count = len(os.listdir("/proc/self/fd"))
    options["executable"] = lambda: "b" * 64
    with pytest.raises(o.OCIError):
        o.ProcessPin(scope, 123, "a" * 64, **options)
    assert len(os.listdir("/proc/self/fd")) == count


@pytest.mark.parametrize("valid", [True, False])
def test_native_launch_applies_optional_OCI_gate_before_ELF_effect(native_setup, valid):
    target, _, _, options, root, bundle, _ = native_setup
    plan = DeadlinePlan(target, "a" * 64, diagnostic=True)
    scope = o.OCIDeadline(plan, "/user.slice/" + plan.service)
    raw = json.dumps({"linux": {"cgroupsPath": scope.group if valid else "/escape"}}).encode()
    spec = bundle / "config.json"
    spec.write_bytes(raw)
    target = replace(target, spec_sha256=hashlib.sha256(raw).hexdigest())
    scope = replace(scope, plan=replace(plan, target=target))
    authority = guard_fixture.Authority(target, root / "gate-fixture.sqlite")
    options.update(authority=authority, oci_deadline=scope)
    adapter = ScopedRunc(target, **options)
    if valid:
        assert (
            adapter.invoke("create", clock=lambda: target.binding.issued_at)["native_exit_code"]
            == 0
        )
        assert native_fixture.calls(root) == ["create"]
    else:
        with pytest.raises(ValueError):
            adapter.invoke("create", clock=lambda: target.binding.issued_at)
        assert not native_fixture.calls(root)
