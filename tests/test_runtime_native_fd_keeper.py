"""Actual own CPU/pidfd/cgroup2/SCM keeper. Never GPU/root/fence acceptance."""

import fcntl
import json
import os
import signal
import socket
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from dataclasses import asdict
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_native_fd_custody as custody_module
from gpu_platform_agent import runtime_native_fd_keeper as module
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import receive, send
from gpu_platform_agent.runtime_kubelet_frontend import envelope
from gpu_platform_agent.runtime_sandbox_kernel import CgroupIdentity
from gpu_platform_evidence import canonical, digest
from test_runtime_native_fd_receiver import receiver as receiver
from test_runtime_native_owned_recovery import captured as captured

ACTUAL_HANDLES = custody_module.RetainedNativeHandles


@pytest.fixture
def pair():
    child = subprocess.Popen(
        [sys.executable, "-I", "-B", "-u", "-c", "import sys;print('CPU-ready');sys.stdin.read()"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert child.stdout.readline() == b"CPU-ready\n"
    with ExitStack() as stack:
        process = stack.enter_context(KernelProcessHandle(ShimIdentity.inspect_kernel(child.pid)))
        group = os.open(
            "/sys/fs/cgroup" + process.original.cgroup, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC
        )
        stack.callback(os.close, group)
        record = dict(
            reference={"TEST_CPU_metadata_only": True},
            kernel=dict(anchor=asdict(process.original), cgroup=asdict(CgroupIdentity.read(group))),
        )
        try:
            yield child, process, group, record
        finally:
            child.stdin.close()
            child.wait(timeout=10)
            child.stdout.close()
            child.stderr.close()


@pytest.fixture
def keeper(tmp_path):
    tmp_path.chmod(0o700)
    value = module.OriginalNativeFDKeeper(str(tmp_path / "keeper.sock"))
    try:
        yield value
    finally:
        if not value.closed:
            if value.retained and not value.retired:
                # Own disposable TEST helper holds ONLY actual CPU descriptors.
                # Never a production cleanup path or physical completion claim.
                if value.child.poll() is None:
                    signal.pidfd_send_signal(value.raw_pidfd, signal.SIGKILL)
                value.child.wait(timeout=10)
                value.channel.close()
                os.close(value.raw_pidfd)
            else:
                value.close()


def inspect(value):
    return module.inspect_receipt(value.path + ".json")


def test_actual_original_pair_retained_before_ACK_capabilities_drop_and_known_retirement(
    keeper, pair
):
    child, process, group, record = pair
    receipt = json.loads(keeper.receipt)
    assert os.stat(keeper.path + ".json").st_mode & 0o777 == 0o600
    assert inspect(keeper)["retained"] is False
    flags = [fcntl.fcntl(fd, fcntl.F_GETFL) for fd in (process.fd, group)]
    result = keeper.retain(record, (process.fd, group))
    assert result["record_sha256"] == digest(record) and result["metadata_only"]
    report = inspect(keeper)
    assert report["record"] == json.loads(canonical(record))
    assert report["retained"] and not report["retired"]
    assert report["original_anchor_exited"] is report["original_owner_exited"] is False
    assert all(
        report[key] is False
        for key in (
            "physical_release_verified",
            "settlement_authorized",
            "allocation_authority_verified",
            "independent_deadline_verified",
            "accounting_eligible",
            "native_invoked",
        )
    )
    fields = envelope(receipt["server"]["pid"])
    assert fields[b"NoNewPrivs"] == 1
    assert all(fields[key] == 0 for key in (b"CapEff", b"CapPrm", b"CapInh", b"CapAmb"))
    keeper.check_current(record)
    with pytest.raises(ValueError):
        keeper.close()
    keeper.retire(record)  # TEST owner retirement of CPU metadata, not GPU permission.
    keeper.retire(record)  # Original known ACK idempotence, no second control write.
    assert inspect(keeper)["retired"]
    keeper.close()
    assert keeper.child.returncode == 0 and os.path.exists(keeper.path + ".json")
    assert child.poll() is None  # Disposing mirror copies is NOT killing the original.
    assert flags == [fcntl.fcntl(fd, fcntl.F_GETFL) for fd in (process.fd, group)]


def test_32_competing_retains_send_original_pair_only_once(keeper, pair):
    _, process, group, record = pair

    def attempt(_):
        try:
            keeper.retain(record, (process.fd, group))
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(attempt, range(32))) == 1
    assert inspect(keeper)["retained"]
    keeper.check_current(record)


def test_lost_retain_ACK_preserves_independent_copies_and_never_resends(keeper, pair, monkeypatch):
    _, process, group, record = pair
    receive = module.receive

    @contextmanager
    def lost(*args, **kwargs):
        with receive(*args, **kwargs):
            raise TimeoutError("TEST consumed ACK lost before acceptance")
            yield  # pragma: no cover

    monkeypatch.setattr(module, "receive", lost)
    with pytest.raises(TimeoutError):
        keeper.retain(record, (process.fd, group))
    assert keeper.retained and keeper.failed and not keeper.retired
    monkeypatch.setattr(module, "receive", receive)
    assert inspect(keeper)["retained"]
    with pytest.raises(ValueError):
        keeper.retain(record, (process.fd, group))
    with pytest.raises(ValueError):
        keeper.check_current(record)
    with pytest.raises(ValueError):
        keeper.close()


@pytest.mark.parametrize("fault", ["reverse", "count", "closed", "wrong-anchor", "wrong-cgroup"])
def test_bad_pair_denies_before_independent_ACK_and_preserves_borrowed_originals(
    keeper, pair, fault
):
    _, process, group, record = pair
    given = deepcopy(record)
    fds = (process.fd, group)
    if fault == "reverse":
        fds = tuple(reversed(fds))
    elif fault == "count":
        fds = (process.fd,)
    elif fault == "closed":
        closed = os.dup(group)
        os.close(closed)
        fds = process.fd, closed
    elif fault == "wrong-anchor":
        given["kernel"]["anchor"]["start_ticks"] += 1
    else:
        given["kernel"]["cgroup"]["inode"] += 1
    with pytest.raises((ValueError, OSError)):
        keeper.retain(given, fds)
    assert not keeper.retired
    process.inspect()
    CgroupIdentity.read(group)


@pytest.mark.parametrize("fault", ["receipt-copy", "receipt-mode", "parent-mode", "foreign-socket"])
def test_store_custody_drift_denies_further_checks_but_keeps_process_and_metadata(
    keeper, pair, fault
):
    import socket
    from pathlib import Path

    _, process, group, record = pair
    keeper.retain(record, (process.fd, group))
    receipt = Path(keeper.path + ".json")
    if fault == "receipt-copy":
        copy = receipt.with_suffix(".TEST")
        copy.write_bytes(receipt.read_bytes())
        copy.chmod(0o600)
        os.replace(copy, receipt)
    elif fault == "receipt-mode":
        receipt.chmod(0o640)
    elif fault == "parent-mode":
        receipt.parent.chmod(0o750)
    else:
        os.rename(keeper.path, keeper.path + ".original")
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as foreign:
            foreign.bind(keeper.path)
            os.chmod(keeper.path, 0o600)
    try:
        with pytest.raises((ValueError, OSError)):
            keeper.check_current(record)
        assert keeper.child.poll() is None and keeper.retained and not keeper.retired
        with pytest.raises((ValueError, OSError)):
            inspect(keeper)
    finally:
        receipt.parent.chmod(0o700)


CONTROLLER = """
import socket,sys
from gpu_platform_agent.runtime_cri_transport import receive,send
from gpu_platform_agent.runtime_native_fd_keeper import OriginalNativeFDKeeper,LIMIT
channel=socket.socket(fileno=int(sys.argv[1]))
keeper=OriginalNativeFDKeeper(sys.argv[2])
with receive(channel,LIMIT) as (record,fds):
    keeper.retain(record,fds)
# TEST supervisor alone receives own helper pidfd for bounded TEST teardown.
# Product read-only recovery never exports any FD or grants disposal.
send(channel,{'TEST_ready':True},LIMIT,(keeper.raw_pidfd,))
channel.recv(1)
"""


def test_whole_owner_SIGKILL_keeps_original_pair_and_fresh_readonly_CLI(tmp_path, pair):
    import select

    anchor, process, group, record = pair
    tmp_path.chmod(0o700)
    path = str(tmp_path / "independent.sock")
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    helper_fd = None
    controller = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", CONTROLLER, str(right.fileno()), path],
        pass_fds=(right.fileno(),),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    right.close()
    controller_fd = os.pidfd_open(controller.pid, 0)  # Own Popen, not PID rediscovery.
    try:
        left.settimeout(10)
        send(left, record, module.LIMIT, (process.fd, group))
        with receive(left, module.LIMIT) as (answer, fds):
            assert answer == {"TEST_ready": True} and len(fds) == 1
            helper_fd = os.dup(fds[0])
        before = module.inspect_receipt(path + ".json")
        assert before["retained"] and not before["original_owner_exited"]
        signal.pidfd_send_signal(controller_fd, signal.SIGKILL)
        assert controller.wait(timeout=10) == -signal.SIGKILL

        def inspect_cli():
            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-m",
                    "gpu_platform_agent.runtime_native_fd_keeper",
                    "--inspect-receipt",
                    path + ".json",
                ],
                capture_output=True,
                timeout=10,
            )
            assert result.returncode == 0, result.stderr.decode()
            assert not result.stderr
            return json.loads(result.stdout)

        after = inspect_cli()  # Fresh process, no original parent object/native key.
        assert after["retained"] and after["original_owner_exited"] and not after["retired"]
        assert canonical(after["record"]) == canonical(before["record"]) == canonical(record)
        assert after["original_anchor_exited"] is False and anchor.poll() is None
        # TERM is not an instruction to discard retained originals.
        signal.pidfd_send_signal(helper_fd, signal.SIGTERM)
        assert inspect_cli()["retained"]
        signal.pidfd_send_signal(process.fd, signal.SIGKILL)
        assert anchor.wait(timeout=10) == -signal.SIGKILL
        ended = inspect_cli()
        assert ended["original_anchor_exited"] and ended["retained"]
        assert ended["physical_release_verified"] is ended["settlement_authorized"] is False
    finally:
        left.close()
        if controller.poll() is None:
            signal.pidfd_send_signal(controller_fd, signal.SIGKILL)
        controller.wait(timeout=10)
        os.close(controller_fd)
        controller.stdout.close()
        controller.stderr.close()
        if helper_fd is not None:
            signal.pidfd_send_signal(helper_fd, signal.SIGKILL)  # Own TEST helper only.
            poll = select.poll()
            poll.register(helper_fd, select.POLLIN)
            assert poll.poll(10000)
            os.close(helper_fd)


@pytest.mark.parametrize("operation", ["retire", "retain", "close", "check"])
def test_readonly_listener_never_mutates_or_exports_originals(keeper, pair, operation):
    from uuid import uuid4

    _, process, group, record = pair
    keeper.retain(record, (process.fd, group))
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
        client.settimeout(2)
        client.connect(keeper.path)
        send(
            client,
            dict(profile=module.PROFILE, nonce=str(uuid4()), operation=operation),
            module.LIMIT,
        )
        with pytest.raises((ValueError, OSError)):
            with receive(client, module.LIMIT):
                pytest.fail("read-only listener accepted mutating operation")
    assert inspect(keeper)["retained"] and not keeper.retired
    keeper.check_current(record)


def test_lost_retirement_ACK_never_retries_or_discards_parent_uncertainty(
    keeper, pair, monkeypatch
):
    _, process, group, record = pair
    keeper.retain(record, (process.fd, group))
    original_receive = module.receive

    @contextmanager
    def lost(*args, **kwargs):
        with original_receive(*args, **kwargs):
            raise TimeoutError("TEST original retirement response lost")
            yield  # pragma: no cover

    monkeypatch.setattr(module, "receive", lost)
    with pytest.raises(TimeoutError):
        keeper.retire(record)
    monkeypatch.setattr(module, "receive", original_receive)
    assert keeper.retire_attempted and keeper.failed and not keeper.retired
    assert inspect(keeper)["retired"]  # Metadata knowledge is NOT a replacement control ACK.
    with pytest.raises(ValueError):
        keeper.retire(record)
    with pytest.raises(ValueError):
        keeper.close()


@pytest.mark.parametrize(
    "key",
    [
        "metadata_only",
        "accepted",
        "retained",
        "retired",
        "original_owner_exited",
        "original_anchor_exited",
        "physical_release_verified",
        "settlement_authorized",
        "allocation_authority_verified",
        "independent_deadline_verified",
        "accounting_eligible",
        "native_invoked",
        "extra-authority",
    ],
)
def test_inspect_response_strict_bool_and_extra_authority_rejection(key):
    query = dict(profile=module.PROFILE, operation="inspect", nonce="TEST")
    result = module._answer(
        query,
        accepted=True,
        retained=True,
        retired=False,
        original_owner_exited=False,
        original_anchor_exited=False,
        record=dict(reference={}, kernel={}),
    )
    module.inspect_result_valid(query, result)
    if key == "extra-authority":
        result[key] = True
    else:
        result[key] = int(result[key])
    with pytest.raises(ValueError):
        module.inspect_result_valid(query, result)


@pytest.mark.parametrize("fault", ["none", "helper-death", "retain-ACK-lost"])
def test_parent_ACK_and_next_effect_check_require_actual_independent_keeper(
    keeper, pair, receiver, monkeypatch, fault
):
    parent, wire, query, state, _, _, _, _ = receiver
    _, process, group, record = pair
    # Signed original S1/parent peer/SCM are real. GPU grammar is explicitly
    # TEST-projected to our actual own CPU pair; this is not native authority.
    kernel = query["kernel"] | record["kernel"]
    query["kernel"] = state["deadline_kernel"] = kernel

    def TEST_cpu_snapshot(value):
        return SimpleNamespace(
            record=lambda: deepcopy(value),
            anchor=module.identity(value["anchor"]),
            cgroup=CgroupIdentity(**value["cgroup"]),
            target_sha256=value["target_sha256"],
            plan_sha256=value["plan_sha256"],
        )

    monkeypatch.setattr(
        custody_module, "GPUKernelSnapshot", SimpleNamespace(from_record=TEST_cpu_snapshot)
    )
    monkeypatch.setattr(custody_module, "RetainedNativeHandles", ACTUAL_HANDLES)
    monkeypatch.setattr(custody_module, "OriginalNativeFDKeeper", module.OriginalNativeFDKeeper)
    parent.keeper.close()  # Empty explicit TEST fixture keeper only.
    parent.keeper = keeper
    parent.policy = parent._policy()  # TEST setup, never product adoption.
    wire.settimeout(0.1)
    retain = keeper.retain
    if fault == "retain-ACK-lost":

        def lost(*args):
            retain(*args)
            raise TimeoutError("TEST independent retain completed but parent response lost")

        monkeypatch.setattr(keeper, "retain", lost)
    try:
        if fault == "retain-ACK-lost":
            with pytest.raises(TimeoutError):
                parent._accept(query, (process.fd, group))
            with pytest.raises(TimeoutError):
                with receive(wire, custody_module.LIMIT):
                    pytest.fail("native ACK before independent retain confirmation")
            assert inspect(keeper)["retained"] and not parent.held.closed
            return
        parent._accept(query, (process.fd, group))
        with receive(wire, custody_module.LIMIT) as (ack, fds):
            assert not fds and ack == custody_module._ack(query)
        assert inspect(keeper)["retained"] and not parent.held.closed
        check = query | dict(action="check")
        if fault == "helper-death":
            signal.pidfd_send_signal(keeper.raw_pidfd, signal.SIGKILL)
            keeper.child.wait(timeout=10)
            with pytest.raises(ValueError):
                parent._accept(check, ())
            with pytest.raises(TimeoutError):
                with receive(wire, custody_module.LIMIT):
                    pytest.fail("dead keeper admitted later effect")
            assert not parent.held.closed
        else:
            parent._accept(check, ())
            with receive(wire, custody_module.LIMIT) as (ack, fds):
                assert not fds and ack == custody_module._ack(check)
            state["gpu_claim_release_result"] = {"TEST": True}
            parent._accept(query | dict(action="retire"), ())
            with receive(wire, custody_module.LIMIT):
                pass
            assert inspect(keeper)["retired"] and parent.retired and parent.held.closed
            parent.close()
    finally:
        if parent.held is not None and not parent.held.closed:
            parent.held.close()  # Only disposable own CPU TEST handles.


def test_existing_listener_is_never_unlinked_adopted_or_restarted(keeper):
    before = os.lstat(keeper.path)
    with pytest.raises(ValueError):
        module.OriginalNativeFDKeeper(keeper.path)
    assert os.lstat(keeper.path) == before and not inspect(keeper)["retained"]


@pytest.mark.parametrize("retained", [False, True])
def test_safe_own_close_does_not_require_new_path_admission(keeper, pair, retained):
    _, process, group, record = pair
    if retained:
        keeper.retain(record, (process.fd, group))
        keeper.retire(record)
    os.chmod(keeper.path + ".json", 0o640)  # Own TEST receipt drift, no pair remains.
    keeper.close()
    assert keeper.closed and keeper.child.returncode == 0


@pytest.mark.parametrize("operation", ["retain", "check_current", "retire", "close"])
def test_fork_cannot_inherit_control_or_wait_on_original_parent_mutex(keeper, pair, operation):
    import select

    _, process, group, record = pair
    entered, release = threading.Event(), threading.Event()

    def hold():
        with keeper.lock:
            entered.set()
            release.wait(10)

    thread = threading.Thread(target=hold)
    thread.start()
    assert entered.wait(2)
    child = os.fork()
    if child == 0:
        args = (
            (record, (process.fd, group))
            if operation == "retain"
            else (() if operation == "close" else (record,))
        )
        try:
            getattr(keeper, operation)(*args)
        except ValueError:
            os._exit(92)
        os._exit(91)
    fd = os.pidfd_open(child)
    try:
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        exited = bool(poll.poll(1500))
        if not exited:
            signal.pidfd_send_signal(fd, signal.SIGKILL)  # Own TEST child only.
        assert os.waitpid(child, 0)[1] == 92 << 8 and exited
    finally:
        os.close(fd)
        release.set()
        thread.join(timeout=5)
    assert not inspect(keeper)["retained"]


def test_parent_without_keeper_cannot_ACK_or_duplicate_original_pair(receiver):
    parent, _, query, _, _, _, held, publisher = receiver
    parent.keeper.close()  # Empty TEST fixture only.
    parent.keeper = None
    parent.policy = parent._policy()
    with pytest.raises(ValueError):
        parent._accept(query, (publisher.fd, publisher.fd))
    assert not parent.attempted and parent.held is None and not held
    parent.close()


def test_unissued_cleanup_rechecks_rights_after_known_keeper_retirement_ACK(captured, monkeypatch):
    parent, owner, control, _, held, *_ = captured
    retire = parent.keeper.retire

    def revoke(record):
        retire(record)
        control["permission"] = False

    monkeypatch.setattr(parent.keeper, "retire", revoke)
    with pytest.raises(ValueError):
        parent.cleanup_owned(owner)
    assert parent.keeper.retired and not parent.retired and not held.closed
    assert parent.cleanup_receipt is None
    with pytest.raises(ValueError):
        parent.cleanup_owned(owner)
    control["permission"] = True
    monkeypatch.setattr(parent.keeper, "retire", retire)
    result = parent.cleanup_owned(owner)
    assert parent.keeper.calls.count("retire") == 1
    assert parent.retired and held.closed and not result["physical_release_verified"]
    parent.close()
