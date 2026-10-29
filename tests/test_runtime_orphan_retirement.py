"""Actual CPU keeper/owner SIGKILL/SCM/ACK/exit plus existing Owned journals.

Root/native kernel binding and cgroup Empty are explicit TEST projections in
these protocol tests. A separate user-cgroup probe checks actual unlink/end;
neither is actual Root/GPU/physical/settlement acceptance.
"""

import json
import os
import select
import signal
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest
import test_runtime_orphan_owned_control as f
from gpu_platform_agent import runtime_native_fd_custody as native
from gpu_platform_agent import runtime_orphan_retirement as module
from gpu_platform_evidence import canonical
from test_runtime_native_fd_keeper import pair as pair

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
prepared = f.prepared
setup = f.setup
joint = f.joint
declared = f.declared
orphan = f.orphan


@pytest.fixture
def retained(setup, tmp_path, monkeypatch, request):
    """Original signed pre-allow history, not removal of an existing grant.

    The shared older fixture deliberately publishes an app allow. This TEST
    producer omits those three app-allow events BEFORE any are written; root
    boundary/deadline provenance stays real/signed. Product validators stay strict.
    """
    import test_runtime_gpu_current as current

    create = current.create

    def unissued(*args, **kwargs):
        node, receipt = create(*args, **kwargs)
        append = node.device._append

        def without_allow(kind, operation, value):
            if operation != "device-allow":
                return append(kind, operation, value)

        monkeypatch.setattr(node.device, "_append", without_allow)
        return node, receipt

    with monkeypatch.context() as scope:
        scope.setattr(current, "create", unissued)
        original = f.retained.__wrapped__(setup, tmp_path, monkeypatch, request)
        value = next(original)
    from gpu_platform_evidence import runtime_dispatch

    bundle = value["before"]
    state = runtime_dispatch.replay(bundle, bundle["scope"], bundle["journal_key"])
    assert "device-allow" not in state["operations"]  # No history rewrite.
    try:
        yield value
    finally:
        with pytest.raises(StopIteration):
            next(original)


@pytest.fixture(autouse=True)
def TEST_protocol_projection(tmp_path, monkeypatch, request):
    path = tmp_path / "TEST-prefix.json"
    code = (
        "import json\n"
        "from dataclasses import asdict\n"
        "import gpu_platform_agent.runtime_native_fd_custody as n\n"
        "import gpu_platform_agent.runtime_orphan_retirement as r\n"
        f"n.read_retirement_prefix=lambda ref: json.loads(open({str(path)!r}).read())\n"
        "r.cgroup_end=lambda held: dict(state='Empty',identity=asdict(held.original))\n"
    )
    if request.node.name.startswith("test_complete_file_after_failed_directory_sync"):
        code += """import os
TEST_original_retire=r.Retirement.retire
TEST_failed=[False]
def TEST_directory_sync_loss(self,query,**kw):
 original_sync=os.fsync
 def sync(fd):
  if fd==kw['directory_fd'] and not TEST_failed[0]:
   TEST_failed[0]=True
   raise OSError('TEST first retirement directory fsync failed')
  return original_sync(fd)
 os.fsync=sync
 try: return TEST_original_retire(self,query,**kw)
 finally: os.fsync=original_sync
r.Retirement.retire=TEST_directory_sync_loss
"""
    controller = f.CONTROLLER.replace(
        "keeper=OriginalNativeFDKeeper(sys.argv[2])",
        "import gpu_platform_agent.runtime_native_fd_keeper as k\n"
        f"k._BOOTSTRAP={code!r}+k._BOOTSTRAP\n"
        "keeper=OriginalNativeFDKeeper(sys.argv[2])",
    )
    monkeypatch.setattr(f, "CONTROLLER", controller)
    real_eligible = module.eligible
    real_request = module.request_retirement

    def eligible(state, record):
        # ONLY kernel binding is TEST; real original signed cleanup/Unknown
        # history and all current Root/Owned paths still run unchanged.
        real_eligible(state | dict(deadline_kernel=record["kernel"]), record)

    def request(receipt, record, **kwargs):
        # Server's signed prefix replay is projected for actual CPU FDs. No
        # product test flag or alternate native authority is introduced.
        state = dict(
            head=kwargs["native_head"], sequence=1, operations={}, deadline_kernel=record["kernel"]
        )
        path.write_bytes(canonical(state))
        path.chmod(0o600)
        return real_request(receipt, record, **kwargs)

    monkeypatch.setattr(module, "eligible", eligible)
    monkeypatch.setattr(module, "request_retirement", request)
    # Preserve the inner diagnostic before the existing public recovery error
    # wrapper deliberately suppresses exception details.
    original_retire = f.module.OriginalOrphanOwnedGuard.retire

    def traced(self, owner):
        try:
            return original_retire(self, owner)
        except BaseException:
            import traceback

            traceback.print_exc()
            raise

    monkeypatch.setattr(f.module.OriginalOrphanOwnedGuard, "retire", traced)


@pytest.fixture
def retiring(orphan):
    d = orphan
    d["value"]["orphan_keeper"]["retire_metadata"] = True
    d["value"]["actor"] = "current-self"
    d["write"]()
    signal.pidfd_send_signal(d["anchor_pidfd"], signal.SIGKILL)
    poll = select.poll()
    poll.register(d["anchor_pidfd"], select.POLLIN)
    assert poll.poll(10000)
    return d


def test_official_current_owned_cleanup_disposes_unissued_copies_and_exits_same_keeper(retiring):
    d = retiring
    result = f.command.execute("--cleanup-owned", d["path"])
    report = result["orphan_metadata_retirement"]
    assert report["basis"] == "UnissuedOriginal"
    assert result["orphan_keeper"]["native_metadata_retired"]
    assert result["orphan_keeper"]["helper_exit_observed"]
    assert not result["orphan_keeper"]["original_native_pair_retained"]
    assert all(report[key] is False for key in module.FALSE_FIELDS)
    assert all(q["phase"] == "Owned" for q in d["port"]["calls"])
    saved = Path(d["keeper_path"] + ".retired.json")
    assert saved.stat().st_mode & 0o777 == 0o600
    assert json.loads(saved.read_bytes()) == report
    poll = select.poll()
    poll.register(d["keeper_pidfd"], select.POLLIN)
    assert poll.poll(0)
    # A distinct unprivileged OS process reads only the derived metadata after
    # helper exit. This is NOT a new Root Owned recovery/FD adoption acceptance.
    code = """import json,os,sys
from gpu_platform_agent.runtime_orphan_retirement import read_result
path=sys.argv[1]
receipt=json.loads(open(path+'.json').read())
directory,leaf=path.rsplit('/',1)
fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
try: print(json.dumps(read_result(fd,leaf,receipt)[0]))
finally: os.close(fd)
"""
    restarted = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, d["keeper_path"]], capture_output=True, timeout=10
    )
    assert restarted.returncode == 0 and not restarted.stderr
    assert json.loads(restarted.stdout) == report
    # New command/SELF reconciles metadata; no reconnect or repeated close.
    again = f.command.execute("--cleanup-owned", d["path"])
    assert again["orphan_metadata_retirement"] == report
    assert not again["orphan_keeper"]["helper_exit_observed"]


def test_revocation_during_ACK_prevents_success_but_preserves_known_retirement(
    retiring, monkeypatch
):
    d = retiring
    request = module.request_retirement

    def revoke(*args, **kwargs):
        result = request(*args, **kwargs)
        d["port"]["permission"] = False
        return result

    with monkeypatch.context() as scope:
        scope.setattr(module, "request_retirement", revoke)
        with pytest.raises(ValueError):
            f.command.execute("--cleanup-owned", d["path"])
    path = Path(d["keeper_path"] + ".retired.json")
    original = path.read_bytes()
    assert json.loads(original)["native_metadata_retired"] is True
    d["port"]["permission"] = True
    assert f.command.execute("--cleanup-owned", d["path"])[
        "orphan_metadata_retirement"
    ] == json.loads(original)
    assert path.read_bytes() == original


@pytest.mark.parametrize("right", ["permission", "ownership"])
def test_revocation_blocks_even_completed_metadata_reconciliation(retiring, right):
    d = retiring
    f.command.execute("--cleanup-owned", d["path"])
    raw = Path(d["keeper_path"] + ".retired.json").read_bytes()
    d["port"][right] = False
    with pytest.raises(ValueError):
        f.command.execute("--cleanup-owned", d["path"])
    assert Path(d["keeper_path"] + ".retired.json").read_bytes() == raw


def test_lost_retirement_ACK_is_not_resent_and_fresh_command_reconciles_durable_result(
    retiring, monkeypatch
):
    d = retiring
    import gpu_platform_agent.runtime_cri_transport as wire

    receive = wire.receive
    lost = []

    @contextmanager
    def drop(channel, *args, **kwargs):
        with receive(channel, *args, **kwargs) as (answer, fds):
            if "retirement" in answer:
                lost.append(answer)
                raise TimeoutError("TEST ACK consumed but not accepted")
            yield answer, fds

    with monkeypatch.context() as scope:
        scope.setattr(wire, "receive", drop)
        with pytest.raises(ValueError):  # Existing public recovery wrapper.
            f.command.execute("--cleanup-owned", d["path"])
    assert len(lost) == 1
    again = f.command.execute("--cleanup-owned", d["path"])
    assert again["orphan_metadata_retirement"] == lost[0]["retirement"]


@pytest.mark.parametrize("fault", ["mode", "record", "authority", "snapshot", "cleanup", "head"])
def test_terminal_metadata_tamper_or_stale_CAS_never_authorizes_reconciliation(retiring, fault):
    d = retiring
    f.command.execute("--cleanup-owned", d["path"])
    path = Path(d["keeper_path"] + ".retired.json")
    report = json.loads(path.read_bytes())
    if fault == "mode":
        path.chmod(0o640)
    else:
        if fault == "record":
            report["record_sha256"] = "f" * 64
        elif fault == "authority":
            report["physical_release_verified"] = True
        else:
            report[
                {"snapshot": "snapshot_sha256", "cleanup": "cleanup_sha256", "head": "native_head"}[
                    fault
                ]
            ] = "f" * 64
        path.write_bytes(canonical(report))
    with pytest.raises(ValueError):
        f.command.execute("--cleanup-owned", d["path"])


def test_live_original_anchor_cannot_be_retired_by_cleanup_success(orphan):
    d = orphan
    d["value"]["orphan_keeper"]["retire_metadata"] = True
    d["write"]()
    with pytest.raises((ValueError, OSError, TimeoutError)):
        f.command.execute("--cleanup-owned", d["path"])
    assert f.inspect(d)["retained"] and not f.inspect(d)["retired"]
    assert not Path(d["keeper_path"] + ".retired.json").exists()


@pytest.mark.parametrize("bad", [False, 1, "true", {}, None])
def test_retirement_is_explicit_strict_true_only(bad):
    value = dict(
        receipt_file="/tmp/absent.sock.json", expected_record_sha256="a" * 64, retire_metadata=bad
    )
    with pytest.raises(ValueError):
        f.module.options(value)


@pytest.mark.parametrize("fault", ["attempt", "open", "allow", "unknown", "kernel"])
def test_pure_unissued_gate_rejects_allocated_unknown_or_foreign_kernel(monkeypatch, fault):
    # Restore actual validator, not the protocol fixture's binding projection.
    import importlib.util

    spec = importlib.util.spec_from_file_location("TEST_retirement_validator", module.__file__)
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    record = dict(kernel={"TEST": "original"})
    state = dict(head="a" * 64, sequence=1, operations={}, deadline_kernel=record["kernel"])
    if fault in {"attempt", "open"}:
        state["gpu_allocation_" + fault] = {"TEST": True}
    elif fault == "allow":
        state["operations"]["device-allow"] = dict(exit_code=0)
    elif fault == "unknown":
        state["operations"]["create"] = dict(exit_code=None)
    else:
        state["deadline_kernel"] = {"TEST": "foreign"}
    with pytest.raises(ValueError):
        original.eligible(state, record)


@pytest.mark.parametrize("field", ["st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"])
def test_original_cgroup_inode_pins_ignore_normal_directory_lifecycle_metadata(monkeypatch, field):
    # Actual original cgroup2 FD; only normal mutable stat metadata is projected.
    from types import SimpleNamespace

    from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
    from gpu_platform_agent.runtime_sandbox_kernel import CgroupIdentity

    with KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as anchor:
        fd = os.open("/sys/fs/cgroup" + anchor.original.cgroup, os.O_RDONLY | os.O_DIRECTORY)
        try:
            held = native.RetainedNativeHandles(
                anchor.original, CgroupIdentity.read(fd), (anchor.fd, fd)
            )
        finally:
            os.close(fd)
        actual = os.fstat
        group_fd = held.group.fd

        def metadata(selected):
            info = actual(selected)
            if selected != group_fd:
                return info
            keys = (
                "st_dev",
                "st_ino",
                "st_uid",
                "st_gid",
                "st_mode",
                "st_nlink",
                "st_size",
                "st_mtime_ns",
                "st_ctime_ns",
            )
            return SimpleNamespace(
                **({key: getattr(info, key) for key in keys} | {field: getattr(info, field) + 1})
            )

        with monkeypatch.context() as scope:
            scope.setattr(os, "fstat", metadata)
            held.pins()
            held.close()
        assert held.closed


@pytest.fixture
def disposal(pair, tmp_path, monkeypatch):
    from copy import deepcopy

    _, anchor, group, record = pair
    held = native.RetainedNativeHandles(
        anchor.original, native.CgroupIdentity.read(group), (anchor.fd, group)
    )
    state = dict(head="a" * 64, sequence=1, operations={}, deadline_kernel=record["kernel"])
    monkeypatch.setattr(native, "read_retirement_prefix", lambda _: deepcopy(state))

    def TEST_exit(handle):
        info = os.fstat(handle.fd)
        return dict(
            profile="original-pidfd-exit/v1",
            original_sha256=handle.original.sha256,
            device=info.st_dev,
            inode=info.st_ino,
            mode=info.st_mode,
            exited=True,
        )

    monkeypatch.setattr(module, "pidfd_exit", TEST_exit)
    monkeypatch.setattr(
        module,
        "cgroup_end",
        lambda handle: dict(state="Empty", identity=handle.original.__dict__.copy()),
    )
    from uuid import uuid4

    from gpu_platform_agent.runtime_native_fd_keeper import PROFILE
    from gpu_platform_evidence import digest

    query = dict(
        profile=PROFILE,
        nonce=str(uuid4()),
        operation="retire-unissued-orphan",
        record_sha256=digest(record),
        native_head=state["head"],
        snapshot_sha256="b" * 64,
        cleanup_sha256="c" * 64,
    )
    directory = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY)
    value = module.Retirement()
    calls = []
    close = held.close
    held.close = lambda: (calls.append("close"), close())[1]
    args = dict(
        receipt={"TEST": "original receipt"},
        record=record,
        held=held,
        owner_handle=anchor,
        current=lambda: calls.append("current"),
        directory_fd=directory,
        leaf="TEST.sock",
    )
    try:
        yield value, query, args, state, calls
    finally:
        close()
        os.close(directory)


def test_failed_durable_publication_retries_only_cached_metadata_not_disposal(
    disposal, monkeypatch
):
    value, query, args, _, calls = disposal
    with monkeypatch.context() as scope:
        scope.setattr(
            module, "save_at", lambda *_: (_ for _ in ()).throw(OSError("TEST fsync/disk failure"))
        )
        with pytest.raises(OSError):
            value.retire(query, **args)
    assert value.attempted and value.result is not None and calls.count("close") == 1
    report = value.retire(query, **args)
    assert canonical(report) == value.result and calls.count("close") == 1
    assert value.retire(query, **args) == report and calls.count("close") == 1


def test_partial_or_unknown_disposal_never_retries(disposal):
    value, query, args, _, calls = disposal
    args["held"].close = lambda: (_ for _ in ()).throw(OSError("TEST uncertain FD close"))
    with pytest.raises(OSError):
        value.retire(query, **args)
    assert value.attempted and value.result is None
    with pytest.raises(ValueError):
        value.retire(query, **args)
    assert calls.count("close") == 0


@pytest.mark.parametrize("field", ["native_head", "snapshot_sha256", "cleanup_sha256"])
def test_metadata_retry_never_changes_original_CAS_binding(disposal, monkeypatch, field):
    value, query, args, _, calls = disposal
    with monkeypatch.context() as scope:
        scope.setattr(
            module, "save_at", lambda *_: (_ for _ in ()).throw(OSError("TEST publication lost"))
        )
        with pytest.raises(OSError):
            value.retire(query, **args)
    with pytest.raises(ValueError):
        value.retire(query | {field: "f" * 64}, **args)
    assert calls.count("close") == 1


def test_native_state_change_during_end_read_denies_before_disposal(disposal, monkeypatch):
    value, query, args, state, calls = disposal
    end = module.cgroup_end

    def drift(handle):
        state["head"] = "f" * 64
        return end(handle)

    monkeypatch.setattr(module, "cgroup_end", drift)
    with pytest.raises(ValueError):
        value.retire(query, **args)
    assert not value.attempted and calls.count("close") == 0


@pytest.mark.parametrize(
    "fault",
    [
        "operation",
        "profile",
        "nonce",
        "record_sha256",
        "native_head",
        "snapshot_sha256",
        "cleanup_sha256",
        "extra",
    ],
)
def test_closed_retirement_request_grammar_rejects_before_any_disposal(disposal, fault):
    value, query, args, _, calls = disposal
    changed = query | {fault: True}
    with pytest.raises((ValueError, TypeError)):
        value.retire(changed, **args)
    assert not value.attempted and calls.count("close") == 0


@pytest.mark.parametrize("failed", ["file", "directory"])
def test_existing_complete_result_requires_successful_file_and_directory_sync(
    disposal, monkeypatch, failed
):
    value, query, args, _, calls = disposal
    sync = os.fsync
    directory = args["directory_fd"]

    def first(fd):
        if fd == directory:
            raise OSError("TEST directory sync failed after complete file write")
        return sync(fd)

    with monkeypatch.context() as scope:
        scope.setattr(os, "fsync", first)
        with pytest.raises(OSError):
            value.retire(query, **args)
    assert value.result is not None and calls.count("close") == 1
    visited = []

    def retry(fd):
        kind = "directory" if fd == directory else "file"
        visited.append(kind)
        if kind == failed:
            raise OSError("TEST retry sync failure")
        return sync(fd)

    with monkeypatch.context() as scope:
        scope.setattr(os, "fsync", retry)
        with pytest.raises(OSError):
            value.retire(query, **args)
    assert failed in visited and calls.count("close") == 1
    assert canonical(value.retire(query, **args)) == value.result
    assert calls.count("close") == 1


def test_complete_file_after_failed_directory_sync_finishes_original_live_keeper_on_fresh_command(
    retiring,
):
    d = retiring
    with pytest.raises(ValueError):
        f.command.execute("--cleanup-owned", d["path"])
    path = Path(d["keeper_path"] + ".retired.json")
    before = path.read_bytes()
    poll = select.poll()
    poll.register(d["keeper_pidfd"], select.POLLIN)
    assert not poll.poll(0)  # Failed publication kept same helper/cache alive.
    assert f.inspect(d)["retired"]  # Copies closed, NOT physical GPU return.
    answer = f.command.execute("--cleanup-owned", d["path"])
    assert answer["orphan_metadata_retirement"] == json.loads(before)
    assert answer["orphan_keeper"]["helper_exit_observed"] is True
    assert path.read_bytes() == before and poll.poll(0)
