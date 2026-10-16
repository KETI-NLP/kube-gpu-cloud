"""Real private inode/FD custody; BPF/bpffs/driver objects explicitly TEST.

No actual kernel pin, owner-loss continuity, original signed S1 binding or GPU
return is claimed. Official startup must not enable this low-level port yet.
"""

import ctypes as c
import os
import struct
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_target_trace_pins as m
from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_agent.cgroup_device_link_pin import OriginalLinkPinPort
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel
from gpu_platform_agent.scoped_runc import DirectoryPin


@pytest.fixture(params=[False, True])
def fixture(request, tmp_path, monkeypatch):
    release = request.param
    directory = tmp_path / "TEST-bpffs"
    directory.mkdir(mode=0o700)
    state = dict(byfd={}, pinned={}, originals=[], opened=[], effects=[], reads=[], fault=None)
    kernel = BpfCgroupDeviceLink(BpfDeviceKernel())
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()

    def owner():
        return m.OriginalTargetTracePins(
            kernel, str(directory), DirectoryPin.capture(str(directory)), "a" * 64, boot
        )

    def fd(info):
        value = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
        state["byfd"][value] = deepcopy(info)
        return value

    traces = []
    identity = 100
    for scope in ("RM", "UVM"):
        extended = scope == "UVM" and release
        trace = object.__new__(m.TargetUVMReleaseTrace if extended else m.TargetTrace)
        trace.group_id, trace.level, trace.rm = 77, 4, scope == "RM"
        trace.closed, trace.fds, trace.links = False, [], []
        maps = []
        for name, shape in [
            ("map_fd", (2, 4, 88 if extended else 64, 1)),
            ("threads_fd", (1, 16 if extended else 8, 16, 64)),
            ("objects_fd", (1, 8, 40 if extended else 8, 1024)),
        ]:
            identity += 1
            value = fd(
                dict(
                    kind="map",
                    id=identity,
                    type=shape[0],
                    key_size=shape[1],
                    value_size=shape[2],
                    max_entries=shape[3],
                    flags=0,
                )
            )
            maps.append(identity)
            trace.fds.append(value)
            setattr(trace, name, value)
        kinds = (
            ["destroy-return", "destroy-entry"]
            + (["deferred-return", "deferred-entry"] if extended else [])
            + ["create-return", "create-entry"]
        )
        for index, kind in enumerate(kinds):
            identity += 1
            program_id = identity
            program = fd(
                dict(
                    kind="program",
                    id=program_id,
                    type=2,
                    tag="b" * 16,
                    uid=os.getuid(),
                    map_ids=maps[:],
                    recursion_missed=0,
                )
            )
            operation, phase = kind.split("-")
            name = (
                {"create": "os_alloc_mem", "destroy": "os_free_mem"}
                if scope == "RM"
                else {
                    "create": "uvm_va_space_create",
                    "destroy": "uvm_va_space_destroy",
                    "deferred": "uvm_release_deferred",
                }
            )[operation]
            identity += 1
            link = fd(
                dict(
                    kind="link",
                    id=identity,
                    type=7,
                    program_id=program_id,
                    probe_type=4 if phase == "return" else 3,
                    name=name,
                    cookie=index + 1,
                    probe_missed=0,
                )
            )
            trace.fds.extend([program, link])
            trace.links.append((program, link, kind, index + 1))
        trace.baseline_coverage = [{"TEST_emulated_driver": True}]
        monkeypatch.setattr(trace, "_fresh", lambda tr=trace: m.check(not tr.closed))
        monkeypatch.setattr(trace, "coverage", lambda tr=trace: deepcopy(tr.baseline_coverage))
        traces.append(trace)
        state["originals"].extend(trace.fds)
    traces = tuple(traces)

    def info(self, value, kind):
        result = deepcopy(state["byfd"][value])
        assert result["kind"] == kind
        return result

    def object_call(self, command, path, *, fd=0, read_only=False):
        if command == 6:
            assert not read_only and fd in state["originals"]
            out = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            os.close(out)
            inode = os.stat(path)
            state["pinned"][(inode.st_dev, inode.st_ino)] = deepcopy(state["byfd"][fd])
            state["effects"].append(self.leaf)
            if state["fault"] == len(state["effects"]):
                raise OSError("TEST pin result lost AFTER effect")
            return 0
        assert command == 7 and fd == 0
        inode = os.stat(path)
        original = state["pinned"][(inode.st_dev, inode.st_ino)]
        assert read_only == (original["kind"] == "map")
        value = fd_open = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
        state["byfd"][value] = deepcopy(original)
        state["opened"].append(fd_open)
        state["reads"].append(read_only)
        return value

    monkeypatch.setattr(OriginalLinkPinPort, "_filesystem", lambda self, fd: None)
    monkeypatch.setattr(OriginalLinkPinPort, "_object", object_call)
    monkeypatch.setattr(m.OriginalTargetTracePins, "_info", info)

    def read_state(self, value, size):
        assert state["byfd"][value]["kind"] == "map"
        assert state["byfd"][value]["value_size"] == size
        result = dict(
            created_entries=2, created_returns=2, destroy_entries=1, destroy_returns=1, errors=0
        )
        if size == 88:
            result.update(deferred_entries=1, deferred_returns=0, retired_objects=0)
        return result

    monkeypatch.setattr(m.OriginalTargetTracePins, "_read_state", read_state)
    try:
        yield SimpleNamespace(
            owner=owner(),
            fresh=owner,
            traces=traces,
            state=state,
            directory=directory,
            release=release,
        )
    finally:
        for value in state["originals"]:
            try:
                os.close(value)
            except OSError:
                pass


def retained(f):
    declaration = f.owner.describe(f.traces)
    return f.owner.pin_objects(f.traces, declaration, before_effect=lambda: None)


def assert_closed(values):
    for value in values:
        with pytest.raises(OSError):
            os.fstat(value)


def test_original_objects_retained_readonly_reopen_after_original_FD_close(fixture):
    f = fixture
    receipt = retained(f)
    expected = 26 if f.release else 22
    assert len(receipt["pins"]) == len(f.state["effects"]) == expected
    assert all(receipt[k] is False for k in m.FALSE)
    assert_closed(f.state["opened"])
    for trace in f.traces:
        trace.closed = True
        for value in trace.fds:
            os.close(value)
    f.state["originals"].clear()
    recovered = f.fresh().restore(receipt, before_read=lambda: None)
    with recovered:
        recovered.current()
        sample = recovered.sample()
        assert sample["counts"]["RM"]["created_returns"] == 2
        assert all(sample[k] is False for k in m.FALSE)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: recovered.current(), range(16)))
    assert recovered.closed and not recovered.cleanup_failed
    assert len(f.state["effects"]) == expected and f.state["reads"].count(True) == 12
    assert_closed(f.state["opened"][-expected:])
    assert len(list(f.directory.iterdir())) == expected  # Never unpin original evidence.


@pytest.mark.parametrize("lost", [1, 5, 22])
def test_partial_or_lost_pin_result_never_retried_or_adopted(fixture, lost):
    f = fixture
    f.state["fault"] = lost
    declaration = f.owner.describe(f.traces)
    with pytest.raises(OSError):
        f.owner.pin_objects(f.traces, declaration, before_effect=lambda: None)
    effects = list(f.state["effects"])
    for owner in (f.owner, f.fresh()):
        with pytest.raises(ValueError):
            owner.pin_objects(f.traces, declaration, before_effect=lambda: None)
    assert f.state["effects"] == effects and len(effects) == lost
    assert not f.state["opened"]


def test_permission_revoked_before_pin_no_effect_and_no_retry(fixture):
    f = fixture
    declaration = f.owner.describe(f.traces)

    def denied():
        raise PermissionError("TEST revoked")

    with pytest.raises(PermissionError):
        f.owner.pin_objects(f.traces, declaration, before_effect=denied)
    assert not f.state["effects"] and f.owner.attempted
    with pytest.raises(ValueError):
        f.owner.pin_objects(f.traces, declaration, before_effect=lambda: None)


def test_32_competitors_only_one_pin_set(fixture):
    # Original trace methods are TEST and no root context is adopted by worker threads.
    f = fixture
    declaration = f.owner.describe(f.traces)

    def run(_):
        try:
            return f.owner.pin_objects(f.traces, declaration, before_effect=lambda: None)
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, range(32)))
    assert sum(x is not None for x in results) == 1
    assert len(f.state["effects"]) == (26 if f.release else 22)


@pytest.mark.parametrize(
    "fault",
    [
        "profile",
        "token",
        "digest",
        "missing",
        "order",
        "authority",
        "map-id",
        "map-size",
        "program-map",
        "link-program",
        "missed",
        "name",
        "file-mode",
    ],
)
def test_closed_receipt_or_foreign_object_rejected_without_pin_effect(fixture, fault):
    f = fixture
    receipt = retained(f)
    saved = len(f.state["effects"])
    if fault == "profile":
        receipt["profile"] = "other"
    elif fault == "token":
        receipt["token"] = "b" * 64
    elif fault == "digest":
        receipt["declaration_sha256"] = "f" * 64
    elif fault == "missing":
        receipt["pins"].pop()
    elif fault == "order":
        receipt["pins"].reverse()
    elif fault == "authority":
        receipt["physical_release_verified"] = True
    elif fault == "file-mode":
        receipt["pins"][0]["file"]["mode"] = 0o100644
    else:
        objects = receipt["declaration"]["objects"]
        row = next(
            r["object"]
            for r in objects
            if r["object"]["kind"]
            == (
                "map"
                if fault.startswith("map-")
                else "program"
                if fault == "program-map"
                else "link"
            )
        )
        if fault == "map-id":
            row["id"] += 999
        elif fault == "map-size":
            row["value_size"] += 1
        elif fault == "program-map":
            row["map_ids"] = [99999]
        elif fault == "link-program":
            row["program_id"] += 999
        elif fault == "missed":
            row["probe_missed"] = 1
        else:
            row["name"] = "os_alloc_mem" if row["name"] != "os_alloc_mem" else "os_free_mem"
        receipt["declaration_sha256"] = m.digest(receipt["declaration"])
    with pytest.raises((ValueError, KeyError, TypeError)):
        with f.fresh().restore(receipt, before_read=lambda: None):
            pass
    assert len(f.state["effects"]) == saved


@pytest.mark.parametrize("change", ["replace", "symlink", "hardlink", "public"])
def test_exact_original_pin_inode_not_current_pathname(fixture, change):
    f = fixture
    receipt = retained(f)
    path = f.directory / f.state["effects"][0]
    if change in {"replace", "symlink"}:
        saved = path.with_name("TEST-preserved")
        path.rename(saved)
        if change == "replace":
            path.touch(mode=0o600)
        else:
            path.symlink_to(saved)
    elif change == "hardlink":
        os.link(path, f.directory / "TEST-extra-link")
    else:
        path.chmod(0o644)
    n = len(f.state["opened"])
    with pytest.raises(ValueError):
        f.fresh().restore(receipt, before_read=lambda: None)
    assert len(f.state["opened"]) == n


def test_new_permission_loss_after_slow_GET_closes_only_own_FDs(fixture):
    f = fixture
    receipt = retained(f)
    n = len(f.state["opened"])

    def current():
        if len(f.state["opened"]) > n:
            raise PermissionError("TEST revoked after GET")

    with pytest.raises(PermissionError):
        f.fresh().restore(receipt, before_read=current)
    assert_closed(f.state["opened"][n:])
    for value in f.state["originals"]:
        os.fstat(value)


def test_fork_cannot_use_parent_recovery_or_close_parent_descriptors(fixture):
    f = fixture
    receipt = retained(f)
    with f.fresh().restore(receipt, before_read=lambda: None) as recovered:
        pid = os.fork()
        if pid == 0:
            for method in (recovered.current, recovered.close):
                try:
                    method()
                except ValueError:
                    continue
                os._exit(92)
            os._exit(91)
        assert os.waitpid(pid, 0)[1] == 91 << 8
        recovered.current()


@pytest.mark.parametrize("read_only", [False, True])
def test_shared_OBJ_GET_UAPI_only_readonly_flag_for_recovery_maps(tmp_path, monkeypatch, read_only):
    kernel = BpfCgroupDeviceLink(BpfDeviceKernel())
    directory = tmp_path / "TEST-bpffs"
    directory.mkdir(mode=0o700)
    monkeypatch.setattr(OriginalLinkPinPort, "_filesystem", lambda *_: None)
    port = OriginalLinkPinPort(
        kernel, str(directory), DirectoryPin.capture(str(directory)), "f" * 64
    )
    calls = []

    def syscall(number, command, ptr, length):
        assert number.value == kernel.kernel.number and command.value == 7 and length.value == 16
        path, fd, flags = struct.unpack("=QII", c.string_at(ptr, 16))
        assert c.string_at(path) == b"/proc/self/fd/123" and fd == 0
        calls.append(flags)
        return 456

    monkeypatch.setattr(kernel.kernel.libc, "syscall", syscall)
    assert port._object(7, "/proc/self/fd/123", read_only=read_only) == 456
    assert calls == [8 if read_only else 0]
    with pytest.raises(ValueError):
        port._object(6, "/proc/self/fd/123", fd=123, read_only=True)
    with pytest.raises(ValueError):
        port._object(7, "/proc/self/fd/123", read_only=1)
    assert len(calls) == 1


@pytest.mark.parametrize("category", ["map", "program", "link"])
def test_GET_INFO_closed_layout_no_kernel_address_export(tmp_path, monkeypatch, category):
    kernel = BpfCgroupDeviceLink(BpfDeviceKernel())
    directory = tmp_path / "TEST-bpffs"
    directory.mkdir(mode=0o700)
    port = m.OriginalTargetTracePins(
        kernel,
        str(directory),
        DirectoryPin.capture(str(directory)),
        "a" * 64,
        Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )

    def syscall(number, command, ptr, length):
        assert number.value == kernel.kernel.number and command.value == 15 and length.value == 16
        fd, size, address = struct.unpack("=IIQ", c.string_at(ptr, 16))
        assert fd == 123
        raw = bytearray(c.string_at(address, size))
        if category == "program":
            assert size == 216
            count, ids = struct.unpack_from("=IQ", raw, 52)
            assert count == 3
            c.memmove(ids, struct.pack("=3I", 7, 8, 9), 12)
            struct.pack_into("=II8s", raw, 0, 2, 456, b"12345678")
            struct.pack_into("=I", raw, 48, os.getuid())
        elif category == "map":
            assert size == 80
            struct.pack_into("=6I", raw, 0, 2, 456, 4, 64, 1, 0)
        else:
            assert size == 64
            name, maximum = struct.unpack_from("=QI", raw, 24)
            assert maximum == 64
            c.memmove(name, b"os_alloc_mem\0", 13)
            struct.pack_into("=III", raw, 0, 7, 456, 567)
            struct.pack_into("=I", raw, 16, 3)
            struct.pack_into("=Q", raw, 40, 0xFEEDEADBEEF)
            struct.pack_into("=Q", raw, 56, 1)
        c.memmove(address, bytes(raw), size)
        return 0

    monkeypatch.setattr(kernel.kernel.libc, "syscall", syscall)
    result = port._info(123, category)
    assert result["id"] == 456 and result["kind"] == category
    assert "feed" not in repr(result).lower() and "address" not in repr(result).lower()


@pytest.mark.parametrize("size", [64, 88])
def test_readonly_state_UAPI_exports_counts_not_pointer_or_TGID(tmp_path, monkeypatch, size):
    kernel = BpfCgroupDeviceLink(BpfDeviceKernel())
    directory = tmp_path / "TEST-bpffs"
    directory.mkdir(mode=0o700)
    port = m.OriginalTargetTracePins(
        kernel,
        str(directory),
        DirectoryPin.capture(str(directory)),
        "a" * 64,
        Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )

    def syscall(number, command, ptr, length):
        assert number.value == kernel.kernel.number and command.value == 1 and length.value == 32
        fd, padding, key, value, flags = struct.unpack("=IIQQQ", c.string_at(ptr, 32))
        assert fd == 123 and padding == flags == 0 and c.c_uint32.from_address(key).value == 0
        values = [0xFEEDEADBEEF, 0xFEEDEADBEEF, 2, 2, 1, 1, 0, 0xFEEDEADBEEF]
        if size == 88:
            values += [1, 0, 0]
        c.memmove(value, struct.pack("=" + "Q" * len(values), *values), size)
        return 0

    monkeypatch.setattr(kernel.kernel.libc, "syscall", syscall)
    result = port._read_state(123, size)
    assert result["created_returns"] == 2 and result["destroy_returns"] == 1
    assert 0xFEEDEADBEEF not in result.values() and "address" not in repr(result)


def test_context_enter_revocation_closes_already_opened_candidates(fixture):
    f = fixture
    receipt = retained(f)
    permitted = True

    def current():
        if not permitted:
            raise PermissionError("TEST revoked at context enter")

    start = len(f.state["opened"])
    recovered = f.fresh().restore(receipt, before_read=current)
    permitted = False
    with pytest.raises(PermissionError):
        with recovered:
            pytest.fail("revoked context yielded")
    assert recovered.closed
    assert_closed(f.state["opened"][start:])


def test_slow_read_permission_loss_never_returns_sample(fixture, monkeypatch):
    f = fixture
    receipt = retained(f)
    revoked = False

    def current():
        if revoked:
            raise PermissionError("TEST sample permission revoked")

    owner = f.fresh()
    read = owner._read_state

    def changed(*args):
        nonlocal revoked
        result = read(*args)
        revoked = True
        return result

    monkeypatch.setattr(owner, "_read_state", changed)
    with owner.restore(receipt, before_read=current) as recovered:
        with pytest.raises(PermissionError):
            recovered.sample()


def test_fresh_process_reopens_after_original_FDs_gone_TEST_kernel_only(fixture):
    f = fixture
    receipt = retained(f)
    files = {p.name: p.stat() for p in f.directory.iterdir()}
    for trace in f.traces:
        trace.closed = True
        for fd in trace.fds:
            os.close(fd)
    f.state["originals"].clear()
    pid = os.fork()
    if pid == 0:
        try:
            with f.fresh().restore(receipt, before_read=lambda: None) as recovered:
                result = recovered.sample()
                assert all(result[k] is False for k in m.FALSE)
            assert recovered.closed
        except BaseException:
            os._exit(92)
        os._exit(91)
    assert os.waitpid(pid, 0)[1] == 91 << 8
    assert {p.name: p.stat() for p in f.directory.iterdir()} == files


@pytest.mark.parametrize("fault", ["missed", "map-id", "program-tag"])
def test_kernel_identity_or_coverage_loss_cannot_return_counts(fixture, fault):
    f = fixture
    receipt = retained(f)
    with f.fresh().restore(receipt, before_read=lambda: None) as recovered:
        category = {"missed": "link", "map-id": "map", "program-tag": "program"}[fault]
        fd = next(
            value
            for role, value in recovered._fds.items()
            if role.split("/")[1].split("-")[0] == category
        )
        row = f.state["byfd"][fd]
        if fault == "missed":
            row["probe_missed"] = 1
        elif fault == "map-id":
            row["id"] += 999
        else:
            row["tag"] = "f" * 16
        with pytest.raises(ValueError):
            recovered.sample()
