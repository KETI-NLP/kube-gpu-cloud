"""Official original-parent raw route; privileged custody positives remain TEST."""

import ast
import hashlib
import inspect
import json
import os
import select
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_allocation_prefix_recovery as fixtures
import test_runtime_original_installer_port as pipes
from gpu_platform_agent.runtime_allocation_raw import recovery_options
from gpu_platform_agent.runtime_kubelet_manager import OriginalKubeletManager
from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian
from gpu_platform_evidence import canonical
from test_observation_remote import tls_origin as tls_origin  # noqa: F401
from test_user_serving_metering import metered_user as metered_user  # noqa: F401

from scripts import runtime_original_native_frame as frame
from scripts.runtime_first_kubelet import OriginalFirstKubelet
from scripts.runtime_original_installer_port import OriginalInstallerPort

elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared
setup = fixtures.setup
target = fixtures.target
original = fixtures.original


@pytest.fixture
def parent(original):
    setup, value, state = original
    parent = object.__new__(OriginalNativeCustodian)
    parent.pid, parent.lock = os.getpid(), threading.RLock()
    parent.startup = canonical(dict(execution=dict(source=value["source"])))
    # This is TEST privileged original S1/FD/positive-exit validation. Signed
    # native storage, source files/prefix/locks and actual recovery are real.
    parent.recovery_original = lambda: (
        dict(reference={key: value[key] for key in ("directory", "bootstrap_sha256")}),
        state,
        {},
    )
    return parent, setup, value, state


def test_original_parent_explicit_prefix_reaches_same_existing_raw_recovery(parent):
    holder, setup, value, state = parent
    before = Path(value["directory"], "boundary.sqlite3").read_bytes()
    with pytest.raises(ValueError):
        holder.recover_raw()  # Default Close-only remains unchanged.
    result = holder.recover_raw(committed_prefix_only=True)
    count = 1 if not state.get("allocation_snapshots") else 2
    assert result["retained"] == count and result["original_parent_custody_retained"] is True
    assert result["committed_prefix_raw_recovered"] is True
    assert result["committed_close_raw_recovered"] is False
    assert not result["physical_release_verified"] and not result["settlement_authorized"]
    assert holder.recover_raw(committed_prefix_only=True) == result
    assert Path(value["directory"], "boundary.sqlite3").read_bytes() == before


@pytest.mark.parametrize(
    "capability", ["allocation", "physical_release", "launch_fence", "independent_deadline"]
)
def test_default_transport_options_keep_old_wire_shape_without_io(monkeypatch, capability):
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("unexpected IO"))
    assert recovery_options(capability=capability) == dict(capability=capability, flush=False)


def test_explicit_transport_options_detach_only_valid_allocation_mode():
    assert recovery_options(committed_prefix_only=True) == dict(
        capability="allocation", flush=False, committed_prefix_only=True
    )


@pytest.mark.parametrize(
    "value",
    [
        (True, False, False),
        ("other", False, False),
        ("allocation", 1, True),
        ("allocation", False, 1),
        ("physical_release", False, True),
        ("launch_fence", False, True),
        ("independent_deadline", False, True),
    ],
)
def test_invalid_transport_options_have_no_IO(monkeypatch, value):
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("unexpected IO"))
    with pytest.raises(ValueError):
        recovery_options(capability=value[0], flush=value[1], committed_prefix_only=value[2])


def driver_for(holder):
    manager = object.__new__(OriginalKubeletManager)
    manager.pid, manager.lock, manager.closed = os.getpid(), threading.RLock(), False
    manager.child = SimpleNamespace(TEST=True)
    manager.observe = lambda **_: True  # TEST positive original producer exit.
    manager.native_receiver = holder
    driver = object.__new__(OriginalFirstKubelet)
    driver.manager = manager
    driver._owner = lambda: None  # TEST privileged frame custody.
    return driver, manager


def recovery_branch():
    tree = ast.parse(inspect.getsource(frame._main))
    branch = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.If) and ast.unparse(node.test) == "op == 'recover-raw'"
    )
    shape = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Assert) and ast.unparse(node.test).startswith("set(command) ==")
    )
    return compile(
        ast.Module(body=[shape, *branch.body], type_ignores=[]),
        "<official-original-recovery-route>",
        "exec",
    )


def test_actual_frame_driver_manager_parent_method_bodies_copy_same_original(parent):
    holder, setup, value, state = parent
    driver, manager = driver_for(holder)
    driver._activation_owner = lambda: pytest.fail("new admission")
    manager.current = lambda: pytest.fail("new manager startup")
    replies = []
    exec(
        recovery_branch(),
        dict(
            driver=driver,
            op="recover-raw",
            command=dict(
                operation="recover-raw",
                capability="allocation",
                flush=False,
                committed_prefix_only=True,
            ),
            answer=lambda op, **value: replies.append((op, value)),
        ),
    )
    result = replies[0][1]["recovery"]
    assert result["retained"] == (1 if not state.get("allocation_snapshots") else 2)
    assert result["committed_close_raw_recovered"] is False
    assert result["original_parent_custody_retained"] is True


def test_manager_does_not_bypass_live_original_child_for_prefix_mode(parent):
    holder, setup, *_ = parent
    _, manager = driver_for(holder)
    manager.observe = lambda **_: False
    before = setup[0][2].status()
    with pytest.raises(ValueError):
        manager.recover_original_raw(committed_prefix_only=True)
    assert setup[0][2].status() == before


@pytest.mark.parametrize("capability", ["physical_release", "launch_fence", "independent_deadline"])
def test_parent_cannot_use_allocation_mode_to_relax_release_fact_conditions(parent, capability):
    holder, *_ = parent
    holder.recovery_original = lambda: pytest.fail("invalid mode reached original custody")
    with pytest.raises(ValueError):
        holder.recover_raw(capability=capability, committed_prefix_only=True)


NEEDLE = "  answer['cleanup' if op=='cleanup-original' else 'recovery']=result"
PREFIX_PEER = pipes.PEER.replace(
    NEEDLE,
    """  if op=='recover-raw' and packet.get('committed_prefix_only'):
   result.update(committed_prefix_raw_recovered=True,committed_close_raw_recovered=False)
   if mode=='prefix-missing':result.pop('committed_prefix_raw_recovered')
   if mode=='prefix-type':result['committed_close_raw_recovered']=1
   if mode=='prefix-authority':result['allocation_authority_verified']=True
"""
    + NEEDLE,
)
assert PREFIX_PEER != pipes.PEER


@pytest.fixture
def wire(monkeypatch):
    monkeypatch.setattr(pipes, "PEER", PREFIX_PEER)
    yield from pipes.factory.__wrapped__()


@pytest.mark.parametrize(
    "value", [("allocation", False, 1), ("physical_release", False, True), ("allocation", 1, True)]
)
def test_bad_pipe_options_do_not_install_pending_or_write(wire, value):
    port, _ = wire()
    with pytest.raises(ValueError):
        port.recover_original_raw(
            capability=value[0], flush=value[1], committed_prefix_only=value[2]
        )
    assert port.pending is port.pending_recovery is None
    assert not port.transport_rejected and not port.current()["activation_attempted"]


def test_pipe_explicit_prefix_mode_requires_matching_metadata_reply(wire):
    port, _ = wire()
    result = port.recover_original_raw(committed_prefix_only=True)["recovery"]
    assert result["committed_prefix_raw_recovered"] is True
    assert result["committed_close_raw_recovered"] is False
    assert port.pending is port.pending_recovery is None


@pytest.mark.parametrize("mode", ["prefix-missing", "prefix-type", "prefix-authority"])
def test_pipe_wrong_prefix_or_authority_reply_retains_pending_and_rejects_transport(wire, mode):
    port, _ = wire(mode)
    with pytest.raises(ValueError):
        port.recover_original_raw(committed_prefix_only=True)
    assert port.pending == "recover-raw" and port.transport_rejected
    assert json.loads(port.pending_recovery)["committed_prefix_only"] is True


def test_pipe_timeout_does_not_rewrite_original_mode_and_late_reply_is_observed(wire):
    port, _ = wire("delay", timeout=0.02)
    with pytest.raises(TimeoutError):
        port.recover_original_raw(committed_prefix_only=True)
    original = port.pending_recovery
    with pytest.raises(ValueError):
        port.recover_original_raw(committed_prefix_only=False)
    assert port.pending_recovery == original and port.pending == "recover-raw"
    time.sleep(0.25)
    assert port.receive_pending()["recovery"]["committed_close_raw_recovered"] is False
    assert port.pending is port.pending_recovery is None


def test_fork_cannot_send_or_overwrite_original_pipe_recovery_policy(wire):
    port, _ = wire()
    pid = os.fork()
    if pid == 0:
        try:
            port.recover_original_raw(committed_prefix_only=True)
        except ValueError:
            os._exit(0)
        os._exit(91)
    assert os.waitpid(pid, 0)[1] == 0
    assert port.pending is port.pending_recovery is None
    assert port.current()["activation_attempted"] is False


ROUTE_PEER = """import json,sys,threading,os
from pathlib import Path
from gpu_platform_agent.runtime_native_fd_custody import OriginalNativeCustodian
from gpu_platform_evidence import canonical
from test_runtime_original_prefix_route import driver_for,recovery_branch
v=json.loads(Path(sys.argv[1]).read_bytes())
parent=object.__new__(OriginalNativeCustodian)
parent.pid,parent.lock=os.getpid(),threading.RLock()
parent.startup=canonical(dict(execution=dict(source=v['value']['source'])))
parent.recovery_original=lambda:(dict(reference={k:v['value'][k] for k in ('directory','bootstrap_sha256')}),v['state'],{})
driver,_=driver_for(parent)
body=recovery_branch()
def answer(op,**result):
 print(json.dumps(dict(event='OriginalFirstInstaller',operation=op,authority=False,**result)),flush=True)
print('TEST-PipeReady',flush=True)
for line in sys.stdin:
 command=json.loads(line);op=command['operation']
 try:exec(body,dict(driver=driver,op=op,command=command,answer=answer))
 except BaseException:answer(op,failed=True,same_originals_retained=True)
"""


def test_actual_pipe_frame_driver_manager_custodian_TLS_API_loss_retry_and_revoke(
    parent, tmp_path, h, metered_user, tls_origin
):
    from conftest import query
    from test_allocation_authority_provider import register

    _, setup, value, state = parent
    box = setup[0][2]
    registered = box.registered
    box.close()
    native = Path(value["directory"], "boundary.sqlite3")
    before = native.read_bytes()
    url, ca, server = tls_origin
    value["source"]["transport"].update(
        server=url,
        ca_file=str(ca),
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        connect_address="127.0.0.1",
    )
    Path(value["source"]["transport"]["token_file"]).write_text("scoped-token")
    register(h, registered, "scoped-token")
    ledger_before = {
        table: query(h, "SELECT count(*) n FROM control." + table)[0]["n"]
        for table in ("ledger", "usage_intervals")
    }
    lost, statuses = [], []

    def protocol(method, path, body):
        reply = h.client.request(
            method, path, json=body, headers={"Authorization": "Bearer scoped-token"}
        )
        statuses.append((method, reply.status_code))
        if method == "POST" and reply.status_code == 200 and not lost:
            lost.append(True)
            return 0, {}
        return reply.status_code, reply.json()

    server["TEST_protocol"] = protocol
    config = tmp_path / "TEST-original-frame-route.json"
    config.write_bytes(canonical(dict(value=value, state=state)))
    config.chmod(0o600)
    child = subprocess.Popen(
        [
            sys.executable,
            "-B",
            "-c",
            # The isolated installed interpreter intentionally has no pytest.
            # Append only parent test tooling; do not bridge product sources.
            "import sys;sys.path.append("
            + repr(str(Path(pytest.__file__).resolve().parents[1]))
            + ");"
            + ROUTE_PEER,
            str(config),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert select.select([child.stdout.fileno()], [], [], 30)[0]
        line = child.stdout.readline()
        assert line == b"TEST-PipeReady\n", child.stderr.read() if not line else line
        port = OriginalInstallerPort(child, lambda: pytest.fail("new creation identity"))
        with pytest.raises(ValueError):
            port.recover_original_raw(flush=True)  # Default Close gate, no source RPC.
        assert not server["requests"]
        with pytest.raises(ValueError):
            port.recover_original_raw(flush=True, committed_prefix_only=True)
        assert lost and not port.transport_rejected and port.pending is None, statuses
        result = port.recover_original_raw(flush=True, committed_prefix_only=True)["recovery"]
        count = 1 if not state.get("allocation_snapshots") else 2
        assert result["acknowledged"] == count and result["committed_close_raw_recovered"] is False
        assert not result["physical_release_verified"] and not result["settlement_authorized"]
        assert sum(method == "POST" for method, *_ in server["requests"]) == count
        assert (
            port.recover_original_raw(flush=True, committed_prefix_only=True)["recovery"][
                "delivered"
            ]
            == 0
        )
        with h.db.uow() as u:
            u.allocation_authority.revoke(registered["registration"]["source_id"], 1)
            u.commit()
        with pytest.raises(ValueError):
            port.recover_original_raw(flush=True, committed_prefix_only=True)
        assert not port.transport_rejected
    finally:
        child.stdin.close()
        try:
            assert child.wait(10) == 0
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(5)
            child.stdout.close()
            child.stderr.close()
    assert native.read_bytes() == before
    assert {
        table: query(h, "SELECT count(*) n FROM control." + table)[0]["n"]
        for table in ledger_before
    } == ledger_before
