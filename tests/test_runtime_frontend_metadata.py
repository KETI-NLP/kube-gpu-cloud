"""Actual CPU/SCM metadata in the real frame reply expression, not GPU readiness."""

import ast
import inspect
import io
import json
import select
from contextlib import redirect_stdout
from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_original_installer_port as transport_fixture
from gpu_platform_agent import runtime_kubelet_fd_custody as custody_module
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_evidence import digest
from test_runtime_kubelet_manager import bound as bound
from test_runtime_kubelet_manager import bridge_binary as bridge_binary
from test_runtime_kubelet_manager import coordinator as coordinator
from test_runtime_kubelet_manager import declaration as declaration
from test_runtime_kubelet_manager import envelope as envelope
from test_runtime_kubelet_manager import managed as managed
from test_runtime_kubelet_manager import prepared as prepared
from test_runtime_kubelet_manager import target as target
from test_runtime_kubelet_manager import whole as whole
from test_runtime_original_installer_port import factory as factory

from scripts import runtime_original_native_frame as frame


def real_start_reply(resources):
    """Run the actual answer expression, not a replacement serialization port.

    Only the privileged route/prelude is absent. The manager has already used
    its real CPU child/SCM/pidfd path and the original resources stay retained.
    """
    tree = ast.parse(inspect.getsource(frame._main))
    branch = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.If) and ast.unparse(node.test) == "op == 'start'"
    )
    statement = branch.body[-1]
    assert isinstance(statement, ast.Expr) and ast.unparse(statement.value.func) == "answer"
    writer = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "answer"
    )
    result = io.StringIO()
    scope = dict(vars(frame))
    scope.update(
        op="start",
        held=object(),
        driver=SimpleNamespace(start=lambda _: resources),  # TEST route adapter only.
    )
    with redirect_stdout(result):
        exec(
            compile(
                ast.Module(body=[writer, statement], type_ignores=[]),
                "<actual-frame-start-reply>",
                "exec",
            ),
            scope,
        )
    assert len(result.getvalue().splitlines()) == 1
    return result.getvalue().encode()


def test_actual_frame_start_reply_serializes_real_retained_CPU_metadata(managed):
    manager = managed["manager"]
    resources = manager.start()
    reply = real_start_reply(resources)
    value = json.loads(reply)
    assert value["authority"] is value["native_ready"] is False
    summary = value["original_FD_metadata"]
    assert summary == dict(
        profile=custody_module.METADATA_PROFILE,
        resources_sha256=digest(resources.record),
        metadata_only=True,
        native_ready=False,
        physical_release_verified=False,
        settlement_authorized=False,
    )
    assert manager.resources is resources and not resources.closed
    resources.current()
    # Mutating the detached reply is neither changing custody nor new authority.
    summary["resources_sha256"] = "0" * 64
    assert digest(resources.record) != summary["resources_sha256"]
    resources.current()


@pytest.mark.parametrize("delay", [False, True])
def test_actual_frame_packet_over_real_original_installer_pipe_no_resend_after_timeout(
    managed, factory, monkeypatch, delay
):
    manager = managed["manager"]
    resources = manager.start()
    raw = real_start_reply(resources)
    # Only the remote privileged prelude/route is replaced. Packet bytes are
    # from the actual frame writer and the real manager/SCM resource bundle.
    code = """import json,sys,time
sys.stdout.buffer.write(b'TEST-PipeReady\\n');sys.stdout.buffer.flush()
for line in sys.stdin:
 request=json.loads(line)
 assert request['operation']=='start'
 sys.stderr.buffer.write(b'S');sys.stderr.buffer.flush()
 if sys.argv[1]=='delay':time.sleep(.15)
 sys.stdout.buffer.write(PACKET);sys.stdout.buffer.flush()
""".replace("PACKET", repr(raw))
    monkeypatch.setattr(transport_fixture, "PEER", code)
    port, child = factory("delay" if delay else "normal", timeout=0.01 if delay else 2)
    if delay:
        with pytest.raises(TimeoutError):
            port.start()
        assert port.pending == "start" and not port.transport_rejected
        with pytest.raises(ValueError):
            port.start()  # Same live request remains pending, never resend/restart.
        port.timeout = 2
        answer = port.receive_pending()
    else:
        answer = port.start()
    assert answer == json.loads(raw)
    assert port.effects == {"start"} and port.pending is None
    assert select.select([child.stderr.fileno()], [], [], 2)[0]
    assert child.stderr.read(1) == b"S"
    assert not select.select([child.stderr.fileno()], [], [], 0.05)[0]
    resources.current()
    assert manager.resources is resources and not resources.closed


def valid_summary():
    return dict(
        profile="gpu-platform-original-frontend-metadata/v1",
        resources_sha256="a" * 64,
        metadata_only=True,
        native_ready=False,
        physical_release_verified=False,
        settlement_authorized=False,
    )


BAD = [
    None,
    True,
    {},
    [],
    valid_summary() | {"profile": "old-profile"},
    valid_summary() | {"resources_sha256": "not-sha256"},
    valid_summary() | {"metadata_only": False},
    valid_summary() | {"metadata_only": 1},
    valid_summary() | {"native_ready": True},
    valid_summary() | {"native_ready": 0},
    valid_summary() | {"physical_release_verified": True},
    valid_summary() | {"settlement_authorized": True},
    valid_summary() | {"fd": 12345},
    valid_summary() | {"owner_pid": 12345},
    valid_summary() | {"source_path": "/TEST/never-adopt"},
]
BAD += [
    {key: value for key, value in valid_summary().items() if key != missing}
    for missing in valid_summary()
]


@pytest.mark.parametrize("bad", BAD)
def test_malformed_metadata_or_authority_flags_reject_before_transport_resynchronization(
    factory, monkeypatch, bad
):
    with pytest.raises((ValueError, ProtocolError, TypeError)):
        custody_module.metadata_summary_valid(bad)
    code = transport_fixture.PEER.replace(
        " if op=='observation':",
        " if op=='start':answer['original_FD_metadata']=" + repr(bad) + "\n if op=='observation':",
    )
    monkeypatch.setattr(transport_fixture, "PEER", code)
    port, child = factory()
    with pytest.raises((ValueError, ProtocolError, TypeError)):
        port.start()
    assert port.transport_rejected and port.pending == "start" and port.effects == {"start"}
    with pytest.raises(ValueError):
        port.start()
    assert not port.closed and not child.stdin.closed and not child.stdout.closed


@pytest.mark.parametrize(
    "bad", [None, True, {}, [], SimpleNamespace(current=lambda: pytest.fail("foreign current"))]
)
def test_projection_rejects_nonoriginal_objects_before_current_or_serialization(bad):
    with pytest.raises(ValueError):
        custody_module.metadata_summary(bad)


@pytest.mark.parametrize("stage", ["before", "during-digest"])
def test_actual_resource_metadata_drift_denies_response_without_discarding_original_FDs(
    managed, monkeypatch, stage
):
    manager = managed["manager"]
    resources = manager.start()
    before = deepcopy(resources.record)
    original = custody_module.digest

    def mutate(value):
        result = original(value)
        resources.record["listener"]["path"] += ".TEST-change"
        return result

    if stage == "before":
        resources.record["listener"]["path"] += ".TEST-change"
    else:
        monkeypatch.setattr(custody_module, "digest", mutate)
    try:
        with pytest.raises(ValueError):
            real_start_reply(resources)
        assert manager.resources is resources and not resources.closed
    finally:
        resources.record = before
    resources.current()


def test_closed_original_resources_never_become_an_adoptable_summary(managed):
    manager = managed["manager"]
    resources = manager.start()
    assert manager.observe(milliseconds=5000)
    manager.close()
    assert resources.closed
    with pytest.raises(ValueError):
        custody_module.metadata_summary(resources)
