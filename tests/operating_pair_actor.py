"""Selected only by the integrated TEST: one original native owner per process.

GPU/root/systemd/BPF are existing explicit TEST ports. All central permissions,
source registration, raw/head/ACK, original S1 retention and settlement receipts
use the REAL local HTTP API. No database access or fabricated central response.
"""

import hashlib
import json
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime
from multiprocessing.connection import Client
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_allocation_head as head_fixture
import test_runtime_allocation_intent as intent_fixture
import test_runtime_gpu_operational_fact as native
import test_runtime_handler as handler_fixture
import test_runtime_image_native as image_fixture
import test_runtime_program as program_fixture
import test_scoped_runc as runc_fixture
import test_systemd_deadline as deadline_fixture
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_agent.runtime_gpu_allocation import GPUAllocationError
from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
)
from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource
from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence import runtime_gpu_operating_policy as policy
from gpu_platform_evidence.operational_release import RECEIPTS
from test_runtime_allocation_source import record

elf = native.elf
native_setup = native.native_setup
native_os = native.native_os
handler_setup = native.handler_setup
gpu_setup = native.gpu_setup
image_native = native.image_native
inputs = native.inputs
setup = native.setup
operating = native.operating


@pytest.fixture
def scenario():
    import os

    path = Path(os.environ["GPU_PLATFORM_TEST_OPERATING_ACTOR"])
    assert path.stat().st_uid == os.getuid() and path.stat().st_mode & 0o077 == 0
    value = json.loads(path.read_bytes())
    assert value["TEST_only"] is True and value["url"].startswith("http://127.0.0.1:")
    # Both real child processes must use the parent's exact current source OR
    # exact installed product, never an accidental development-source bridge.
    from test_operating_pair_integration import product_imports

    assert product_imports() == value["product_imports"]
    return value


@pytest.fixture
def target(tmp_path, scenario, monkeypatch):
    group, draft = deepcopy(scenario["group"]), deepcopy(scenario["draft"])
    for key in ("deadline", "start_before"):
        group[key] = datetime.fromisoformat(group[key])
    # Fresh TEST OS preparation must use the admitted group's real time window,
    # not the unrelated unit fixtures' fixed historical NOW. No retained raw is changed.
    now = datetime.now(UTC)
    for module in (head_fixture, intent_fixture, handler_fixture, runc_fixture, deadline_fixture):
        monkeypatch.setattr(module, "NOW", now)
    monkeypatch.setattr(program_fixture, "intent", lambda: (deepcopy(group), deepcopy(draft)))
    archive = image_fixture.make_archive

    def same_archive(*args, **kwargs):
        result = archive(*args, **kwargs)
        reference = draft["spec"]["images"][0]["reference"]
        assert result[1].split("@")[1] == reference.split("@")[1]
        return result[:1] + (reference,) + result[2:]

    monkeypatch.setattr(image_fixture, "make_archive", same_archive)
    t = image_fixture.target.__wrapped__(tmp_path)
    assert t.binding.revision_sha256 == group["binding"]["user_runtime"]["revision_sha256"]
    return replace(
        t,
        rank=scenario["rank"],
        allocation_id=str(uuid4()),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        pod_uid=scenario["pod_uid"],
        container_id=scenario["container_id"],
    )


@pytest.fixture
def head(target, tmp_path, scenario, monkeypatch):
    registered = head_fixture.source_registration

    def distinct(*args, **kwargs):
        key, value = registered(*args, **kwargs)
        value["registration"]["principal"] += "-rank-" + str(scenario["rank"])
        return key, value

    monkeypatch.setattr(head_fixture, "source_registration", distinct)
    yield from head_fixture.setup.__wrapped__(target, tmp_path)


def register(scenario, kind, registered, token):
    return AuthorityRemote(kind, scenario["url"], scenario["operator"]).register_source(
        dict(
            project_id=scenario["project_id"],
            registration=registered,
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            reason="TEST original pair source",
        ),
        0,
        f"original-pair-{kind}-{scenario['rank']}",
    )


@pytest.fixture
def prepared(inputs, tmp_path, native_os, scenario, monkeypatch):
    gen = native.prepared.__wrapped__(inputs, tmp_path, native_os, monkeypatch)
    value = next(gen)
    factory, box = value[1], value[2]
    token = "TEST-allocation-" + uuid4().hex
    register(scenario, "allocation", box.registered, token)
    factory["head_reader"].remote = AuthorityRemote("allocation", scenario["url"], token)
    factory["head_reader"].clock = lambda: datetime.now(UTC)
    factory["clock"] = lambda: datetime.now(UTC)
    factory["permission_remote"] = RuntimePermissionRemote(
        AuthorityRemote("allocation", scenario["url"], scenario["operator"])
    )
    try:
        yield value
    finally:
        with pytest.raises(StopIteration):
            next(gen)


@pytest.fixture
def selected_source(setup, tmp_path, scenario):
    registered = deepcopy(setup[0][2].registered)
    key, public = generate()
    registered["registration"].update(
        source_id=str(uuid4()),
        epoch=str(uuid4()),
        public_key=public,
        principal="TEST-operating-rank-" + str(scenario["rank"]),
        capabilities=["operational_release"],
        profile="operational-release-v1",
    )
    token = "TEST-release-" + uuid4().hex
    register(scenario, "release", registered, token)
    directory = tmp_path / "operating-source"
    box = ReleaseOutbox(directory, registered, key, threadsafe=True)
    box.close()
    private = tmp_path / "operating-private"
    private.mkdir(mode=0o700)
    value = record(directory, registered, key, str(uuid4()), private)
    value["profile"] = "gpu-platform-runtime-release-source/v1"
    del value["session_id"], value["max_age_us"]
    value["transport"]["server"] = scenario["url"]
    Path(value["transport"]["token_file"]).write_text(token)
    source = RuntimeReleaseSource(value, threadsafe=True)
    try:
        # Existing native TEST setup only consumes these source/session fields.
        yield source, str(uuid4()), [], [], value, None
    finally:
        source.close()


def metadata(o):
    a = o.node.handler.authority
    state, bundle = a.journal.state(), a.journal.bundle()
    end = next(i + 1 for i, r in enumerate(bundle["records"]) if r["body"]["kind"] == policy.KIND)
    prefix = {**bundle, "records": bundle["records"][:end]}
    ref = a.current_reader.ref
    result = dict(
        rank=o.issuer.target.rank,
        reference=ref,
        allocation=state["allocation_snapshots"][-1]["snapshot"]["allocation"],
        claimed=bool(o.setup[3].gpu_claims),
        allocation_source=o.issuer.reader.box.registered,
        allocation_session=o.issuer.reader.session_id,
        release_source=o.source.box.registered,
    )
    if state.get("gpu_operational_facts"):
        row = state["gpu_operational_facts"][-1]
        result["release_rank"] = dict(
            **{k: result["allocation"][k] for k in ("rank", "node_uid", "pod_uid", "container_id")},
            **{
                k: row["fact"]["evidence"][k]
                for k in (
                    "released_at",
                    "checked_at",
                    "execution_ended",
                    "future_launch_fenced",
                    "device_ownership_released",
                    *RECEIPTS,
                )
            },
            journal_epoch=row["fact"]["session_id"],
            journal_sequence=row["fact"]["sequence"],
            journal_sha256=digest(row["fact"]),
            target_sha256=ref["target_sha256"],
            operating_policy_sha256=digest(state["gpu_operating_policy"]),
            pin_sha256=digest(dict(reference=ref, journal=prefix)),
            operating_journal_sha256=digest(bundle),
        )
    return result


def test_actor(scenario, operating, monkeypatch):
    o = operating
    a = o.node.handler.authority
    central = a.current_reader
    installed = a.gpu_installation_reader
    # Recompose the original TEST OS/native port, not an obsolete outer central
    # wrapper: it correctly refuses to run once replaced as authority.current_reader.
    base = central.original_reader
    monkeypatch.setattr(InstalledGPUCurrent, "__call__", lambda self, t, op: base(t, op))
    a.current_reader = installed
    OriginalNativeCurrentReader(a, o.node.handler.native, clock=o.node.handler.clock)
    actual = CentralRuntimePermissions(
        a, o.issuer.target, central.remote, "a" * 64, program=o.node.handler.native.gpu_spec.program
    )
    assert actual.ref == central.ref  # Never replace the original prospective reference.
    o.node.flush_allocation()
    producer = None
    with Client(scenario["socket"], family="AF_UNIX", authkey=b"TEST-only-operating-pair") as wire:
        wire.send(dict(ok=True, metadata=metadata(o)))
        while True:
            command = wire.recv()
            op = command["operation"]
            if op == "quit":
                Path(scenario["final_journal"]).write_bytes(canonical(a.journal.bundle()))
                wire.send(dict(ok=True))
                return
            try:
                if op == "close":
                    o.issuer.close_operational_allocation()
                    o.node.flush_allocation()
                elif op in {"return", "return-loss"}:
                    if producer is None:
                        producer = native.producer(o)
                        producer.observe()
                    producer.source.flush()
                    if op == "return-loss":
                        old = actual.remote.retain_operating

                        def lost(*args, _old=old, **kwargs):
                            _old(*args, **kwargs)
                            raise OSError("TEST response lost after real central commit")

                        with monkeypatch.context() as m:
                            m.setattr(actual.remote, "retain_operating", lost)
                            with pytest.raises(ValueError):
                                producer.retain_review()
                    else:
                        producer.retain_review()
                    Path(scenario["return_journal"]).write_bytes(canonical(a.journal.bundle()))
                elif op == "claim":
                    if command.get("lose_result"):
                        append, fired = a.journal.append, []

                        def lost_result(kind, *args, _append=append, _fired=fired):
                            result = _append(kind, *args)
                            if kind == "GPUClaimReleaseResult" and not _fired:
                                _fired.append(True)
                                raise OSError("TEST committed result reply lost")
                            return result

                        with monkeypatch.context() as m:
                            m.setattr(a.journal, "append", lost_result)
                            with pytest.raises(GPUAllocationError):
                                o.issuer.release_claim(command["settlement_id"])
                        assert fired
                    result = o.issuer.release_claim(command["settlement_id"])
                    assert result["claim_release_recorded"] and not o.setup[3].gpu_claims
                elif op == "claim-rejected":
                    before = dict(o.setup[3].gpu_claims)
                    with pytest.raises(GPUAllocationError):
                        o.issuer.release_claim(command["settlement_id"])
                    assert o.setup[3].gpu_claims == before
                else:
                    raise AssertionError("Unknown TEST actor operation")
                wire.send(dict(ok=True, metadata=metadata(o)))
            except Exception as error:
                wire.send(dict(ok=False, error=type(error).__name__ + ":" + str(error)))
                raise
