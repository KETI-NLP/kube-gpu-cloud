"""Real local borrowed pipes/process; remote native/GPU replies are TEST only."""

import json
import os
import select
import subprocess
import sys
import threading
import time
from dataclasses import asdict

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.runtime_cri_peer import ShimIdentity

from scripts.runtime_original_installer_port import OriginalInstallerPort

PEER = """
import json,sys,time,hashlib
mode=sys.argv[1]
sys.stdout.buffer.write(b'TEST-PipeReady\\n');sys.stdout.buffer.flush()
if mode=='no-read':time.sleep(60)
for line in sys.stdin:
 packet=json.loads(line);op=packet['operation']
 if mode=='delay':time.sleep(.15)
 if mode=='delay-activate' and op=='activate':time.sleep(.15)
 if mode=='EOF':break
 answer=dict(event='OriginalFirstInstaller',operation=op,authority=False)
 if op=='poll':answer.update(activation_attempted=False,frontend_attempted=False)
 if op=='bind':answer.update(actual_member_current_resolved=True,host_effect_attempted=False)
 if op=='activate':answer.update(exit_code=0)
 if op=='observe-activation':answer.update(transition=dict(original_process_exited=True))
 if op=='fresh-kubelet':answer.update(identity=json.loads(sys.argv[2]))
 if mode=='vanishing-replacement' and op=='fresh-kubelet':
  answer.update(failed=True,same_originals_retained=True)
 if op=='restore-route':answer.update(route=dict(route_leaf_absent=True,original_bytes_retained=True))
 if op=='start' and mode=='relay-identity':assert packet['identity']==json.loads(sys.argv[2])
 if op=='start':answer.update(native_ready=False,original_FD_metadata=dict(profile='gpu-platform-original-frontend-metadata/v1',resources_sha256='a'*64,metadata_only=True,native_ready=False,physical_release_verified=False,settlement_authorized=False))
 if op=='observation':
  request=packet['request']
  result=dict(target_sha256=request.get('target_sha256','a'*64),operation=request['operation'],native_invoked=False,sessions=1,retained=2,delivered=2)
  if request['operation']=='observation-reference':result=dict(target_sha256='a'*64,custody_sha256='b'*64,operation=request['operation'],native_invoked=False)
  result.update({key:False for key in ['allocation_authority_verified','independent_deadline_verified','physical_release_verified','settlement_authorized','accounting_eligible','release_verified','execution_enabled']})
  answer.update(request_sha256=hashlib.sha256(json.dumps(request,sort_keys=True,separators=(',',':')).encode()).hexdigest(),result=result)
  if mode=='observation-binding':answer['request_sha256']='e'*64
  if mode=='observation-target':result['target_sha256']='e'*64
  if mode=='observation-authority':result['release_verified']=True
  if mode=='observation-reference-custody':result['custody_sha256']='invalid'
  if mode=='observation-reference-extra':result['source_path']='/TEST/not-a-selector'
  if mode=='observation-reference-native':result['native_invoked']=True
 if op in {'observe-frontend','stop'}:answer.update(original_child_exited=True)
 if op in {'cleanup-original','recover-raw'}:
  result=dict(physical_release_verified=False,settlement_authorized=False)
  result['original_app_cleanup_recorded' if op=='cleanup-original' else 'original_parent_custody_retained']=True
  if mode=='recovery-authority':result['physical_release_verified']=True
  answer['cleanup' if op=='cleanup-original' else 'recovery']=result
 if op in {'restore','restore-ready'}:answer.update(transition={})
 if op=='close':answer.update(original_frame_closed=True,no_runtime_attempt=True,restored_ready_checked=False)
 if mode=='failed':answer=dict(event='OriginalFirstInstaller',operation=op,authority=False,failed=True,same_originals_retained=True)
 if mode=='authority':answer['authority']=True
 if mode=='foreign-op':answer['operation']='not-my-operation'
 if mode=='missing-field':answer.pop('activation_attempted',None)
 raw=json.dumps(answer).encode()+b'\\n'
 if mode=='duplicate':raw=b'{"event":"OriginalFirstInstaller","operation":"poll","authority":false,"authority":false}\\n'
 if mode=='oversize':raw=b'x'*(2*1024**2+1)+b'\\n'
 if mode=='fragment':
  sys.stdout.buffer.write(raw[:12]);sys.stdout.buffer.flush();time.sleep(.05);raw=raw[12:]
 if op=='close':
  closed=dict(event='NativeExecutionCredentialsClosed',original_FDs_closed=True,original_namespace_restored=True,private_credentials_removed=True,authority=False)
  if mode=='prepared-journal':closed.update(bootstrap_journal_prepared=True,no_S1_or_GPU_effects=False,no_runtime_attempt=True)
  if mode=='bad-final-flags':closed['authority']=True
  raw+=(b'invalid' if mode=='bad-final-json' else json.dumps(closed).encode())+b'\\n'
 sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
 if op=='close':break
"""


@pytest.fixture
def factory():
    owned = []

    def make(mode="normal", timeout=2):
        def current():
            # Shape-only TEST identity, not an inspected/held native kubelet.
            return asdict(
                ShimIdentity(
                    100,
                    1,
                    100,
                    "00000000-0000-0000-0000-000000000001",
                    0,
                    0,
                    "a" * 64,
                    "/",
                    ((1, 2), (3, 4), (5, 6)),
                )
            )

        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-u", "-c", PEER, mode, json.dumps(current())],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
        )
        owned.append(child)
        # Separate interpreter startup from the deliberately short operation timeout.
        # This marker is TEST only, never native/observer Ready or GPU authority.
        assert select.select([child.stdout.fileno()], [], [], 5)[0]
        assert child.stdout.readline() == b"TEST-PipeReady\n"

        callback = None if mode in {"relay-identity", "vanishing-replacement"} else current
        return OriginalInstallerPort(child, callback, timeout=timeout), child

    try:
        yield make
    finally:
        for child in owned:
            if child.stdin is not None and not child.stdin.closed:
                child.stdin.close()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.terminate()  # only our TEST CPU process; never a native/cluster owner
                child.wait(timeout=5)
            for stream in (child.stdout, child.stderr):
                if stream is not None:
                    stream.close()


@pytest.mark.parametrize("operation", ["cleanup_original", "recover_original_raw"])
def test_recovery_uses_same_pipe_without_new_creation_identity_and_rejects_authority(
    factory, operation
):
    port, _ = factory()
    port.fresh_identity = lambda: pytest.fail("new creation identity")
    port.policy = port._policy()  # Explicit TEST creation port; original pipe/process remains.
    for _ in range(2):
        answer = getattr(port, operation)()
        result = answer["cleanup" if operation == "cleanup_original" else "recovery"]
        assert not result["physical_release_verified"] and not result["settlement_authorized"]
    bad, _ = factory("recovery-authority")
    with pytest.raises(ValueError):
        getattr(bad, operation)()
    assert bad.transport_rejected and bad.pending is not None


@pytest.mark.parametrize("value", [("foreign", False), (True, False), ("allocation", 1)])
def test_raw_recovery_invalid_request_never_writes_original_pipe(factory, value):
    port, _ = factory()
    with pytest.raises(ValueError):
        port.recover_original_raw(capability=value[0], flush=value[1])
    assert port.pending is None and not port.transport_rejected
    assert port.current()["activation_attempted"] is False


def test_same_original_pipe_sequence_retains_followup_and_caller_owns_terminal(factory):
    port, child = factory()
    assert port.current()["activation_attempted"] is False
    port.bind({"TEST": "member"})
    port.activate()
    port.observe_activation()
    port.start()
    assert port.observe_frontend()["original_child_exited"]
    port.stop()
    port.restore()
    port.restored_ready()
    assert port.close()["original_frame_closed"]
    assert not child.stdin.closed and not child.stdout.closed
    child.wait(timeout=5)
    closed = port.observe_closed()
    assert closed["terminal_exit_code"] == 0 and not closed["GPU_return_or_settlement"]
    assert port.observe_closed() == closed
    with pytest.raises(ValueError):
        port.current()


def test_restore_retires_route_before_looking_for_a_replacement(factory):
    port, child = factory("vanishing-replacement")
    with pytest.raises(ValueError):
        port.restore()
    assert port.effects == {"restore-route"}
    assert port.pending is None and child.poll() is None


def test_host_relay_reads_replacement_identity_from_original_pipe(factory):
    port, _ = factory(mode="relay-identity")
    assert port.start()["native_ready"] is False


def test_pending_poll_cannot_consume_first_close_attempt_or_discard_reply(factory):
    port, child = factory("delay", timeout=0.02)
    with pytest.raises(TimeoutError):
        port.current()
    assert port.pending == "poll"
    with pytest.raises(ValueError):
        port.close()
    assert not port.close_attempted and "close" not in port.effects
    assert port.pending == "poll" and not port.transport_rejected and child.poll() is None
    time.sleep(0.17)  # This owned TEST peer deliberately delays its original reply.
    assert port.receive_pending()["operation"] == "poll"
    with pytest.raises(TimeoutError):
        port.close()
    assert port.close_attempted and port.pending == "close" and port.effects == {"close"}
    time.sleep(0.17)
    assert port.receive_pending()["original_frame_closed"]
    child.wait(timeout=5)
    assert port.observe_closed()["terminal_exit_code"] == 0


def test_observation_reply_is_bound_to_original_request_and_can_repeat_known_metadata(factory):
    port, _ = factory()
    request = dict(operation="observation-flush", target_sha256="a" * 64, custody_sha256="b" * 64)
    for _ in range(2):
        answer = port.observation(request)
        assert answer["result"]["native_invoked"] is False
        assert answer["result"]["release_verified"] is False
        assert port.pending is port.pending_observation is None
    port.close()


def test_same_original_pipe_reference_can_supply_two_hashes_for_observation_command(factory):
    port, _ = factory()
    reference = port.observation({"operation": "observation-reference"})["result"]
    flush = {k: reference[k] for k in ("target_sha256", "custody_sha256")}
    flush["operation"] = "observation-flush"
    assert port.observation(flush)["result"]["delivered"] == 2
    assert port.pending is port.pending_observation is None
    port.close()


@pytest.mark.parametrize(
    "mode",
    [
        "observation-binding",
        "observation-authority",
        "observation-reference-custody",
        "observation-reference-extra",
        "observation-reference-native",
    ],
)
def test_reference_reply_cannot_smuggle_authority_or_unbound_bytes(factory, mode):
    port, _ = factory(mode)
    with pytest.raises(ValueError):
        port.observation({"operation": "observation-reference"})
    assert port.transport_rejected and port.pending == "observation"
    assert port.pending_observation is not None


def test_reference_timeout_consumes_same_late_reply_without_resending_or_new_owner(factory):
    port, _ = factory("delay", timeout=0.02)
    with pytest.raises(TimeoutError):
        port.observation({"operation": "observation-reference"})
    held = port.pending_observation
    port.timeout = 2
    answer = port.receive_pending()
    assert answer["result"]["custody_sha256"] == "b" * 64 and held is not None
    assert port.pending is port.pending_observation is None
    port.close()


def test_reference_selector_denied_before_original_pipe_write(factory):
    port, _ = factory()
    with pytest.raises(ValueError):
        port.observation(dict(operation="observation-reference", target_sha256="a" * 64))
    assert port.pending is port.pending_observation is None
    port.close()


def test_reference_failed_reply_is_not_a_metadata_receipt_or_automatic_retry(factory):
    port, child = factory("failed")
    with pytest.raises(ValueError, match="OriginalInstallerOperationRejected"):
        port.observation({"operation": "observation-reference"})
    assert not port.transport_rejected and port.pending is port.pending_observation is None
    assert child.poll() is None and not port.effects


@pytest.mark.parametrize(
    "mode", ["observation-binding", "observation-target", "observation-authority"]
)
def test_observation_wrong_reference_or_positive_authority_poison_same_transport(factory, mode):
    port, child = factory(mode)
    request = dict(operation="observation-flush", target_sha256="a" * 64, custody_sha256="b" * 64)
    with pytest.raises(ValueError):
        port.observation(request)
    assert (
        port.transport_rejected
        and port.pending == "observation"
        and port.pending_observation is not None
    )
    assert child.poll() is None
    with pytest.raises(ValueError):
        port.current()


@pytest.mark.parametrize("operation", ["create", "delete", "release-fence"])
def test_observation_cannot_write_native_operation_to_original_pipe(factory, operation):
    port, _ = factory()
    with pytest.raises(ValueError):
        port.observation(dict(operation=operation, target_sha256="a" * 64, custody_sha256="b" * 64))
    assert port.pending is port.pending_observation is None
    port.close()


def test_observation_timeout_retains_detached_reference_and_receives_same_late_reply(factory):
    port, _ = factory("delay", timeout=0.03)
    request = dict(operation="observation-flush", target_sha256="a" * 64, custody_sha256="b" * 64)
    with pytest.raises(TimeoutError):
        port.observation(request)
    expected = port.pending_observation
    request["target_sha256"] = "c" * 64
    with pytest.raises(ValueError):
        port.observation(request)
    assert port.pending_observation == expected
    time.sleep(0.2)
    answer = port.receive_pending()
    assert answer["result"]["target_sha256"] == "a" * 64
    assert port.pending is port.pending_observation is None


def test_observation_timeout_keeps_original_pending_request_and_repolls_same_handle(factory):
    port, child = factory("delay", timeout=0.03)
    with pytest.raises(TimeoutError):
        port.current()
    assert child.poll() is None and port.pending == "poll"
    with pytest.raises(ValueError):
        port.current()  # no request resend while reply pending
    time.sleep(0.2)
    assert port.receive_pending()["operation"] == "poll"
    assert port.pending is None and child.poll() is None


def test_fragmented_response_uses_same_buffer_without_restart(factory):
    port, child = factory("fragment")
    assert port.current()["operation"] == "poll"
    assert child.poll() is None


@pytest.mark.parametrize("operation", ["bind", "activate", "start", "stop", "restore", "close"])
def test_rejected_effect_never_replays_or_closes_original_pipes(factory, operation):
    port, child = factory("failed")
    args = ({"TEST": "member"},) if operation == "bind" else ()
    with pytest.raises(ValueError):
        getattr(port, operation)(*args)
    assert child.poll() is None and not child.stdin.closed and not child.stdout.closed
    with pytest.raises(ValueError):
        getattr(port, operation)(*args)


@pytest.mark.parametrize(
    "mode", ["authority", "foreign-op", "duplicate", "oversize", "EOF", "missing-field"]
)
def test_invalid_or_lost_response_retains_pending_and_never_infers_return(factory, mode):
    port, child = factory(mode)
    with pytest.raises((ValueError, EOFError, RuntimeError, ProtocolError)):
        port.current()
    assert port.pending == "poll"
    assert not child.stdin.closed and not child.stdout.closed
    with pytest.raises(ValueError):
        port.current()
    with pytest.raises(ValueError):
        port.receive_pending()  # no silent resynchronization after a malformed/lost line


@pytest.mark.parametrize("operation", ["bind", "activate", "start", "stop", "restore", "close"])
def test_late_effect_reply_reconciles_without_reissuing_original_command(factory, operation):
    port, child = factory("delay", timeout=0.03)
    args = ({"TEST": "member"},) if operation == "bind" else ()
    with pytest.raises(TimeoutError):
        getattr(port, operation)(*args)
    pending = "restore-route" if operation == "restore" else operation
    assert port.pending == pending and pending in port.effects
    time.sleep(0.2)
    answer = port.receive_pending()
    assert answer["operation"] == pending and port.pending is None
    with pytest.raises(ValueError):
        getattr(port, operation)(*args)
    if operation == "close":
        assert port.closed
        child.wait(timeout=5)
        assert port.observe_closed()["terminal_exit_code"] == 0
    else:
        assert child.poll() is None and not port.closed


@pytest.mark.parametrize("fault", ["child", "stdin", "stdout", "fresh", "pid", "thread"])
def test_original_object_stream_or_owner_replacement_rejected(factory, fault, monkeypatch):
    port, child = factory()
    if fault == "child":
        other, _ = factory()
        port.child = other.child
    elif fault == "stdin":
        other, _ = factory()
        monkeypatch.setattr(port.child, "stdin", other.child.stdin)
    elif fault == "stdout":
        other, _ = factory()
        monkeypatch.setattr(port.child, "stdout", other.child.stdout)
    elif fault == "fresh":
        port.fresh_identity = lambda: {}
    elif fault == "pid":
        monkeypatch.setattr(os, "getpid", lambda: port.pid + 1)
    else:
        monkeypatch.setattr(threading, "get_native_id", lambda: port.tid + 1)
    with pytest.raises(ValueError):
        port.current()
    assert port.pending is None


def test_original_child_terminal_is_not_restoration_or_permission(factory):
    port, child = factory()
    child.stdin.close()
    child.wait(timeout=5)
    with pytest.raises((ValueError, OSError)):
        port.current()
    assert not port.closed


def test_oversized_command_is_rejected_before_write_and_never_replayed(factory):
    port, child = factory()
    with pytest.raises(ValueError):
        port.bind({"TEST": "x" * 32768})
    assert port.pending is None and port.effects == {"bind"}
    assert child.poll() is None and port.current()["operation"] == "poll"


def test_blocked_original_reader_has_bounded_write_and_no_resend(factory):
    port, child = factory("no-read", timeout=0.03)
    blocking = os.get_blocking(child.stdin.fileno())
    with pytest.raises(TimeoutError):
        port.bind({"TEST": "x" * 32000})
    assert port.pending == "bind" and os.get_blocking(child.stdin.fileno()) is blocking
    assert child.poll() is None and not child.stdin.closed
    with pytest.raises(ValueError):
        port.bind({"TEST": "member"})


@pytest.mark.parametrize("mode", ["bad-final-flags", "bad-final-json"])
def test_malformed_final_record_never_silently_resynchronizes_or_claims_terminal(factory, mode):
    port, child = factory(mode)
    port.close()
    child.wait(timeout=5)
    with pytest.raises((ValueError, ProtocolError)):
        port.observe_closed()
    assert port.closed_info is None and port.transport_rejected
    with pytest.raises(ValueError):
        port.observe_closed()


@pytest.mark.parametrize("mode", ["normal", "prepared-journal"])
def test_caller_cannot_rewrite_cached_original_closure_record(factory, mode):
    port, child = factory(mode)
    port.close()
    child.wait(timeout=5)
    result = port.observe_closed()
    result["record"]["original_namespace_restored"] = False
    assert port.observe_closed()["record"]["original_namespace_restored"] is True
    assert not port.observe_closed()["GPU_return_or_settlement"]
    if mode == "prepared-journal":
        assert result["record"]["bootstrap_journal_prepared"] is True
        assert result["record"]["no_S1_or_GPU_effects"] is False
        result["record"]["bootstrap_journal_prepared"] = False
        result["record"]["no_S1_or_GPU_effects"] = True
        assert port.observe_closed()["record"]["bootstrap_journal_prepared"] is True
        assert port.observe_closed()["record"]["no_S1_or_GPU_effects"] is False


def test_text_transport_cannot_enter_binary_protocol():
    child = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", "import sys;sys.stdin.read()"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        with pytest.raises(ValueError):
            OriginalInstallerPort(child, lambda: {})
    finally:
        child.stdin.close()
        child.wait(timeout=5)
        child.stdout.close()
