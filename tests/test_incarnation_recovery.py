"""Real original signed S1/outbox/SQLite recovery; TEST kernel/native authority."""

# ruff: noqa: F811
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_agent.runtime_gsp_recovery import RuntimeGSPRawRecovery
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as contract
from test_gsp_queue_incarnation import Scenario
from test_joint_history_transport import coverage as joint_coverage
from test_rm_history_s1 import (  # noqa: F401
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    native_os,
    native_setup,
    prepared,
    raw,
    setup,
    target,
)
from test_runtime_gsp_recovery import bind, original, release  # noqa: F401


def coverage():
    return joint_coverage(contract.QUEUE_INCARNATION_MODE)


def retain(recorder):
    mode = contract.QUEUE_INCARNATION_MODE
    recorder.begin(mode, str(uuid4()), expected_head=recorder.journal.state()["head"])
    scope = recorder.dispatch_scope(mode=mode)
    recorder.ready(mode, coverage(), expected_head=recorder.journal.state()["head"])
    scenario = Scenario()
    vm = scenario.vm
    vm.scope = scope
    vm.group = scope.group_id
    vm.write(vm.STATE, windows.initial_state(scope))
    vm.put(vm.STATE + 8, 1)
    scenario.run()
    value = recorder.retain(
        mode,
        lambda: (vm.queue_projection(), coverage()),
        expected_head=recorder.journal.state()["head"],
    )
    recorder.end(
        mode,
        reason="Planned",
        resources_closed=True,
        links=coverage(),
        expected_head=recorder.journal.state()["head"],
    )
    recorder.cleanup(mode, resources_closed=True, expected_head=recorder.journal.state()["head"])
    return value


def test_original_owner_loss_key_removed_restarts_same_signed_queue_chunks_without_native_resurrection(
    original, monkeypatch
):
    s = original
    bind(s)
    value = retain(s.recorder)
    assert contract.HISTORY_MODE not in s.recorder.journal.state()["gsp_diagnostics"]
    release(s)
    descriptor = bootstrap.receipt(s.value["directory"], s.value["bootstrap_sha256"])
    Path(descriptor["key_file"]).unlink()  # Only this fresh /tmp TEST fixture key.
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("no native/actor resurrection"))
    database = Path(s.value["directory"], "boundary.sqlite3")
    before = database.read_bytes()
    saved = None
    for _ in range(2):
        recovery = RuntimeGSPRawRecovery(s.value)
        try:
            result = recovery.recover()
            assert result["retained"] == 28 and result["physical_authority"] is False
            assert recovery.recover() == result
            rows = recovery.box.c.execute(
                "SELECT raw,envelope FROM batches ORDER BY seq"
            ).fetchall()
            if saved is not None:
                assert rows == saved
            saved = rows
            import json

            assert (
                gsp_observation.prefix([json.loads(r[0]) for r in rows], recovery.box.registered)[
                    "raw"
                ]
                == value
            )
        finally:
            recovery.close()
    assert database.read_bytes() == before


def test_scope_selects_original_queue_Begin_never_relabels_legacy_or_unknown_mode(raw):
    r = raw[0]
    r.begin(contract.QUEUE_INCARNATION_MODE, str(uuid4()), expected_head=r.journal.state()["head"])
    s = r.dispatch_scope(mode=contract.QUEUE_INCARNATION_MODE)
    assert s.capture_epoch == r._entry(contract.QUEUE_INCARNATION_MODE)["begin"]["capture_epoch"]
    assert (
        s.source_uid
        == r.journal.state()["gpu_allocation_open"]["registered"]["registration"]["source_id"]
    )
    for kw in ({}, {"mode": "allocation-request"}, {"mode": "unknown"}, {"mode": True}):
        with pytest.raises(GSPRawRejected):
            r.dispatch_scope(**kw)
