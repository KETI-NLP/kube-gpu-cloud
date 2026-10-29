"""Existing signed claim chain; central/Root/GPU positives are explicit TEST.

No new claim CAS, ledger, source/fact or physical authority. Actual keeper CPU
protocol/SCM/disposal is exercised separately from the TEST GPU binding.
"""

from copy import deepcopy
from types import SimpleNamespace

import pytest
import test_runtime_gpu_claim_release as f
import test_runtime_orphan_retirement as r
from gpu_platform_agent import runtime_settled_orphan as module
from gpu_platform_agent.runtime_gpu_app_cleanup import prerequisite
from gpu_platform_evidence import digest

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
ended = f.ended
target = f.target
certificates = f.certificates
deadline_installed = f.deadline_installed
fence_installed = f.fence_installed
installed = f.installed
ready = f.ready
pair = r.pair
disposal = r.disposal


@pytest.fixture
def completed(ready):
    native, wire, controls, settlement, central = ready
    _, node, issuer, owner, *_ = native
    issuer.release_claim(settlement)
    # Explicit TEST unit-stop producer, not a claim that the old creator can
    # issue new controls after claim completion. Append through the unchanged
    # signed replay contract; never edit/remove any original event.
    from gpu_platform_evidence.runtime_dispatch import operation_id

    journal = node.handler.authority.journal
    for operation in prerequisite(journal.state())["pending_operations"]:
        assert operation.startswith("deadline-stop-")
        role = operation.removeprefix("deadline-stop-")
        installed = journal.state()["operations"]["deadline-" + role]
        op = operation_id(journal.binding, operation)
        journal.append(
            "Dispatch",
            op,
            dict(
                operation=operation,
                target_sha256=node.target_sha256,
                plan_sha256=installed["plan_sha256"],
                command_sha256=digest("TEST stop " + role),
            ),
        )
        journal.append(
            "Receipt",
            op,
            dict(operation=operation, exit_code=0, invocations=installed["invocations"]),
        )
    state = node.handler.authority.journal.state()
    record = dict(
        reference=dict(binding=node.handler.authority.journal.binding),
        kernel=state["deadline_kernel"],
    )
    return state, record, native, wire, controls, settlement, central


def test_completed_existing_signed_claim_is_not_a_new_CAS_or_accountant(completed):
    state, record, native, *_ = completed
    journal = native[1].handler.authority.journal
    before = journal.bundle()
    assert prerequisite(state)["original_app_cleanup_recorded"]
    assert module.claim_digest(state, record) == digest(
        dict(intent=state["gpu_claim_release_intent"], result=state["gpu_claim_release_result"])
    )
    assert journal.bundle() == before and not native[3].gpu_claims


@pytest.mark.parametrize(
    "fault",
    [
        "no-intent",
        "no-result",
        "no-open",
        "no-close",
        "no-deadline",
        "no-fence",
        "no-physical",
        "result-digest",
        "foreign-binding",
        "foreign-kernel",
        "unresolved-operation",
        "cleanup-incomplete",
        "promoted-receipt",
        "changed-facts",
    ],
)
def test_missing_unknown_foreign_or_mutated_completion_never_disposes(completed, fault):
    state, record, native, *_ = completed
    state, record = deepcopy(state), deepcopy(record)
    before = native[1].handler.authority.journal.bundle()
    if fault.startswith("no-"):
        key = {
            "intent": "gpu_claim_release_intent",
            "result": "gpu_claim_release_result",
            "open": "gpu_allocation_open",
            "close": "gpu_allocation_close",
            "deadline": "gpu_deadline_facts",
            "fence": "gpu_fence_facts",
            "physical": "gpu_physical_facts",
        }[fault[3:]]
        state.pop(key)
    elif fault == "result-digest":
        state["gpu_claim_release_result"]["intent_sha256"] = "0" * 64
    elif fault == "foreign-binding":
        record["reference"]["binding"]["target_sha256"] = "0" * 64
    elif fault == "foreign-kernel":
        record["kernel"]["plan_sha256"] = "0" * 64
    elif fault == "unresolved-operation":
        state["operations"]["device-deny"]["exit_code"] = None
    elif fault == "cleanup-incomplete":
        state["operations"].pop("device-deny")
    elif fault == "promoted-receipt":
        state["gpu_claim_release_intent"]["receipt"]["physical_release_verified"] = True
    else:
        state["gpu_physical_facts"][-1]["fact"]["allocation"]["container_id"] = "0" * 64
    with pytest.raises(ValueError):
        module.claim_digest(state, record)
    assert native[1].handler.authority.journal.bundle() == before and not native[3].gpu_claims


@pytest.fixture
def owned_completed(completed, monkeypatch):
    from gpu_platform_agent.runtime_gpu_owned import OwnedGPUCurrent
    from gpu_platform_agent.runtime_host_owned import OwnedHostRecovery

    state, record, native, wire, controls, settlement, central = completed
    # Exact typed outer Owned reader/graph/permission ports are explicit TEST.
    # Existing signed history, central HTTP decoding, nonce/time/chain remain real.
    owner = object.__new__(OwnedHostRecovery)
    owner.gpu = SimpleNamespace(TEST_graph=True)
    flags = dict(permission=True, reader_live=True, calls=0)

    def permissions():
        flags["calls"] += 1
        if not flags["permission"]:
            raise ValueError("TEST current whole-graph permission revoked")

    owner._permissions = permissions
    reader = object.__new__(OwnedGPUCurrent)
    reader.host_graph = reader.graph_pin = owner.gpu

    def current(self):
        assert self is reader
        if not flags["reader_live"]:
            raise ValueError("TEST original Owned reader closed")

    monkeypatch.setattr(OwnedGPUCurrent, "_check", current)
    authority = native[1].handler.authority
    reader.authority, reader.native = authority, native[1].handler.native
    original_reader = central.original_reader
    original_slots = authority.gpu_installation_reader, authority.gpu_installation_reader_pin
    central.original_reader = reader
    authority.gpu_installation_reader = authority.gpu_installation_reader_pin = reader
    try:
        yield completed, owner, reader, flags
    finally:
        central.original_reader = original_reader
        authority.gpu_installation_reader, authority.gpu_installation_reader_pin = original_slots
        wire["after"], wire["fault"] = None, None


def test_existing_fresh_settlement_read_reauthorizes_without_any_history_write(owned_completed):
    (state, record, native, wire, *_rest), owner, _, flags = owned_completed
    journal = native[1].handler.authority.journal
    before, calls = journal.bundle(), len(wire["calls"])
    assert module.current_settlement(owner, native[1], state, record) == module.claim_digest(
        state, record
    )
    assert len(wire["calls"]) == calls + 1 and flags["calls"] >= 4
    assert journal.bundle() == before and not native[3].gpu_claims
    assert module.current_settlement(owner, native[1], state, record) == module.claim_digest(
        state, record
    )
    assert wire["calls"][-1]["nonce"] != wire["calls"][-2]["nonce"]
    assert journal.bundle() == before


def test_completed_chain_survives_current_schema_metadata_change(owned_completed, monkeypatch):
    import io
    import json

    (state, record, native, _, _, _, central), owner, _, _ = owned_completed
    journal = native[1].handler.authority.journal
    before = journal.bundle()
    opener = central.remote.transport.http
    original_open = opener.open

    def upgraded(request, timeout):
        with original_open(request, timeout) as response:
            value = json.load(response)
        if "snapshot" in value:
            value["snapshot"]["schema_version"] += 2
            value["snapshot"]["migration_count"] += 2
            value["snapshot_sha256"] = digest(value["snapshot"])
        return io.BytesIO(json.dumps(value).encode())

    monkeypatch.setattr(opener, "open", upgraded)
    assert module.current_settlement(owner, native[1], state, record) == module.claim_digest(
        state, record
    )
    assert journal.bundle() == before and not native[3].gpu_claims


@pytest.mark.parametrize(
    "fault",
    [
        "network",
        "revoked",
        "chain",
        "allocation",
        "ceiling",
        "reader",
        "slot",
        "graph",
        "reader-authority",
        "reader-native",
        "permission",
        "slow",
    ],
)
def test_current_settlement_loss_does_not_repair_claim_or_promote_metadata(owned_completed, fault):
    (state, record, native, wire, _, _, central), owner, reader, flags = owned_completed
    before = native[1].handler.authority.journal.bundle()
    if fault in {"network", "revoked", "chain", "allocation", "ceiling"}:
        wire["fault"] = fault
    else:

        def drift():
            if fault == "reader":
                central.original_reader = None
            elif fault == "slot":
                native[1].handler.authority.gpu_installation_reader = None
            elif fault == "graph":
                reader.host_graph = None
            elif fault == "reader-authority":
                reader.authority = None
            elif fault == "reader-native":
                reader.native = None
            elif fault == "permission":
                flags["permission"] = False
            else:
                from datetime import timedelta

                native[0][5][0] += timedelta(seconds=11)

        wire["after"] = drift
    with pytest.raises(ValueError):
        module.current_settlement(owner, native[1], state, record)
    assert native[1].handler.authority.journal.bundle() == before and not native[3].gpu_claims


@pytest.mark.parametrize("fault", [None, "post-ACK-revocation", "post-ACK-chain"])
def test_existing_orphan_guard_connects_settled_proof_before_and_after_metadata_RPC(
    owned_completed, monkeypatch, fault
):
    from contextlib import contextmanager
    from threading import RLock

    from gpu_platform_agent import runtime_orphan_retirement as retirement
    from gpu_platform_agent.runtime_orphan_owned_guard import OriginalOrphanOwnedGuard
    from gpu_platform_evidence import canonical

    (state, record, native, wire, *_), owner, _, flags = owned_completed
    node = native[1]
    graph = owner.gpu
    graph.journal = object()  # TEST original S1 admission/graph; tested separately.
    graph.refs = {node.target_sha256: record["reference"]}
    graph.nodes = {node.target_sha256: node}
    graph.snapshot = {"TEST_snapshot": "one original graph"}
    graph.current = lambda: None
    owner.sandbox = SimpleNamespace(
        runtime=SimpleNamespace(
            handler=SimpleNamespace(
                authority=SimpleNamespace(
                    journal=SimpleNamespace(
                        state=lambda: dict(head="a" * 64, sequence=1, operations={})
                    )
                )
            )
        )
    )
    lock, entered = RLock(), []

    @contextmanager
    def leases():
        with lock:
            entered.append("original-lease")
            yield

    owner._leases = leases
    guard = object.__new__(OriginalOrphanOwnedGuard)
    guard.retire_metadata, guard.attempted, guard.terminal = True, False, None
    guard.bound = graph.journal, "TEST inventory"
    guard.record, guard.receipt = canonical(record), canonical({"TEST_receipt": True})
    guard.current = lambda: {"record": record}
    metadata = []
    guard._adopt_result = lambda: metadata[-1]

    def request(receipt, supplied_record, **kwargs):
        assert receipt == {"TEST_receipt": True} and supplied_record == record
        assert kwargs["claim_release_sha256"] == module.claim_digest(state, record)
        assert len(entered) == 1 and lock._is_owned()
        result = {
            k: kwargs[k]
            for k in ("native_head", "snapshot_sha256", "cleanup_sha256", "claim_release_sha256")
        }
        metadata.append(result)
        if fault == "post-ACK-revocation":
            flags["permission"] = False
        elif fault == "post-ACK-chain":
            wire["fault"] = "chain"
        return result, False

    monkeypatch.setattr(retirement, "request_retirement", request)  # TEST metadata transport only.
    before, calls = node.handler.authority.journal.bundle(), len(wire["calls"])
    if fault is None:
        assert guard.retire(owner) == metadata[-1]
        assert len(wire["calls"]) == calls + 2
        assert wire["calls"][-1]["nonce"] != wire["calls"][-2]["nonce"]
    else:
        with pytest.raises(ValueError):
            guard.retire(owner)
        assert guard.attempted and len(metadata) == 1
    assert node.handler.authority.journal.bundle() == before and not native[3].gpu_claims


@pytest.fixture
def settled_disposal(disposal, completed):
    value, query, args, state, calls = disposal
    completed_state, completed_record, *_ = completed
    # Retained handles are actual own CPU FDs. Only GPU kernel correspondence
    # and end positives are TEST, exactly as the original disposal fixture.
    args["record"]["reference"] = deepcopy(completed_record["reference"])
    state.clear()
    state.update(deepcopy(completed_state))
    state["deadline_kernel"] = args["record"]["kernel"]
    query.update(
        operation="retire-settled-orphan",
        record_sha256=digest(args["record"]),
        native_head=state["head"],
        claim_release_sha256=module.claim_digest(state, args["record"]),
    )
    return value, query, args, state, calls


def test_settled_disposal_reuses_same_durable_once_only_retirement(settled_disposal, monkeypatch):
    from gpu_platform_agent import runtime_orphan_retirement as retire

    value, query, args, _, calls = settled_disposal

    def lost(*_args):
        raise OSError("TEST derived publication lost AFTER own descriptor close")

    with monkeypatch.context() as scope:
        scope.setattr(retire, "save_at", lost)
        with pytest.raises(OSError):
            value.retire(query, **args)
    assert calls.count("close") == 1 and value.attempted
    result = value.retire(query, **args)
    assert result["basis"] == "SettledOriginal" and result["profile"] == retire.SETTLED_PROFILE
    assert result["claim_release_sha256"] == query["claim_release_sha256"]
    assert all(result[k] is False for k in retire.FALSE_FIELDS)
    assert value.retire(query, **args) == result and calls.count("close") == 1


@pytest.mark.parametrize("fault", ["digest", "missing-result", "head"])
def test_settled_disposal_never_replaces_original_claim_proof(settled_disposal, fault):
    value, query, args, state, calls = settled_disposal
    if fault == "digest":
        query["claim_release_sha256"] = "0" * 64
    elif fault == "missing-result":
        state.pop("gpu_claim_release_result")
    else:
        query["native_head"] = "0" * 64
    with pytest.raises(ValueError):
        value.retire(query, **args)
    assert not value.attempted and calls.count("close") == 0


def test_settled_query_has_closed_distinct_opcode_and_no_unissued_fallback():
    from uuid import uuid4

    from gpu_platform_agent import runtime_orphan_retirement as retire
    from gpu_platform_agent.runtime_native_fd_keeper import PROFILE

    query = dict(
        profile=PROFILE,
        nonce=str(uuid4()),
        operation="retire-settled-orphan",
        **dict.fromkeys(
            (
                "record_sha256",
                "native_head",
                "snapshot_sha256",
                "cleanup_sha256",
                "claim_release_sha256",
            ),
            "a" * 64,
        ),
    )
    retire.query_valid(query)
    for bad in [
        query | dict(operation="retire-unissued-orphan"),
        {k: v for k, v in query.items() if k != "claim_release_sha256"},
        query | dict(claim_release_sha256=True),
        query | dict(settlement_authorized=True),
        None,
        [],
    ]:
        with pytest.raises(ValueError):
            retire.query_valid(bad)


def test_original_signed_claim_prefix_reader_uses_no_private_key_or_new_writer(
    completed, monkeypatch
):
    from gpu_platform_agent import runtime_bootstrap as bootstrap
    from gpu_platform_agent import runtime_native_fd_custody as custody

    state, record, native, *_ = completed
    journal = native[1].handler.authority.journal
    body = bootstrap.receipt(str(journal.directory), native[-1])
    original = bootstrap.receipt
    monkeypatch.setattr(bootstrap, "receipt", lambda *a: original(*a) | dict(gpu_managed=True))
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("private key/native restore"))
    ref = dict(
        directory=str(journal.directory),
        directory_pin=body["directory_pin"],
        bootstrap_sha256=native[-1],
        public_key=body["public_key"],
        plan_sha256=body["plan_sha256"],
        binding=journal.binding,
    )
    before = journal.bundle()
    assert custody.read_retirement_prefix(ref) == state
    assert module.claim_digest(custody.read_retirement_prefix(ref), record) == module.claim_digest(
        state, record
    )
    assert journal.bundle() == before


@pytest.mark.parametrize("lost_ACK", [False, True])
def test_actual_orphan_keeper_settled_opcode_durable_reply_and_fresh_reconciliation(
    completed, pair, tmp_path, monkeypatch, lost_ACK
):
    import json
    import os
    import select
    import signal
    import socket
    import subprocess
    import sys
    from contextlib import contextmanager

    import test_runtime_native_fd_keeper as keeper_fixture
    from gpu_platform_agent import runtime_cri_transport as transport
    from gpu_platform_agent import runtime_orphan_retirement as retire
    from gpu_platform_agent.runtime_native_fd_keeper import LIMIT
    from gpu_platform_evidence import canonical

    anchor, process, group, record = pair
    state = deepcopy(completed[0])
    record["reference"] = deepcopy(completed[1]["reference"])
    state["deadline_kernel"] = record["kernel"]  # Explicit TEST GPU-to-own-CPU binding.
    tmp_path.chmod(0o700)
    prefix = tmp_path / "TEST-public-prefix.json"
    prefix.write_bytes(canonical(state))
    prefix.chmod(0o600)
    # Actual owner/anchor pidfd exits; only original GPU prefix correspondence
    # and cgroup Empty are TEST. This cannot serve as real allocation authority.
    bootstrap = (
        "import json\nfrom dataclasses import asdict\n"
        "import gpu_platform_agent.runtime_native_fd_custody as n\n"
        "import gpu_platform_agent.runtime_orphan_retirement as r\n"
        f"n.read_retirement_prefix=lambda ref: json.loads(open({str(prefix)!r}).read())\n"
        "r.cgroup_end=lambda held: dict(state='Empty',identity=asdict(held.original))\n"
    )
    code = keeper_fixture.CONTROLLER.replace(
        "keeper=OriginalNativeFDKeeper(sys.argv[2])",
        "import gpu_platform_agent.runtime_native_fd_keeper as k\n"
        f"k._BOOTSTRAP={bootstrap!r}+k._BOOTSTRAP\n"
        "keeper=OriginalNativeFDKeeper(sys.argv[2])",
    )
    path = str(tmp_path / "settled.sock")
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    owner = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", code, str(right.fileno()), path],
        pass_fds=(right.fileno(),),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    right.close()
    owner_fd, helper_fd = os.pidfd_open(owner.pid, 0), None
    try:
        left.settimeout(10)
        transport.send(left, record, LIMIT, (process.fd, group))
        with transport.receive(left, LIMIT) as (answer, fds):
            assert answer == {"TEST_ready": True} and len(fds) == 1
            helper_fd = os.dup(fds[0])
        receipt = json.loads(open(path + ".json").read())
        signal.pidfd_send_signal(owner_fd, signal.SIGKILL)
        assert owner.wait(timeout=10) == -signal.SIGKILL
        signal.pidfd_send_signal(process.fd, signal.SIGKILL)
        assert anchor.wait(timeout=10) == -signal.SIGKILL
        kwargs = dict(
            native_head=state["head"],
            snapshot_sha256="b" * 64,
            cleanup_sha256="c" * 64,
            claim_release_sha256=module.claim_digest(state, record),
        )
        if lost_ACK:
            receive = transport.receive

            @contextmanager
            def drop(*args, **kw):
                with receive(*args, **kw) as (answer, fds):
                    if "retirement" in answer:
                        raise TimeoutError("TEST consumed settled metadata ACK")
                    yield answer, fds

            with monkeypatch.context() as scope:
                scope.setattr(transport, "receive", drop)
                with pytest.raises(ValueError):  # Same existing peer-context error boundary.
                    retire.request_retirement(receipt, record, **kwargs)
            fd = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY)
            try:
                result = retire.read_result(fd, "settled.sock", receipt)[0]
            finally:
                os.close(fd)
        else:
            result, exited = retire.request_retirement(receipt, record, **kwargs)
            assert exited
        assert result["basis"] == "SettledOriginal" and all(
            result[k] is False for k in retire.FALSE_FIELDS
        )
        poll = select.poll()
        poll.register(helper_fd, select.POLLIN)
        assert poll.poll(10000)
        # Fresh explicit reader reconciles only the existing durable metadata.
        # Connection refusal is never positive helper death or GPU return.
        original = open(path + ".retired.json", "rb").read()
        assert retire.request_retirement(receipt, record, completed=result, **kwargs) == (
            result,
            False,
        )
        assert open(path + ".retired.json", "rb").read() == original
    finally:
        left.close()
        if owner.poll() is None:
            signal.pidfd_send_signal(owner_fd, signal.SIGKILL)
        owner.wait(timeout=10)
        os.close(owner_fd)
        owner.stdout.close()
        owner.stderr.close()
        if helper_fd is not None:
            poll = select.poll()
            poll.register(helper_fd, select.POLLIN)
            if not poll.poll(0):
                signal.pidfd_send_signal(helper_fd, signal.SIGKILL)  # Own CPU TEST only.
            assert poll.poll(10000)
            os.close(helper_fd)
