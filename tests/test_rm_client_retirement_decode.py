"""LOCAL synthetic NEW composite: no hook/producer/S1 or physical authority."""

import json
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, fields
from pathlib import Path

import pytest
from gpu_platform_agent import rm_client_retirement_decode as m
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_root_free_decode import material as parent
from test_rm_task_page_origins import tracescope


def material(scope, attempts=None, birth=None):
    original = parent(scope)
    births = [(3, 1, 1, 2, 0, 0)] if birth is None else birth
    attempts = [(3, 1, 3, 4, 0, 0, 0, 0, 0, 0, 0, 0)] if attempts is None else attempts
    events = [v for row in births for v in row[2:4] if v]
    events.extend(v for row in attempts for v in row[2:4] if v)
    head = struct.pack("<4Q", len(births), len(attempts), max(events, default=0), 0)
    return dict(
        mode=m.MODE,
        frames=(
            *original["frames"],
            head * 2,
            b"".join(struct.pack("<6I", *row) for row in births).ljust(
                m.BIRTH_LIMIT * m.BIRTH_BYTES, b"\0"
            ),
            b"".join(struct.pack("<12I", *row) for row in attempts).ljust(
                m.ATTEMPT_LIMIT * m.ATTEMPT_BYTES, b"\0"
            ),
        ),
        status=original["status"],
    )


def no_authority(value):
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)


@pytest.mark.parametrize(
    "high,disable,invalidate", [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 1)]
)
@pytest.mark.parametrize("result,status", [(0, 0), (1, 0), (0, 42), (42, 1)])
def test_each_request_flag_and_both_statuses_remain_distinct(
    high, disable, invalidate, result, status
):
    scope = tracescope()
    raw = material(scope, [(3, 1, 3, 4, high, disable, invalidate, 19, 23, status, result, 0)])
    before = deepcopy(raw)
    value = m.decode(raw, scope, current=lambda: scope)
    assert len(raw["frames"]) == 34 and tuple(map(len, raw["frames"])) == m.FRAME_SIZES
    assert sum(map(len, raw["frames"])) == 355152 and raw == before
    client, attempt = value.clients[0], value.attempts[0]
    assert attempt.birth is client.birth and client.attempts == (attempt,)
    assert client.birth.original_Root is value.original.roots[0]
    assert (attempt.high_priority_only, attempt.disable_only, attempt.invalidate_only) == (
        bool(high),
        bool(disable),
        bool(invalidate),
    )
    assert (attempt.result, attempt.parameter_status, attempt.free_state, attempt.free_flags) == (
        result,
        status,
        19,
        23,
    )
    assert attempt.full_tree_call_returned_zero is (
        not (high or disable or invalidate or result or status)
    )
    assert client.birth.original_Root.successful_consumed_response_observed
    assert (
        client.unresolved and client.birth.original_Root.unresolved
    )  # original uncertainty NOT discharged
    no_authority(client)
    no_authority(value)


@pytest.mark.parametrize("pending", ["birth", "attempt", "missing-birth", "missing-attempt"])
def test_missing_and_pending_data_is_not_zero_success_or_an_empty_end(pending):
    scope = tracescope()
    options = {
        "birth": dict(birth=[(1, 1, 1, 0, 0, 0)], attempts=[]),
        "attempt": dict(attempts=[(1, 1, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0)]),
        "missing-birth": dict(birth=[], attempts=[]),
        "missing-attempt": dict(attempts=[]),
    }[pending]
    value = m.decode(material(scope, **options), scope, current=lambda: scope)
    if pending == "missing-birth":
        assert value.unobserved_roots == value.original.roots and not value.clients
    else:
        assert value.clients[0].unresolved
        if pending == "birth":
            assert value.clients[0].birth.result is None
        if pending == "attempt":
            assert value.attempts[0].result is value.attempts[0].parameter_status is None
            assert not value.attempts[0].full_tree_call_returned_zero
    no_authority(value)


def test_two_passes_and_overlap_do_not_retire_native_references_or_hide_failed_pass():
    scope = tracescope()
    raw = material(
        scope, [(3, 1, 3, 6, 1, 0, 0, 0, 0, 42, 0, 0), (3, 1, 4, 5, 0, 0, 0, 0, 0, 0, 0, 0)]
    )
    value = m.decode(raw, scope, current=lambda: scope)
    client = value.clients[0]
    assert not client.attempts[0].full_tree_call_returned_zero
    assert client.attempts[1].full_tree_call_returned_zero
    assert "overlapping-client-free-attempts" in client.unresolved
    assert "client-free-status-nonzero" in client.unresolved
    assert client.birth.original_Root is value.original.roots[0]
    no_authority(client)


@pytest.mark.parametrize(
    "fault",
    [
        "mode",
        "size",
        "head",
        "count",
        "reserved",
        "birth-root",
        "birth-status",
        "birth-pending",
        "orphan",
        "order",
        "flag",
        "partial-status",
        "duplicate-clock",
        "trailing-birth",
        "trailing-attempt",
        "parent",
    ],
)
def test_malformed_or_unbound_rows_are_rejected_without_repair(fault):
    scope = tracescope()
    raw = material(scope)
    fs = list(map(bytearray, raw["frames"]))
    if fault == "mode":
        raw["mode"] = wire.ROOT_FREE_MODE
    elif fault == "size":
        fs[-1].pop()
    elif fault == "head":
        fs[-3][32] ^= 1
    elif fault in {"count", "reserved"}:
        for start in (0, 32):
            struct.pack_into(
                "<Q", fs[-3], start + (0 if fault == "count" else 24), 65 if fault == "count" else 1
            )
    elif fault in {"birth-root", "birth-status", "birth-pending"}:
        struct.pack_into(
            "<I",
            fs[-2],
            {"birth-root": 4, "birth-status": 16, "birth-pending": 0}[fault],
            {"birth-root": 999, "birth-status": 42, "birth-pending": 1}[fault],
        )
    elif fault in {"orphan", "order", "flag", "partial-status", "duplicate-clock"}:
        offset, value = {
            "orphan": (4, 2),
            "order": (8, 2),
            "flag": (16, 2),
            "partial-status": (0, 1),
            "duplicate-clock": (12, 3),
        }[fault]
        struct.pack_into("<I", fs[-1], offset, value)
    elif fault.startswith("trailing"):
        fs[-2 if fault.endswith("birth") else -1][-1] = 1
    else:
        fs[0][0] ^= 1
    raw["frames"] = tuple(map(bytes, fs))
    before = deepcopy(raw)
    with pytest.raises(ValueError):
        m.decode(raw, scope, current=lambda: scope)
    assert raw == before


def test_replay_is_pure_and_rechecks_current_without_adopting_an_old_graph():
    scope = tracescope()
    raw = material(scope)
    before, calls = deepcopy(raw), []

    def current():
        calls.append(None)
        return scope

    original = m.decode(raw, scope, current=current)
    count = len(calls)
    calls.clear()

    def lost():
        calls.append(None)
        return None if len(calls) == count else scope

    with pytest.raises(ValueError):
        m.decode(raw, scope, current=lost)
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: m.decode(raw, scope, current=lambda: scope), range(4)))
    assert raw == before and all(
        v.clients[0].birth.original_Root is v.original.roots[0] for v in values
    )
    assert all(v.original is not original.original for v in values)
    for value in values:
        no_authority(value)
    # No accepted S1 mode/profile, native installation, fallback or historical relabel.
    with pytest.raises(ValueError):
        wire.frame_sizes(m.MODE)


def test_cold_process_reinterprets_only_synthetic_bytes_not_source_or_native_custody():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    repo = Path(__file__).resolve().parents[1]
    paths = [str(p) for p in sorted((repo / "packages").glob("*/src"))]
    payload = dict(
        scope=asdict(scope), projection=dict(raw, frames=[f.hex() for f in raw["frames"]])
    )
    code = """
import json,sys
sys.path[:0]=json.loads(sys.argv[1])
from gpu_platform_agent.rm_dispatch_completion import Scope
from gpu_platform_agent.rm_client_retirement_decode import decode
v=json.load(sys.stdin);s=Scope(**v['scope']);p=v['projection']
p['frames']=tuple(bytes.fromhex(f)for f in p['frames'])
r=decode(p,s,current=lambda:s)
assert r.clients[0].birth.original_Root is r.original.roots[0]
assert r.attempts[0].birth is r.clients[0].birth
assert not r.product_S1_profile_integrated and not r.original_source_authenticated
assert not r.physical_authority and not r.accounting_eligible
assert not r.clients[0].native_references_retired
print(json.dumps(dict(clients=len(r.clients),attempts=len(r.attempts),authority=False)))
"""
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, json.dumps(paths)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
        timeout=30,
    )
    assert not child.stderr and json.loads(child.stdout) == dict(
        clients=1, attempts=1, authority=False
    )
    assert raw == before
