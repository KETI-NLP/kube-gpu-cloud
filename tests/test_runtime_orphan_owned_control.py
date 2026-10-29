"""Actual orphan CPU keeper/SCM + existing signed Owned/CAS/permission wire.

Root/current kernel/native/BPF/GPU effects are explicit TEST projections.
The keeper never exports/disposes originals or grants physical/settlement rights.
"""

import json
import os
import select
import signal
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
from copy import deepcopy
from pathlib import Path

import pytest
import test_runtime_host_owned_command as f
from gpu_platform_agent import runtime_host_owned_command as command
from gpu_platform_agent import runtime_native_fd_keeper as keeper_module
from gpu_platform_agent import runtime_orphan_owned_guard as module
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import receive, send
from gpu_platform_agent.runtime_gpu_host_references import verify_inventory
from gpu_platform_evidence import digest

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
retained = f.retained
joint = f.joint
declared = f.declared
ACTUAL_INSPECT = ShimIdentity.inspect_kernel
ACTUAL_HANDLE = KernelProcessHandle

CONTROLLER = """
import os,socket,subprocess,sys
from dataclasses import asdict
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle,ShimIdentity
from gpu_platform_agent.runtime_cri_transport import receive,send
from gpu_platform_agent.runtime_native_fd_keeper import OriginalNativeFDKeeper,LIMIT
from gpu_platform_agent.runtime_sandbox_kernel import CgroupIdentity
channel=socket.socket(fileno=int(sys.argv[1]))
keeper=OriginalNativeFDKeeper(sys.argv[2])
anchor=subprocess.Popen([sys.executable,'-I','-B','-c','import time;time.sleep(600)'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
with KernelProcessHandle(ShimIdentity.inspect_kernel(anchor.pid)) as held:
    group=os.open('/sys/fs/cgroup'+held.original.cgroup,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
    with receive(channel,LIMIT) as (reference,fds):
        assert not fds
        record=dict(reference=reference,kernel=dict(anchor=asdict(held.original),cgroup=asdict(CgroupIdentity.read(group)),plan_sha256=reference['plan_sha256'],target_sha256=reference['binding']['target_sha256']))
        keeper.retain(record,(held.fd,group))
    # Own TEST supervisor pidfds, not a product recovery FD export.
    send(channel,record,LIMIT,(keeper.raw_pidfd,held.fd))
    channel.recv(1)
"""


@pytest.fixture
def orphan(declared, tmp_path, request, monkeypatch):
    d = declared
    journal = d["s"]["s"]["s1"]
    inventory = verify_inventory(journal, d["s"]["s"]["host_plan"])
    path = str(tmp_path / "orphan.sock")
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    process = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", CONTROLLER, str(right.fileno()), path],
        pass_fds=(right.fileno(),),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    right.close()
    pidfd = os.pidfd_open(process.pid, 0)
    held = []
    try:
        left.settimeout(10)
        send(left, inventory["members"][0], keeper_module.LIMIT)
        with receive(left, keeper_module.LIMIT) as (record, fds):
            assert len(fds) == 2
            held.extend(os.dup(fd) for fd in fds)
        receipt = json.loads(Path(path + ".json").read_bytes())
        known_actual = {process.pid, receipt["server"]["pid"], record["kernel"]["anchor"]["pid"]}
        TEST_root_inspect = ShimIdentity.inspect_kernel

        def exact_actual(pid):
            # Preserve all existing privileged Root/1/100 projections. Only
            # this TEST's known actual CPU processes use real kernel identity.
            return ACTUAL_INSPECT(pid) if pid in known_actual else TEST_root_inspect(pid)

        monkeypatch.setattr(ShimIdentity, "inspect_kernel", exact_actual)
        if getattr(request, "param", None) != "alive":
            signal.pidfd_send_signal(pidfd, signal.SIGKILL)
            assert process.wait(timeout=10) == -signal.SIGKILL
        d["value"]["orphan_keeper"] = dict(
            receipt_file=path + ".json", expected_record_sha256=digest(record)
        )
        d["write"]()
        yield d | dict(
            keeper_path=path,
            keeper_pidfd=held[0],
            anchor_pidfd=held[1],
            record=record,
            controller=process,
            inventory=inventory,
        )
    finally:
        left.close()
        if process.poll() is None:
            signal.pidfd_send_signal(pidfd, signal.SIGKILL)
        process.wait(timeout=10)
        os.close(pidfd)
        process.stdout.close()
        process.stderr.close()
        for fd in held:
            poll = select.poll()
            poll.register(fd, select.POLLIN)
            if not poll.poll(0):
                signal.pidfd_send_signal(fd, signal.SIGKILL)  # Own TEST processes only.
            assert poll.poll(10000)
            os.close(fd)


def inspect(d):
    return keeper_module.inspect_receipt(d["keeper_path"] + ".json")


def test_orphan_cleanup_reuses_existing_official_Owned_and_keeps_original_pair(orphan):
    d = orphan
    before = inspect(d)
    assert before["original_owner_exited"] and before["retained"]
    result = command.execute("--cleanup-owned", d["path"])
    assert result["current_owned_verified"] and result["original_app_cleanup_recorded"]
    assert result["orphan_keeper"]["original_native_pair_retained"]
    assert not result["orphan_keeper"]["native_metadata_retired"]
    assert result["physical_release_verified"] is result["settlement_authorized"] is False
    assert not result["execution_enabled"]
    assert all(q["phase"] == "Owned" for q in d["port"]["calls"])
    after = inspect(d)
    assert after["retained"] and not after["retired"] and after["record"] == before["record"]
    # Existing journals supply idempotence, not a replacement cleanup store.
    again = command.execute("--cleanup-owned", d["path"])
    assert again["original_app_cleanup_recorded"] and inspect(d)["retained"]


@pytest.mark.parametrize("allowed", ["permission", "ownership"])
def test_current_central_revocation_denies_orphan_effects_and_keeps_pair(orphan, allowed):
    d = orphan
    d["port"][allowed] = False
    with pytest.raises(ValueError):
        command.execute("--cleanup-owned", d["path"])
    assert d["port"]["calls"] and inspect(d)["retained"]


@pytest.mark.parametrize("orphan", ["alive"], indirect=True)
def test_live_original_owner_is_not_an_orphan_and_never_opens_central(orphan):
    d = orphan
    with pytest.raises(ValueError):
        command.execute("--cleanup-owned", d["path"])
    assert not d["port"]["calls"] and not inspect(d)["original_owner_exited"]


@pytest.mark.parametrize(
    "fault", ["hash", "receipt-copy", "record-plan", "record-target", "foreign-reference"]
)
def test_orphan_binding_and_store_fault_denies_before_Owned_permissions(orphan, monkeypatch, fault):
    d = orphan
    if fault == "hash":
        d["value"]["orphan_keeper"]["expected_record_sha256"] = "f" * 64
        d["write"]()
    elif fault == "receipt-copy":
        path = Path(d["keeper_path"] + ".json")
        copy = path.with_suffix(".TEST")
        copy.write_bytes(path.read_bytes())
        copy.chmod(0o600)
        os.replace(copy, path)
    else:
        # Metadata faults are TEST query projections only; never fake native authority.
        value = deepcopy(inspect(d))
        if fault == "record-plan":
            value["record"]["kernel"]["plan_sha256"] = "e" * 64
        elif fault == "record-target":
            value["record"]["kernel"]["target_sha256"] = "e" * 64
        else:
            value["record"]["reference"]["directory"] += "-FOREIGN"
        d["value"]["orphan_keeper"]["expected_record_sha256"] = digest(value["record"])
        d["write"]()
        monkeypatch.setattr(module, "inspect_keeper", lambda _: deepcopy(value))
    with pytest.raises((ValueError, OSError)):
        command.execute("--cleanup-owned", d["path"])
    assert not d["port"]["calls"]


@pytest.mark.parametrize("operation", ["--inspect-owned", "--check-owned", "--serve-owned-kubelet"])
def test_orphan_option_is_cleanup_only_and_never_new_execution(orphan, operation):
    d = orphan
    with pytest.raises(ValueError):
        command.execute(operation, d["path"])
    assert not d["port"]["calls"] and inspect(d)["retained"]


def test_guard_is_deny_only_under_32_readers_and_not_an_arbitrary_provider(orphan):
    d = orphan
    with ExitStack() as stack:
        custody = command._Custody(stack)
        value = module.OriginalOrphanOwnedGuard(custody, d["value"]["orphan_keeper"])
        with closing(
            S1InstallJournal(**d["s"]["s"]["s1"].read_view_args, read_only=True)
        ) as reader:
            value.bind_original(reader, d["inventory"])
        custody.bind_orphan(value)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: custody.current(), range(32)))
        with pytest.raises(ValueError):
            custody.bind_orphan(value)
        custody.orphan_guard = None
        with pytest.raises(ValueError):
            custody.current()  # Cannot clear a once-bound guard into a success.
        custody.orphan_guard = value
        signal.pidfd_send_signal(d["keeper_pidfd"], signal.SIGKILL)
        poll = select.poll()
        poll.register(d["keeper_pidfd"], select.POLLIN)
        assert poll.poll(10000)
        with pytest.raises((ValueError, OSError)):
            custody.current()


def test_explicit_current_SELF_uses_new_actor_without_rewriting_original_declaration(orphan):
    d = orphan
    d["value"]["actor"] = "current-self"
    d["write"]()
    original = Path(d["path"]).read_bytes()
    result = command.execute("--cleanup-owned", d["path"])
    assert result["original_app_cleanup_recorded"] and inspect(d)["retained"]
    assert Path(d["path"]).read_bytes() == original
    assert d["value"]["actor"] == "current-self"  # No PID patching or old actor adoption.


def test_current_SELF_requires_explicit_orphan_contract_not_general_admission(declared):
    d = declared
    d["value"]["actor"] = "current-self"
    d["write"]()
    with pytest.raises(ValueError):
        command.execute("--cleanup-owned", d["path"])
    assert not d["port"]["calls"]


@pytest.mark.parametrize("fault", ["keeper-exit", "receipt-mode", "permission"])
def test_orphan_or_rights_loss_during_central_check_denies_before_new_effect(orphan, fault):
    d = orphan
    journal = d["s"]["s"]["s1"]
    files = [Path(r["directory"], "boundary.sqlite3") for r in d["inventory"]["members"]]
    files.append(Path(d["s"]["cpu"]["directory"], "boundary.sqlite3"))
    before = {path: path.read_bytes() for path in files}
    original_s1 = journal.host_read()

    def lose(_query):
        if len(d["port"]["calls"]) != 1:
            return
        if fault == "keeper-exit":
            signal.pidfd_send_signal(d["keeper_pidfd"], signal.SIGKILL)
            poll = select.poll()
            poll.register(d["keeper_pidfd"], select.POLLIN)
            assert poll.poll(10000)
        elif fault == "receipt-mode":
            os.chmod(d["keeper_path"] + ".json", 0o640)
        else:
            d["port"]["permission"] = False

    d["port"]["hook"] = lose
    with pytest.raises((ValueError, OSError)):
        command.execute("--cleanup-owned", d["path"])
    assert d["port"]["calls"] and journal.host_read() == original_s1
    assert {path: path.read_bytes() for path in files} == before
    if fault == "permission":
        d["port"]["permission"] = True
        d["port"]["hook"] = lambda _: None
        result = command.execute("--cleanup-owned", d["path"])
        assert result["original_app_cleanup_recorded"] and inspect(d)["retained"]


def test_lost_command_output_then_explicit_reissue_uses_original_cleanup_journals(
    orphan, monkeypatch, capfd
):
    d = orphan
    with monkeypatch.context() as scope:

        def lost(*_args, **_kwargs):
            raise OSError("TEST stdout lost after cleanup commit")

        scope.setattr("builtins.print", lost)
        assert command.run("--cleanup-owned", d["path"]) == 1
    assert capfd.readouterr() == ("", "RuntimeHostOwnedCommandRejected\n")
    result = command.execute("--cleanup-owned", d["path"])
    assert result["original_app_cleanup_recorded"]
    assert not result["cleanup"]["gpu"]["member_results"]
    assert not result["cleanup"]["sandbox_results"]
    assert inspect(d)["retained"] and not inspect(d)["retired"]


def test_original_native_writer_lock_denies_until_exact_writer_exit(orphan):
    d = orphan
    lock = Path(d["inventory"]["members"][0]["directory"], "writer.lock")
    code = (
        "import fcntl,os,sys;"
        "fd=os.open(sys.argv[1],os.O_RDWR|os.O_NOFOLLOW);"
        "fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);"
        "print('TEST-original-writer-held',flush=True);sys.stdin.read()"
    )
    writer = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", code, str(lock)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    pidfd = os.pidfd_open(writer.pid, 0)
    try:
        assert writer.stdout.readline() == b"TEST-original-writer-held\n"
        with pytest.raises((ValueError, OSError)):
            command.execute("--cleanup-owned", d["path"])
        assert not d["port"]["calls"] and inspect(d)["retained"]
        writer.stdin.close()
        assert writer.wait(timeout=10) == 0
        result = command.execute("--cleanup-owned", d["path"])
        assert result["original_app_cleanup_recorded"] and inspect(d)["retained"]
    finally:
        if writer.poll() is None:
            signal.pidfd_send_signal(pidfd, signal.SIGKILL)
        writer.wait(timeout=10)
        os.close(pidfd)
        writer.stdout.close()
        writer.stderr.close()
        if not writer.stdin.closed:
            writer.stdin.close()


def test_actual_unprivileged_current_SELF_never_becomes_Root_recovery(orphan, monkeypatch):
    d = orphan
    d["value"]["actor"] = "current-self"
    d["write"]()
    monkeypatch.setattr(ShimIdentity, "inspect_kernel", ACTUAL_INSPECT)
    monkeypatch.setattr(command, "KernelProcessHandle", ACTUAL_HANDLE)
    assert ACTUAL_INSPECT(os.getpid()).uid != 0
    with pytest.raises((ValueError, OSError)):
        command.execute("--cleanup-owned", d["path"])
    assert not d["port"]["calls"]


@pytest.mark.parametrize("fault", ["extra", "missing", "relative", "bad-hash"])
def test_closed_orphan_options_contract(fault):
    value = dict(receipt_file="/TEST/original.sock.json", expected_record_sha256="a" * 64)
    if fault == "extra":
        value["grant"] = True
    elif fault == "missing":
        del value["expected_record_sha256"]
    elif fault == "relative":
        value["receipt_file"] = "relative.sock.json"
    else:
        value["expected_record_sha256"] = "not-a-hash"
    with pytest.raises(ValueError):
        module.options(value)
