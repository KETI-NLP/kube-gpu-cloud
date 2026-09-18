"""Synthetic authority durability and trust boundaries; never contact a GPU source."""

import copy
import itertools
import json
import os
import sqlite3
import subprocess
import sys
from uuid import uuid4

import pytest
from cryptography.exceptions import InvalidSignature
from gpu_platform_agent.boundary_journal import BoundaryJournal
from gpu_platform_agent.node_journal import write_new
from gpu_platform_evidence import boundary_events as c
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence.node_observation import public_key


@pytest.fixture
def setup(tmp_path):
    keys = [generate()[0] for _ in range(3)]
    binding = {
        "profile": c.PROFILE,
        **{
            k: str(uuid4())
            for k in ("source_id", "source_epoch", "cluster_uid", "node_uid", "boot_id")
        },
        "authority_binding": "a" * 64,
        "provider_public_key": public_key(keys[1]),
        "witness_public_key": public_key(keys[2]),
        "devices": ["GPU-" + str(uuid4()), "GPU-" + str(uuid4())],
    }
    request = {
        "operation_id": str(uuid4()),
        "action": "Open",
        "scope_hash": digest(binding),
        "allocation": {
            **{k: str(uuid4()) for k in ("allocation_id", "group_id", "attempt_id", "pod_uid")},
            "rank": 0,
            "container_id": "containerd://" + "a" * 64,
            "generation": 0,
            "device_uuid": binding["devices"][0],
        },
    }
    return tmp_path, keys, binding, request


def response(keys, request, seq, *, event=None, mono=None):
    body = {
        "intent_hash": digest(request),
        "source_sequence": seq,
        "event_time_ns": event or seq * 1000,
        "monotonic_ns": mono or seq * 100,
        "clock": "synthetic",
        "outcome": "Granted" if request["action"] == "Open" else "Revoked",
        "witness_hash": None,
    }
    witness = None
    if request["action"] == "Revoke":
        witness = c.signed(
            keys[2],
            c.FENCE,
            {
                k: body[k]
                for k in ("intent_hash", "source_sequence", "event_time_ns", "monotonic_ns")
            }
            | {"result": "SyntheticFenced"},
        )
        body["witness_hash"] = digest(witness)
    return {"effect": c.signed(keys[1], c.EFFECT, body), "witness": witness}


class Source:
    def __init__(self, scope, reply=None, failure=None):
        self.scope, self.reply, self.failure = scope, reply, failure
        self.calls = []

    def apply(self, request):
        self.calls.append("apply")
        if self.failure:
            raise self.failure
        return self.reply

    def lookup(self, request):
        self.calls.append("lookup")
        return self.reply


def state(journal, request):
    return journal.state()["allocations"][request["allocation"]["allocation_id"]]["state"]


def revoke(request):
    return {**request, "operation_id": str(uuid4()), "action": "Revoke"}


def other(request, device=None):
    return {
        **request,
        "operation_id": str(uuid4()),
        "allocation": {
            **request["allocation"],
            "allocation_id": str(uuid4()),
            "device_uuid": device or request["allocation"]["device_uuid"],
        },
    }


def test_roundtrip_ordered_idempotent_and_local_reuse(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        before = j.state()
        assert j.request(request) == before
        source = Source(binding, response(keys, request, 1))
        j.drive(request["operation_id"], source)
        assert source.calls == ["apply"] and state(j, request) == "Open"
        before = j.state()
        assert j.drive(request["operation_id"], source) == before
        assert j.accept(request["operation_id"], source.reply) == before
        stop = revoke(request)
        j.request(stop)
        j.drive(stop["operation_id"], Source(binding, response(keys, stop, 2)))
        assert state(j, request) == "Closed"
        j.request(other(request))
        bundle, head = j.bundle(), j.state()["head"]
        assert all(
            j.state()[key] is False
            for key in ("execution_enabled", "accounting_eligible", "release_verified")
        )
    with BoundaryJournal(path / "journal", binding, keys[0]) as j:
        assert j.bundle() == bundle
        assert c.replay(bundle, binding, public_key(keys[0]), head) == j.state()


@pytest.mark.parametrize("failure", [None, TimeoutError(), OSError()])
def test_lost_response_reopen_lookup_only(setup, failure):
    path, keys, binding, request = setup
    first = Source(binding, failure=failure)
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        j.drive(request["operation_id"], first)
        assert state(j, request) == "Unknown"
        with pytest.raises(ValueError):
            j.request(other(request))
        with pytest.raises(ValueError):
            j.append("Abandon", request["operation_id"])
    later = Source(binding, response(keys, request, 1))
    with BoundaryJournal(path / "journal", binding, keys[0]) as j:
        j.drive(request["operation_id"], later)
        assert state(j, request) == "Open"
    assert first.calls == ["apply"] and later.calls == ["lookup"]


def test_out_of_order_close_waits_for_open_and_contiguous_source(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        j.drive(request["operation_id"], Source(binding))
        stop = revoke(request)
        j.request(stop)
        j.drive(stop["operation_id"], Source(binding, response(keys, stop, 2)))
        assert state(j, request) == "Unknown" and j.state()["source_gap_count"] == 1
        with pytest.raises(ValueError):
            j.request(other(request, binding["devices"][1]))
        j.drive(request["operation_id"], Source(binding, response(keys, request, 1)))
        assert state(j, request) == "Closed" and j.state()["source_gap_count"] == 0


def test_gap_across_allocations_unblocks_on_late_receipt(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        second = other(request, binding["devices"][1])
        for item in (request, second):
            j.request(item)
            j.drive(item["operation_id"], Source(binding))
        j.accept(second["operation_id"], response(keys, second, 2))
        assert state(j, second) == "Unknown"
        j.accept(request["operation_id"], response(keys, request, 1))
        assert state(j, second) == state(j, request) == "Open"


@pytest.mark.parametrize("kind", ["Gap", "SourceRevoked"])
def test_sticky_taint_prevents_new_effect_and_release(setup, kind):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        j.drive(request["operation_id"], Source(binding, response(keys, request, 1)))
        stop = revoke(request)
        j.request(stop)
        j.drive(stop["operation_id"], Source(binding))
        j.append(kind, payload="OperatorDeclared")
        j.accept(stop["operation_id"], response(keys, stop, 2))
        assert state(j, request) == "Unknown"
        source = Source(binding)
        with pytest.raises(ValueError):
            j.drive(stop["operation_id"], source)
        assert source.calls == []
        with pytest.raises(ValueError):
            j.request(other(request))


@pytest.mark.parametrize(
    "field",
    [
        "boot_id",
        "source_epoch",
        "node_uid",
        "cluster_uid",
        "source_id",
        "provider_public_key",
        "authority_binding",
    ],
)
def test_changed_scope_taints_before_io(setup, field):
    path, keys, binding, request = setup
    changed = {**binding, field: "changed"}
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        source = Source(changed)
        assert j.drive(request["operation_id"], source)["tainted"]
        assert source.calls == []


@pytest.mark.parametrize(
    "mutation",
    [
        "intent",
        "signature",
        "domain",
        "outcome",
        "clock",
        "boolean_seq",
        "negative_time",
        "future_time",
        "extra",
        "unknown_key",
    ],
)
def test_invalid_receipt_taints_and_retains_hold(setup, mutation):
    path, keys, binding, request = setup
    reply = response(keys, request, 1)
    body = reply["effect"]["body"]
    if mutation == "intent":
        body["intent_hash"] = "0" * 64
    elif mutation == "outcome":
        body["outcome"] = "Revoked"
    elif mutation == "clock":
        body["clock"] = "inferred-from-mtime"
    elif mutation == "boolean_seq":
        body["source_sequence"] = True
    elif mutation == "negative_time":
        body["event_time_ns"] = -1
    elif mutation == "future_time":
        body["event_time_ns"] = 2**63 - 1
    elif mutation == "extra":
        body["extra"] = 1
    signing_key = keys[2] if mutation == "unknown_key" else keys[1]
    reply["effect"] = c.signed(signing_key, c.FENCE if mutation == "domain" else c.EFFECT, body)
    if mutation == "signature":
        reply["effect"]["signature"] = "0" * 128
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        result = j.drive(request["operation_id"], Source(binding, reply))
        assert result["tainted"] and state(j, request) == "Unknown"


@pytest.mark.parametrize(
    "mutation", ["missing", "provider_key", "different_intent", "different_sequence", "signature"]
)
def test_independent_fence_required(setup, mutation):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        j.drive(request["operation_id"], Source(binding, response(keys, request, 1)))
        stop = revoke(request)
        j.request(stop)
        reply = response(keys, stop, 2)
        witness = reply["witness"]["body"]
        if mutation == "different_intent":
            witness["intent_hash"] = "0" * 64
        if mutation == "different_sequence":
            witness["source_sequence"] = 3
        reply["witness"] = c.signed(
            keys[1] if mutation == "provider_key" else keys[2], c.FENCE, witness
        )
        if mutation == "missing":
            reply["witness"] = None
        if mutation == "signature":
            reply["witness"]["signature"] = "0" * 128
        reply["effect"]["body"]["witness_hash"] = digest(reply["witness"])
        reply["effect"] = c.signed(keys[1], c.EFFECT, reply["effect"]["body"])
        assert j.drive(stop["operation_id"], Source(binding, reply))["tainted"]
        assert state(j, request) == "Unknown"


@pytest.mark.parametrize(
    "seq,event,mono", [(1, 2000, 200), (2, 500, 200), (2, 2000, 50), (2, 2000, 100)]
)
def test_duplicate_source_sequence_and_clock_regression(setup, seq, event, mono):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        j.drive(request["operation_id"], Source(binding, response(keys, request, 1)))
        stop = revoke(request)
        j.request(stop)
        result = j.drive(
            stop["operation_id"], Source(binding, response(keys, stop, seq, event=event, mono=mono))
        )
        assert result["tainted"] and state(j, request) == "Unknown"


def test_open_after_close_source_sequence_rejected(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        j.drive(request["operation_id"], Source(binding))
        stop = revoke(request)
        j.request(stop)
        j.drive(stop["operation_id"], Source(binding, response(keys, stop, 1)))
        assert j.drive(request["operation_id"], Source(binding, response(keys, request, 2)))[
            "tainted"
        ]


def test_abandon_only_unissued_and_conflicting_idempotency(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        altered = copy.deepcopy(request)
        altered["allocation"]["rank"] = 1
        with pytest.raises(ValueError):
            j.request(altered)
        j.append("Abandon", request["operation_id"])
        assert state(j, request) == "Abandoned"
        with pytest.raises(ValueError):
            j.drive(request["operation_id"], Source(binding))
        j.request(other(request))


@pytest.mark.parametrize(
    "mutation",
    ["signature", "payload", "truncate", "reorder", "duplicate", "scope", "head", "domain", "flag"],
)
def test_export_tamper_and_trusted_head(setup, mutation):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        j.drive(request["operation_id"], Source(binding, response(keys, request, 1)))
        bundle, head = j.bundle(), j.state()["head"]
    if mutation == "signature":
        bundle["records"][0]["signature"] = "0" * 128
    elif mutation == "payload":
        bundle["records"][-1]["body"]["payload"]["effect"]["body"]["event_time_ns"] = 42
    elif mutation == "truncate":
        bundle["records"].pop()
    elif mutation == "reorder":
        bundle["records"].reverse()
    elif mutation == "duplicate":
        bundle["records"].append(bundle["records"][-1])
    elif mutation == "scope":
        bundle["scope"]["boot_id"] = str(uuid4())
    elif mutation == "head":
        head = "0" * 64
    else:
        body = bundle["records"][-1]["body"]
        if mutation == "flag":
            body["execution_enabled"] = True
        bundle["records"][-1] = c.signed(
            keys[0], c.EFFECT if mutation == "domain" else c.JOURNAL, body
        )
    with pytest.raises((ValueError, InvalidSignature)):
        c.replay(bundle, binding, public_key(keys[0]), head)


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM records",
        "UPDATE records SET body='{}'",
        "DELETE FROM identity",
        "UPDATE identity SET body='{}'",
    ],
)
def test_immutable_sqlite_rows(setup, sql):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        with pytest.raises(sqlite3.IntegrityError):
            j.db.execute(sql)


def test_transaction_failure_rolls_back_and_never_calls_source(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        j.db.execute(
            "CREATE TRIGGER fail BEFORE INSERT ON records BEGIN SELECT RAISE(ABORT,'disk failure'); END;"
        )
        source = Source(binding)
        with pytest.raises(sqlite3.IntegrityError):
            j.drive(request["operation_id"], source)
        assert source.calls == [] and state(j, request) == "Prepared"
        j.db.execute("DROP TRIGGER fail")
        j.drive(request["operation_id"], source)
        assert source.calls == ["apply"]


@pytest.mark.parametrize("limit", ["MAX_RECORDS", "MAX_BYTES"])
def test_spool_limit_prevents_dispatch(setup, monkeypatch, limit):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        monkeypatch.setattr(
            c, limit, 1 if limit == "MAX_RECORDS" else len(canonical(j.bundle())) + 1
        )
        source = Source(binding)
        with pytest.raises(ValueError):
            j.drive(request["operation_id"], source)
        assert source.calls == []


def test_two_writers_lock_and_permissions(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        with pytest.raises(BlockingIOError):
            BoundaryJournal(path / "journal", binding, keys[0])
    os.chmod(path / "journal", 0o755)
    with pytest.raises(ValueError):
        BoundaryJournal(path / "journal", binding, keys[0])


@pytest.mark.parametrize(
    "change",
    [
        "production",
        "same_keys",
        "journal_provider_key",
        "unknown_device",
        "bool_rank",
        "extra_scope",
    ],
)
def test_strict_scope_and_intent(setup, change):
    path, keys, binding, request = setup
    if change == "production":
        binding["profile"] = "production"
    elif change == "same_keys":
        binding["witness_public_key"] = binding["provider_public_key"]
    elif change == "journal_provider_key":
        keys[0] = keys[1]
    elif change == "unknown_device":
        request["allocation"]["device_uuid"] = "GPU-" + str(uuid4())
    elif change == "bool_rank":
        request["allocation"]["rank"] = True
    else:
        binding["extra"] = True
    with pytest.raises(ValueError):
        with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
            j.request(request)


@pytest.mark.parametrize("crash_point", ["before_effect", "after_effect", "after_receipt"])
def test_process_crash_after_dispatch_and_after_effect(setup, crash_point):
    path, keys, binding, request = setup
    config = {"path": str(path / "journal"), "key": keys[0], "scope": binding, "request": request}
    config.update(
        crash_point=crash_point, marker=str(path / "effect"), reply=response(keys, request, 1)
    )
    write_new(path / "config", canonical(config))
    # A real process exits inside apply, after checking durable dispatch. The parent
    # cannot know whether any effect occurred: both cases must reconcile by lookup.
    program = """
import json,os,sys
from gpu_platform_agent.boundary_journal import BoundaryJournal
v=json.load(open(sys.argv[1]))
class Source:
 scope=v['scope']
 def apply(self, request):
  assert j.state()['operations'][request['operation_id']]['dispatched']
  if v['crash_point']=='before_effect': os._exit(23)
  open(v['marker'],'x').write('effect')
  if v['crash_point']=='after_effect': os._exit(23)
  return v['reply']
 def lookup(self, request): raise AssertionError('unexpected lookup')
with BoundaryJournal(v['path'],v['scope'],v['key'],create=True) as j:
 j.request(v['request']);j.drive(v['request']['operation_id'],Source())
 os._exit(23)
"""
    result = subprocess.run(
        [sys.executable, "-c", program, str(path / "config")], capture_output=True
    )
    assert result.returncode == 23, result.stderr
    with BoundaryJournal(path / "journal", binding, keys[0]) as j:
        source = Source(binding, response(keys, request, 1) if (path / "effect").exists() else None)
        j.drive(request["operation_id"], source)
        assert source.calls == ([] if crash_point == "after_receipt" else ["lookup"])
        assert state(j, request) == ("Unknown" if crash_point == "before_effect" else "Open")


def test_cli_fixture_journey_and_external_trust(setup):
    path, keys, binding, request = setup
    for name, value in (
        ("scope", binding),
        ("request", request),
        (
            "fixture",
            {
                "profile": c.PROFILE,
                "scope": binding,
                "receipts": {request["operation_id"]: response(keys, request, 1)},
            },
        ),
    ):
        write_new(path / name, canonical(value))
    write_new(path / "key", keys[0].encode())
    base = [sys.executable, "-m", "gpu_platform_agent.boundary_cli"]
    shared = [
        "--scope",
        str(path / "scope"),
        "--directory",
        str(path / "journal"),
        "--key",
        str(path / "key"),
    ]

    def run(command, *args, expected=0):
        result = subprocess.run([*base, command, *shared, *args], capture_output=True, text=True)
        assert result.returncode == expected, result.stderr + result.stdout
        return json.loads(result.stdout)

    run("init")
    run("request", "--input", str(path / "request"))
    run(
        "drive-fixture", "--operation-id", request["operation_id"], "--input", str(path / "fixture")
    )
    result = run("export", "--output", str(path / "export"))
    run(
        "verify",
        "--input",
        str(path / "export"),
        "--public-key",
        public_key(keys[0]),
        "--expected-head",
        result["head"],
    )
    run("verify", "--input", str(path / "export"), "--public-key", public_key(keys[0]), expected=2)
    run("export", "--output", str(path / "export"), expected=2)
    os.chmod(path / "scope", 0o644)
    run("show", expected=2)


def test_effect_succeeds_receipt_write_fails_then_lookup(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        j.db.execute(
            "CREATE TRIGGER fail_receipt BEFORE INSERT ON records WHEN NEW.sequence=3 BEGIN SELECT RAISE(ABORT,'disk full'); END;"
        )
        source = Source(binding, response(keys, request, 1))
        with pytest.raises(sqlite3.IntegrityError):
            j.drive(request["operation_id"], source)
        assert source.calls == ["apply"] and state(j, request) == "Unknown"
        j.db.execute("DROP TRIGGER fail_receipt")
    with BoundaryJournal(path / "journal", binding, keys[0]) as j:
        j.drive(request["operation_id"], source)
        assert source.calls == ["apply", "lookup"] and state(j, request) == "Open"


def test_raw_spool_and_oversized_invalid_receipt(setup):
    path, keys, binding, request = setup
    reply = {"unexpected": "x" * (c.MAX_RAW + 1)}
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        assert j.drive(request["operation_id"], Source(binding, reply))["tainted"]
        raw = j.bundle()["records"][-1]["body"]["payload"]
        assert raw == {"reason": "SourceInvalid", "raw": None, "raw_sha256": digest(reply)}


def test_local_clock_regression_blocks_dispatch(setup, monkeypatch):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        monkeypatch.setattr("gpu_platform_agent.boundary_journal.time.time_ns", lambda: 1)
        source = Source(binding)
        with pytest.raises(ValueError):
            j.drive(request["operation_id"], source)
        assert source.calls == [] and state(j, request) == "Prepared"


@pytest.mark.parametrize("target", ["directory", "db", "lock"])
def test_symlink_storage_rejected(setup, target):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True):
        pass
    selected = (
        path / "journal"
        if target == "directory"
        else path / "journal" / ("boundary.sqlite3" if target == "db" else "writer.lock")
    )
    moved = selected.with_name(selected.name + "-real")
    selected.rename(moved)
    selected.symlink_to(moved)
    with pytest.raises((ValueError, OSError)):
        BoundaryJournal(path / "journal", binding, keys[0])


def test_at_most_one_process_claims_device(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True):
        pass
    program = """
import json,sys,time
from gpu_platform_agent.boundary_journal import BoundaryJournal
v=json.load(open(sys.argv[1]))
try:
 with BoundaryJournal(v['path'],v['scope'],v['key']) as j:
  j.request(v['request']);time.sleep(.1)
except (ValueError,BlockingIOError):sys.exit(2)
"""
    processes = []
    for i in range(4):
        value = {
            "path": str(path / "journal"),
            "key": keys[0],
            "scope": binding,
            "request": other(request),
        }
        write_new(path / f"config-{i}", canonical(value))
        processes.append(
            subprocess.Popen(
                [sys.executable, "-c", program, str(path / f"config-{i}")],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        )
    for p in processes:
        p.communicate(timeout=30)
    assert sorted(p.returncode for p in processes) == [0, 2, 2, 2]
    with BoundaryJournal(path / "journal", binding, keys[0]) as j:
        assert len(j.state()["allocations"]) == 1


def test_conflicting_duplicate_receipt_quarantines_and_preserves_raw(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        j.drive(request["operation_id"], Source(binding, response(keys, request, 1)))
        conflicting = response(keys, request, 2)
        assert j.accept(request["operation_id"], conflicting)["tainted"]
        assert state(j, request) == "Unknown"
        assert j.bundle()["records"][-1]["body"]["payload"]["raw"] == conflicting


def test_cli_corrupt_database_is_bounded_error(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True):
        pass
    (path / "journal" / "boundary.sqlite3").write_bytes(b"corrupt-database")
    write_new(path / "scope", canonical(binding))
    write_new(path / "key", keys[0].encode())
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform_agent.boundary_cli",
            "show",
            "--scope",
            str(path / "scope"),
            "--key",
            str(path / "key"),
            "--directory",
            str(path / "journal"),
        ],
        text=True,
        capture_output=True,
    )
    assert result.returncode == 2 and not result.stderr
    assert json.loads(result.stdout) == {"error": "BoundaryFixtureRejected"}


@pytest.mark.parametrize("order", list(itertools.permutations(range(4))))
def test_all_receipt_orders_for_two_allocations(setup, order):
    path, keys, binding, first = setup
    second = other(first, binding["devices"][1])
    requests = [first, second, revoke(first), revoke(second)]
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        for request in requests:
            j.request(request)
            j.drive(request["operation_id"], Source(binding))
        seen = set()
        for index in order:
            request = requests[index]
            j.accept(request["operation_id"], response(keys, request, index + 1))
            seen.add(index)
            assert (state(j, first) == "Closed") == {0, 1, 2}.issubset(seen)
            assert (state(j, second) == "Closed") == (len(seen) == 4)
        j.request(other(first))
        j.request(other(second))


def test_reopen_wrong_identity_or_key_preserves_journal(setup):
    path, keys, binding, request = setup
    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        original = j.bundle()
    with pytest.raises(ValueError):
        BoundaryJournal(path / "journal", {**binding, "boot_id": str(uuid4())}, keys[0])
    with pytest.raises(ValueError):
        BoundaryJournal(path / "journal", binding, generate()[0])
    with BoundaryJournal(path / "journal", binding, keys[0]) as j:
        assert j.bundle() == original


@pytest.mark.parametrize("already_dispatched", [False, True])
def test_source_scope_changes_during_effect_or_lookup(setup, already_dispatched):
    path, keys, binding, request = setup

    class ChangingSource(Source):
        def apply(self, request):
            self.scope = {**self.scope, "boot_id": str(uuid4())}
            return super().apply(request)

        def lookup(self, request):
            self.scope = {**self.scope, "boot_id": str(uuid4())}
            return super().lookup(request)

    with BoundaryJournal(path / "journal", binding, keys[0], create=True) as j:
        j.request(request)
        if already_dispatched:
            j.append("Dispatch", request["operation_id"])
        reply = response(keys, request, 1)
        assert j.drive(request["operation_id"], ChangingSource(binding, reply))["tainted"]
        assert state(j, request) == "Unknown"
        assert j.bundle()["records"][-1]["body"]["payload"] == {
            "reason": "ScopeChanged",
            "raw": reply,
            "raw_sha256": digest(reply),
        }
