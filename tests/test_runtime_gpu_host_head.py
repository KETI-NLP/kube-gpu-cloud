"""Original head policy/final OCI/bootstrap; host/kernel/GPU are TEST ports.

No actual GPU custody, physical return, central settlement or pilot acceptance.
"""

import io
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from urllib.error import HTTPError

import pytest
import test_runtime_gpu_current as gpu
import test_runtime_gpu_host_inputs as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_allocation_head import (
    AllocationHeadError,
    RuntimeAllocationHeadInputs,
    RuntimeAllocationHeadReader,
)
from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_gpu_host_inputs import (
    GPUHostInputsError,
    OriginalGPUHostNativeInputs,
)
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_evidence import canonical, digest
from test_runtime_allocation_intent import opened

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
ready = f.ready


class HeadWire:
    """Real fixed-origin AuthorityRemote JSON wire to explicit TEST backend."""

    def __init__(self, backend):
        self.backend, self.calls = backend, []

    def open(self, request, timeout):
        assert timeout == 10 and request.data is None
        self.calls.append(request.full_url)
        prefix = "http://127.0.0.1/internal/v1/allocation-authority-sessions"
        assert request.full_url.startswith(prefix)
        suffix = request.full_url[len(prefix) :].split("/")
        if suffix == [""]:
            body = self.backend.list_sessions()
        elif len(suffix) == 2:
            body = self.backend.get_session(suffix[1])
        else:
            assert len(suffix) == 4 and suffix[2] == "receipts"
            body = self.backend.get_receipt(suffix[1], int(suffix[3]))
        if body is None:
            raise HTTPError(request.full_url, 404, "TEST absent", {}, io.BytesIO())
        return io.BytesIO(canonical(body))


@pytest.fixture
def declared(ready):
    r = ready
    old = r["factory"].pop("head_reader")
    wire = HeadWire(old.remote)
    remote = AuthorityRemote("allocation", "http://127.0.0.1", "TEST-head-only", opener=wire)
    policy = RuntimeAllocationHeadInputs(
        old.box,
        remote,
        old.registration_sha256,
        old.session_id,
        old.max_age,
        old.clock,
    )
    original = r["config"]
    config = OriginalGPUHostNativeInputs(
        original.runtime,
        original.lease,
        binary=original.binary,
        binary_sha256=original.binary_sha256,
        root=original.root,
        root_pin=original.root_pin,
        manager=original.manager,
        allocation_head_inputs=policy,
    )
    r["config"] = r["factory"]["gpu_native_inputs"] = config
    r.update(policy=policy, wire=wire, original_head=old)
    return r


def test_original_policy_before_CID_final_reader_and_signed_policy_without_grants(declared):
    r, config = declared, declared["config"]
    policy, box = r["policy"], r["policy"].box
    assert r["target"].spec_sha256 == "0" * 64 and not box.status()["retained"]
    original_factory = dict(r["factory"])
    before = (box.directory / "allocation.sqlite").read_bytes()
    node, receipt, _ = f.create(r)
    head_reader = node.handler.authority.allocation_head_reader
    assert type(head_reader) is RuntimeAllocationHeadReader and head_reader is config.head_reader
    assert head_reader.target_sha256 == node.handler.native.target.sha256
    assert head_reader.box is box and head_reader.remote is policy.remote
    assert head_reader.session_id == policy.session_id and head_reader.max_age == policy.max_age
    assert head_reader.clock is policy.clock
    body = bootstrap.load(str(node.handler.authority.journal.directory), receipt)[0]
    assert body["source_policy"] == bootstrap.source_policy(head_reader)
    assert r["factory"] == original_factory and "head_reader" not in r["factory"]
    assert (box.directory / "allocation.sqlite").read_bytes() == before and not r["wire"].calls
    with pytest.raises(AllocationHeadError):
        head_reader.inspect(node.handler.native.target)
    with pytest.raises(RuntimeHandlerError):
        node.handler.invoke("create")
    assert (
        not box.status()["execution_enabled"]
        and node.handler.authority.journal.state()["sequence"] == 0
    )
    assert b"TEST-head-only" not in canonical(body)
    config.check_factory(r["target"], dict(r["factory"]))  # Same retained worker composition.
    with pytest.raises(provision.ProvisionError):
        f.create(r)  # Original claim is never reacquired through first handoff.
    assert config.head_reader is head_reader


def test_fresh_original_signed_raw_ACK_head_with_no_append_repair_or_launch(declared, monkeypatch):
    r = declared
    node, _, _ = f.create(r)
    reader = r["config"].head_reader
    raw = opened(r["s"]["prepared"])
    r["policy"].box.append(raw)
    r["policy"].box.flush(r["original_head"].remote)

    def forbidden(*_args):
        raise AssertionError("TEST head must not write, repair or rotate source")

    monkeypatch.setattr(r["policy"].box, "append", forbidden)
    monkeypatch.setattr(r["policy"].box, "flush", forbidden)
    head = reader.inspect(node.handler.native.target)
    assert head.sequence == 1 and head.session_id == r["policy"].session_id
    assert head.snapshot_sha256 == digest(raw) and len(r["wire"].calls) == 5
    r["original_head"].remote.values.clear()
    with pytest.raises(AllocationHeadError):
        reader.inspect(node.handler.native.target)  # No positive cache after API absence.
    assert r["policy"].box.status()["acknowledged"] == 1
    assert node.handler.authority.journal.state()["sequence"] == 0


@pytest.mark.parametrize("change", ["head_reader", "wrong-origin", "equal-policy"])
def test_ambiguous_or_changed_original_policy_rejected_before_native_materialization(
    declared, change
):
    r = declared
    if change == "head_reader":
        r["factory"]["head_reader"] = r["original_head"]
    elif change == "wrong-origin":
        r["factory"]["permission_remote"].transport.server = "http://localhost"
    else:
        r["config"].allocation_head_inputs = replace(r["policy"])
    with pytest.raises(provision.ProvisionError):
        f.create(r)
    assert not r["config"].attempted and not r["wire"].calls
    assert not Path(r["options"]["directory"], "initial-custody.json").exists()


@pytest.mark.parametrize("change", ["server", "kind", "http", "registration", "connection"])
def test_original_source_transport_or_connection_drift_not_adopted(declared, change):
    policy = declared["policy"]
    if change == "server":
        policy.remote.server = "http://localhost"
    elif change == "kind":
        policy.remote.kind = "release"
    elif change == "http":
        policy.remote.http = copy(policy.remote.http)
    elif change == "registration":
        policy.box.registered["registration"]["scope"]["boot_id"] = (
            "00000000-0000-0000-0000-000000000001"
        )
    else:
        original = policy.box.c
        policy.box.c = object()
    try:
        with pytest.raises(AllocationHeadError):
            policy.current()
        with pytest.raises(provision.ProvisionError):
            f.create(declared)
        assert not declared["config"].attempted
    finally:
        if change == "connection":
            policy.box.c = original


def test_same_origin_credential_rotation_and_frozen_policy(declared):
    policy = declared["policy"]
    policy.remote.token = "TEST-rotated-head-only"
    policy.current()
    with pytest.raises(FrozenInstanceError):
        policy.session_id = "00000000-0000-0000-0000-000000000001"
    f.create(declared)
    assert declared["config"].head_reader.remote is policy.remote


@pytest.mark.parametrize("change", ["metadata", "scope", "legacy"])
def test_pending_head_not_for_metadata_foreign_node_or_legacy_profile(declared, change):
    r = declared
    final = r["s"]["bundle"].target
    if change == "metadata":
        target = r["target"]
    elif change == "scope":
        target = replace(final, boot_id="00000000-0000-0000-0000-000000000001")
    else:
        target = replace(final, allocation_binding_profile="snapshot-v1")
    with pytest.raises(AllocationHeadError):
        r["policy"].for_target(target)
    assert not r["config"].attempted and not r["wire"].calls


@pytest.mark.parametrize(
    "change",
    ["session_id", "max_age", "registration_sha256", "remote", "clock", "target_sha256", "box"],
)
def test_retained_reader_policy_cannot_drift_after_first_custody(declared, change):
    r = declared
    f.create(r)
    reader = r["config"].head_reader
    setattr(reader, change, object())
    with pytest.raises((AllocationHeadError, GPUHostInputsError)):
        r["config"].current()


@pytest.mark.parametrize(
    "change", ["quarantine", "unacked", "foreign-session", "transport-IO", "host-IO"]
)
def test_head_failure_retains_native_attempt_and_does_not_create_claim_or_retry(
    declared, monkeypatch, change
):
    r, box = declared, declared["policy"].box
    if change == "quarantine":
        with box.c:
            box.c.execute("INSERT INTO quarantine VALUES ('TEST retained quarantine')")
    elif change in {"unacked", "foreign-session"}:
        prepared = r["s"]["prepared"]
        if change == "foreign-session":
            opened(prepared[:4] + ("00000000-0000-0000-0000-000000000001",) + prepared[5:])
        else:
            first = opened(prepared)  # Existing helper appends AND ACKs this first row.
            box.append(first | {"sequence": 2, "previous_hash": digest(first)})
    else:
        validate = box.validate

        def changed():
            validate()
            if change == "transport-IO":
                r["policy"].remote.server = "http://localhost"
            else:
                r["s"]["flags"]["live"] = False

        monkeypatch.setattr(box, "validate", changed)
    with pytest.raises(provision.ProvisionError):
        f.create(r)
    config = r["config"]
    assert config.attempted and config.reader is not None
    assert not Path(r["options"]["directory"], "initial-custody.json").exists()
    retained = config.reader, config.head_reader
    with pytest.raises(provision.ProvisionError):
        f.create(r)
    assert retained == (config.reader, config.head_reader)


def test_two_first_attempts_keep_one_head_and_original_bootstrap(declared):
    def attempt():
        try:
            return f.create(declared)
        except provision.ProvisionError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))
    assert sum(r is not None for r in results) == 1
    assert len(declared["s"]["nodes"]) == 1 and not declared["wire"].calls
    assert declared["s"]["nodes"][0].handler.head_reader is declared["config"].head_reader


def test_claim_reply_loss_keeps_exact_original_head_and_bytes(declared, monkeypatch):
    r = declared
    claim = provision.claim_custody

    def lost(*args, **kwargs):
        claim(*args, **kwargs)
        raise OSError("TEST original claim reply lost")

    monkeypatch.setattr(provision, "claim_custody", lost)
    with pytest.raises(provision.ProvisionError):
        f.create(r)
    reader = r["config"].head_reader
    retained = Path(r["options"]["directory"], "initial-custody.json").read_bytes()
    with pytest.raises(provision.ProvisionError):
        f.create(r)
    assert r["config"].head_reader is reader
    assert Path(r["options"]["directory"], "initial-custody.json").read_bytes() == retained


@pytest.mark.parametrize("change", [None, "session_id", "registration_sha256", "max_age"])
def test_same_signed_metadata_restore_keeps_original_head_policy_not_first_handoff(
    declared, change
):
    r = declared
    node, receipt, shim = f.create(r)
    gpu.install(r["s"], node)  # Explicit TEST kernel/systemd ports, not actual GPU evidence.
    config, h = r["config"], node.handler
    history = h.authority.journal.bundle()
    directory = str(h.authority.journal.directory)
    h.authority.close()
    head = config.head_reader
    candidate_head = copy(head)
    if change == "max_age":
        candidate_head.max_age *= 2
    elif change is not None:
        setattr(
            candidate_head,
            change,
            "0" * 64 if change == "registration_sha256" else "00000000-0000-0000-0000-000000000001",
        )
    reader = InstalledGPUCurrent(
        config.installation, config.runtime, config.lease, original_shim=shim
    )
    try:
        kwargs = dict(
            current_reader=reader,
            head_reader=head if change is None else candidate_head,
            permission_remote=r["factory"]["permission_remote"],
            clock=r["factory"]["clock"],
        )
        if change is None:
            with bootstrap.restore(directory, receipt, **kwargs) as restored:
                assert restored.head_reader is head
                assert restored.authority.journal.bundle() == history
                assert bootstrap.retain(restored, key_file=r["factory"]["key_file"]) == receipt
                assert not r["wire"].calls
        else:
            with pytest.raises(bootstrap.RuntimeBootstrapError):
                bootstrap.restore(directory, receipt, **kwargs)
        assert config.head_reader is head and config.attempted
    finally:
        reader.close()
