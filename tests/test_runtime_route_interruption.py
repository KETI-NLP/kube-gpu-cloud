"""Real local inode/pipe/CPU pidfd tests; no actual kubelet/GPU authority."""

import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_original_installer_port as ports
from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent import runtime_kubelet_transition as transition
from gpu_platform_agent import runtime_route_interruption as recovery
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_evidence import digest

from scripts.runtime_original_installer_port import OriginalInstallerOperationRejected
from scripts.runtime_rejected_activation_cleanup import RejectedActivationCleanup

factory = ports.factory


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(transition, "root", lambda: None)  # Local file TEST, not root authority.
    host = tmp_path / "host"
    host.mkdir(mode=0o700)
    (host / route.DEFAULT).write_bytes(b"TEST baseline\n")
    (host / route.DEFAULT).chmod(0o600)
    own = tmp_path / "original"
    route.prepare(
        own,
        host,
        route.snapshot(host),
        "unix:///var/lib/gpu-platform/TEST/k.sock",
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )
    with route.operation(own) as (fd, _, plan):
        saved = dict(
            profile=transition.PROFILE,
            plan_sha256=plan["sha256"],
            original=asdict(ShimIdentity.inspect_kernel(os.getpid())),
            baseline_endpoint="unix:///TEST/baseline.sock",
        )
        saved["sha256"] = digest(saved)
        route.save_at(fd, "transition.json", saved)
        route.save_at(fd, "publish-intent.json", dict(plan_sha256=plan["sha256"]))
    return host, own, dict(plan_sha256=plan["sha256"], transition_sha256=saved["sha256"])


def test_explicit_retention_keeps_unknown_history_and_existing_retire_can_follow(env):
    host, own, pins = env
    before = {p.name: p.read_bytes() for p in own.iterdir()}
    assert recovery.retain(own, **pins)["publication_outcome_unknown"]
    assert (own / "retained").stat().st_ino == (own / "body").stat().st_ino
    assert all((own / name).read_bytes() == raw for name, raw in before.items())
    assert recovery.retain(own, **pins)["runtime_or_GPU_or_accounting_authority"] is False
    assert not (host / route.LEAF).exists() and not (own / "published.json").exists()
    with pytest.raises(ValueError):
        route.publish(own)  # Still unresolved, never a successful publish/retry grant.
    assert route.retire(own)["original_bytes_retained"]
    with pytest.raises(ValueError):
        recovery.retain(own, **pins)


@pytest.mark.parametrize(
    "change",
    [
        "plan",
        "transition",
        "foreign-leaf",
        "foreign-retained",
        "body",
        "defaults",
        "boot",
        "published",
        "signal",
    ],
)
def test_changed_scope_or_foreign_state_never_overwritten(env, change, monkeypatch):
    host, own, pins = env
    if change in {"plan", "transition"}:
        pins[change + "_sha256"] = "e" * 64
    elif change.startswith("foreign"):
        leaf = host / route.LEAF if change == "foreign-leaf" else own / "retained"
        leaf.write_bytes((own / "body").read_bytes())
        leaf.chmod(0o600)
        foreign = leaf.stat().st_ino
    elif change == "body":
        (own / "body").write_bytes(b"wrong")
    elif change == "defaults":
        (host / route.DEFAULT).write_bytes(b"wrong")
    elif change == "boot":
        original = Path.read_text
        monkeypatch.setattr(
            Path,
            "read_text",
            lambda p, *a, **kw: (
                str(uuid4())
                if str(p) == "/proc/sys/kernel/random/boot_id"
                else original(p, *a, **kw)
            ),
        )
    elif change == "published":
        with route.operation(own) as (fd, _, value):
            route.save_at(fd, "published.json", route.result(value, published_original_inode=True))
    else:
        (own / "activate-signal-intent.json").write_text("TEST unknown intent")
    with pytest.raises((ValueError, OSError)):
        recovery.retain(own, **pins)
    if change.startswith("foreign"):
        assert leaf.stat().st_ino == foreign
    assert not (own / recovery.RECEIPT).exists()


@pytest.mark.parametrize("point", ["before-link", "after-link", "after-fsync", "after-receipt"])
def test_lost_response_reopens_same_inode_never_recreates_publication(env, point, monkeypatch):
    host, own, pins = env
    link, sync, record = recovery.os.link, recovery.os.fsync, route.record
    raised = False

    def effect(*a, **kw):
        nonlocal raised
        if not raised and point == "before-link":
            raised = True
            raise OSError("TEST before link")
        answer = link(*a, **kw)
        if not raised and point == "after-link":
            raised = True
            raise OSError("TEST lost link reply")
        return answer

    def fsync(fd):
        nonlocal raised
        sync(fd)
        if not raised and point == "after-fsync" and (own / "retained").exists():
            raised = True
            raise OSError("TEST lost fsync reply")

    def write(fd, name, value):
        nonlocal raised
        record(fd, name, value)
        if not raised and point == "after-receipt" and name == recovery.RECEIPT:
            raised = True
            raise OSError("TEST lost receipt reply")

    monkeypatch.setattr(recovery.os, "link", effect)
    monkeypatch.setattr(recovery.os, "fsync", fsync)
    monkeypatch.setattr(route, "record", write)
    with pytest.raises(OSError):
        recovery.retain(own, **pins)
    assert recovery.retain(own, **pins)["original_inode_retained"]
    assert (own / "retained").stat().st_ino == (own / "body").stat().st_ino
    assert not (host / route.LEAF).exists()


def test_racing_foreign_leaf_is_preserved_and_no_receipt_claimed(env, monkeypatch):
    host, own, pins = env
    link = recovery.os.link

    def race(*a, **kw):
        link(*a, **kw)
        (host / route.LEAF).write_bytes(b"TEST foreign")

    monkeypatch.setattr(recovery.os, "link", race)
    with pytest.raises(ValueError):
        recovery.retain(own, **pins)
    assert (host / route.LEAF).read_bytes() == b"TEST foreign"
    assert (own / "retained").stat().st_ino == (own / "body").stat().st_ino
    assert not (own / recovery.RECEIPT).exists()


def test_concurrent_preservation_uses_one_original_inode(env):
    from concurrent.futures import ThreadPoolExecutor

    host, own, pins = env
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: recovery.retain(own, **pins), range(16)))
    assert all(row == results[0] for row in results)
    assert (own / "retained").stat().st_ino == (own / "body").stat().st_ino
    assert (own / "body").stat().st_nlink == 2 and not (host / route.LEAF).exists()


def test_actual_CPU_process_loss_after_link_resumes_only_preservation(env):
    host, own, pins = env
    repo = Path(__file__).resolve().parents[1]
    paths = [str(repo), *map(str, sorted((repo / "packages").glob("*/src")))]
    code = """
import sys,os,json
from pathlib import Path
sys.path[:0]=PATHS
from gpu_platform_agent import runtime_route_interruption as r
from gpu_platform_agent import runtime_kubelet_transition as t
t.root=lambda:None # TEST CPU file permissions only
link=r.os.link
def lost(*a,**kw):
 link(*a,**kw)
 os._exit(79)
r.os.link=lost
r.retain(Path(sys.argv[1]),**json.loads(sys.argv[2]))
""".replace("PATHS", repr(paths))
    answer = subprocess.run(
        [sys.executable, "-B", "-c", code, str(own), json.dumps(pins)], capture_output=True
    )
    assert answer.returncode == 79
    assert (own / recovery.INTENT).exists() and not (own / recovery.RECEIPT).exists()
    assert recovery.retain(own, **pins)["original_inode_retained"]
    assert (own / "retained").stat().st_ino == (own / "body").stat().st_ino
    assert not (host / route.LEAF).exists()


PEER = """
import json,sys,time
mode=sys.argv[1]
print('TEST-PipeReady',flush=True)
for line in sys.stdin:
 op=json.loads(line)['operation']
 a=dict(event='OriginalFirstInstaller',operation=op,authority=False)
 if op=='bind':a.update(actual_member_current_resolved=True,host_effect_attempted=False)
 elif op=='activate':a.update(exit_code=1,transition=None)
 elif op in {'restore','restore-ready'}:
  if mode=='EOF-cleanup':break
  if mode=='partial-EOF':
   sys.stdout.write('{"event":"OriginalFirstInstaller",');sys.stdout.flush();break
  t=dict(profile='gpu-platform-kubelet-route-transition/v1',plan_sha256='a'*64,direction='restore',
   runtime_or_GPU_or_accounting_authority=False,supervisor_restart_verified=False,native_whole_route_verified=False)
  if op=='restore':t.update(signal_intent_durable=True,signal_return_recorded=True,original_process_exited=mode!='still-live',automatic_signal_retry=False)
  else:t.update(current_original_incarnation_checked=True,metadata_route_and_Ready_checked=True,live_endpoint='unix:///TEST/baseline.sock')
  a['transition']=t
  if mode=='failed':a=dict(event='OriginalFirstInstaller',operation=op,authority=False,failed=True,same_originals_retained=True)
  if mode=='foreign-plan':t['plan_sha256']='b'*64
  if mode=='authority':t['runtime_or_GPU_or_accounting_authority']=True
  if mode=='foreign-op':a['operation']='activate'
  if mode=='delayed':time.sleep(.15)
 elif op=='close':a.update(original_frame_closed=True,no_runtime_attempt=False,restored_ready_checked=True)
 else:raise AssertionError('TEST cleanup-only violation')
 print(json.dumps(a),flush=True)
 if op=='close':
  t=dict(event='NativeExecutionCredentialsClosed',original_FDs_closed=True,original_namespace_restored=True,
   bootstrap_journal_prepared=True,normal_route_restoration_checked=True,private_credentials_removed=True,native_root_preserved=True,
   no_runtime_attempt=False,no_S1_or_GPU_effects=False,authority=False)
  if mode=='bad-terminal':t['no_runtime_attempt']=True
  print(json.dumps(t),flush=True)
  break
"""


def rejected(factory, monkeypatch, mode="normal", timeout=2):
    monkeypatch.setattr(ports, "PEER", PEER)
    port, child = factory(mode, timeout=timeout)
    port.bind({"TEST": "bound member"})
    with pytest.raises(ValueError):
        port.activate()
    assert port.transport_rejected and port.pending == "activate" and not port.buffer
    return port, child


@pytest.mark.parametrize("mode", ["normal", "still-live"])
def test_same_original_cleanup_never_reenables_normal_port_or_claims_GPU(
    factory, monkeypatch, mode
):
    port, child = rejected(factory, monkeypatch, mode)
    view = RejectedActivationCleanup(port, plan_sha256="a" * 64)
    with pytest.raises(ValueError):
        view.close()
    assert view.restore()["transition"]["original_process_exited"] is (mode == "normal")
    assert view.restored_ready()["transition"]["metadata_route_and_Ready_checked"]
    view.close()
    assert child.wait(timeout=5) == 0
    answer = view.observe_closed()
    assert answer["terminal_exit_code"] == 0 and answer["GPU_return_or_settlement"] is False
    assert answer["record"]["no_runtime_attempt"] is False
    assert view.observe_closed() == answer
    assert (
        port.transport_rejected
        and port.pending == "activate"
        and port.effects == {"bind", "activate"}
    )
    for method in (port.activate, port.start, port.restore, port.close):
        with pytest.raises(ValueError):
            method()


def test_no_second_view_no_new_operations_and_wrong_thread_denied_before_write(
    factory, monkeypatch
):
    from concurrent.futures import ThreadPoolExecutor

    port, _ = rejected(factory, monkeypatch)
    view = RejectedActivationCleanup(port, plan_sha256="a" * 64)
    with pytest.raises(ValueError):
        RejectedActivationCleanup(port, plan_sha256="a" * 64)
    for op in ("bind", "activate", "start", "stop", "operating", "recover-raw"):
        with pytest.raises(ValueError):
            view._once(op)
    with ThreadPoolExecutor(1) as pool:
        with pytest.raises(ValueError):
            pool.submit(view.restore).result()
    assert not view.effects and view.pending is None
    view.restore()
    with pytest.raises(ValueError):
        view.restore()


@pytest.mark.parametrize("mode", ["foreign-plan", "authority", "foreign-op"])
def test_ambiguous_cleanup_never_drained_or_retried(factory, monkeypatch, mode):
    port, _ = rejected(factory, monkeypatch, mode)
    view = RejectedActivationCleanup(port, plan_sha256="a" * 64)
    with pytest.raises(ValueError):
        view.restore()
    assert view.rejected and view.pending == "restore"
    with pytest.raises(ValueError):
        view.receive_pending()
    assert port.pending == "activate" and port.transport_rejected


def test_declared_cleanup_failure_is_not_retried(factory, monkeypatch):
    port, _ = rejected(factory, monkeypatch, "failed")
    view = RejectedActivationCleanup(port, plan_sha256="a" * 64)
    with pytest.raises(OriginalInstallerOperationRejected):
        view.restore()
    assert view.pending is None and not view.rejected and not view.restore_acknowledged
    with pytest.raises(ValueError):
        view.restore()
    with pytest.raises(ValueError):
        view.restored_ready()


@pytest.mark.parametrize("mode", ["EOF-cleanup", "partial-EOF"])
def test_zero_transport_exit_without_terminal_is_not_cleanup_or_replay_permission(
    factory, monkeypatch, mode
):
    port, child = rejected(factory, monkeypatch, mode)
    view = RejectedActivationCleanup(port, plan_sha256="a" * 64)
    with pytest.raises(EOFError):
        view.restore()
    assert child.wait(timeout=5) == 0  # A transport exit0 does NOT close the remote originals.
    assert view.rejected and view.pending == "restore" and view.effects == {"restore"}
    assert not view.closed and view.closed_info is None and not view.restore_acknowledged
    for action in (view.restore, view.receive_pending, view.close, view.observe_closed):
        with pytest.raises(ValueError):
            action()
    with pytest.raises(ValueError):
        RejectedActivationCleanup(port, plan_sha256="a" * 64)
    assert port.transport_rejected and port.pending == "activate" and not port.closed


def test_same_delayed_reply_observed_without_resending(factory, monkeypatch):
    port, _ = rejected(factory, monkeypatch, "delayed", timeout=0.02)
    view = RejectedActivationCleanup(port, plan_sha256="a" * 64)
    with pytest.raises(TimeoutError):
        view.restore()
    assert view.pending == "restore" and not view.rejected
    with pytest.raises(ValueError):
        view.restore()
    time.sleep(0.18)
    assert view.receive_pending()["operation"] == "restore"
    assert view.effects == {"restore"} and port.pending == "activate"


def test_truthful_partial_activation_terminal_not_normalized_to_pre_native(factory, monkeypatch):
    port, child = rejected(factory, monkeypatch, "bad-terminal")
    view = RejectedActivationCleanup(port, plan_sha256="a" * 64)
    view.restore()
    view.restored_ready()
    view.close()
    assert child.wait(timeout=5) == 0
    with pytest.raises(ValueError):
        view.observe_closed()
    assert view.rejected and view.closed_info is None


@pytest.mark.parametrize("change", ["buffer", "effects", "fresh-identity", "pending", "plan"])
def test_mutated_original_binding_never_accepted(factory, monkeypatch, change):
    port, _ = rejected(factory, monkeypatch)
    view = RejectedActivationCleanup(port, plan_sha256="a" * 64)
    if change == "buffer":
        port.buffer = b"TEST unknown reply"
    elif change == "effects":
        port.effects.add("start")
    elif change == "fresh-identity":
        port.fresh_identity = lambda: pytest.fail("foreign callback")
    elif change == "pending":
        port.pending = None
    else:
        view.plan_sha256 = "b" * 64
    with pytest.raises(ValueError):
        view.restore()
    assert not view.effects


def test_original_witness_observes_actual_CPU_kernel_exit_not_timeout_or_new_pid(env, monkeypatch):
    host, own, pins = env
    # The shared fixture's transition must bind this exact TEST process before
    # a new witness is constructed; no actual kubelet or GPU signal is sent.
    child = subprocess.Popen([sys.executable, "-I", "-B", "-c", "import time;time.sleep(60)"])
    try:
        # Wait until exec has completed; this TEST child never touches a GPU.
        for _ in range(100):
            original = ShimIdentity.inspect_kernel(child.pid)
            if (
                original.executable_sha256
                == ShimIdentity.inspect_kernel(os.getpid()).executable_sha256
            ):
                break
            time.sleep(0.01)
        with route.operation(own) as (fd, _, value):
            saved = json.loads(route.read_at(fd, "transition.json")[0])
            saved["original"] = asdict(original)
            saved["sha256"] = digest({k: v for k, v in saved.items() if k != "sha256"})
            (own / "transition.json").unlink()  # TEST fixture setup only, never recovery behavior.
            route.save_at(fd, "transition.json", saved)
        pins["transition_sha256"] = saved["sha256"]
        witness = recovery.RestorationWitness(own, asdict(original), **pins)
        with pytest.raises(FileNotFoundError):
            witness.observe()  # No durable signal intent means no exit receipt.
        with KernelProcessHandle(original) as held:
            assert transition.fd_pin(held.fd) == witness.fd_pin
            event = dict(
                plan_sha256=pins["plan_sha256"],
                transition_sha256=pins["transition_sha256"],
                original=asdict(original),
                pidfd_pin=transition.fd_pin(held.fd),
            )
            with route.operation(own) as (fd, _, _):
                route.save_at(fd, "restore-signal-intent.json", event)
            assert witness.observe()["original_process_exited"] is False
            signal.pidfd_send_signal(held.fd, signal.SIGTERM)
        child.wait(timeout=5)
        assert witness.observe()["original_process_exited"] is True
        assert (own / "restore-signal-exited.json").exists()
        witness.close()
        with pytest.raises(ValueError):
            witness.observe()
        assert not (host / route.LEAF).exists()
    finally:
        if child.poll() is None:
            child.terminate()  # Own CPU TEST only.
        child.wait(timeout=5)
