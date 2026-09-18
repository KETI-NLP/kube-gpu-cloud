"""Recovery tool cannot create workloads or switch incident journals."""

import json
import sqlite3
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent.journal import ProtocolError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from recover_volcano_nonexecution import RecoveryAPI, inspect_journal, renew  # noqa: E402


@pytest.mark.parametrize("resource", ["jobs", "pods", "podgroups", "services", "bindings"])
def test_recovery_blocks_new_object_posts(resource):
    api = RecoveryAPI(None)
    with pytest.raises(ProtocolError, match="forbids"):
        api.request("POST", "/apis/example/" + resource, {})


@pytest.mark.parametrize(
    "change", ["none", "workload", "attempt", "extra", "deadline", "allocation", "root"]
)
def test_readonly_journal_requires_exact_expired_incident(tmp_path, change):
    here = tmp_path.resolve()
    (here / "agent").mkdir()
    path = here / "agent/journal.sqlite3"
    state = {
        "workload_id": "workload",
        "deadline_ms": 1,
        "allocations": [],
        "podgroup_uid": "root",
        "service_uid": "service",
        "ranks": [{}, {}],
    }
    if change == "deadline":
        state["deadline_ms"] = int(time.time() * 1000) + 60000
    if change == "allocation":
        state["allocations"] = [{}]
    if change == "root":
        state["podgroup_uid"] = None
    with sqlite3.connect(path) as c:
        c.execute("CREATE TABLE executions(attempt_id TEXT, state TEXT)")
        c.execute("INSERT INTO executions VALUES (?,?)", ("attempt", json.dumps(state)))
        if change == "extra":
            c.execute("INSERT INTO executions SELECT * FROM executions")
    before = path.read_bytes()
    if change == "none":
        assert inspect_journal(here, "attempt", "workload") == state
    else:
        with pytest.raises(ValueError):
            inspect_journal(
                here,
                "wrong" if change == "attempt" else "attempt",
                "wrong" if change == "workload" else "workload",
            )
    assert before == path.read_bytes()


@pytest.mark.parametrize("when", ["before", "after"])
def test_token_renewal_uid_race_never_overwrites_original(tmp_path, when):
    token = tmp_path / "agent-execution.token"
    token.write_text("original-private-test-token")
    calls = []

    def call(method, path, body=None):
        calls.append(method)
        if method == "POST":
            return {"status": {"token": "replacement-test-token", "expirationTimestamp": "later"}}
        uid = "changed" if when == "before" or len(calls) > 1 else "pinned"
        return {"metadata": {"uid": uid}}

    scope = SimpleNamespace(
        here=tmp_path,
        call=call,
        record={
            "created": [
                {
                    "kind": "ServiceAccount",
                    "name": "agent-execution",
                    "path": "/sa",
                    "uid": "pinned",
                }
            ]
        },
    )
    with pytest.raises(ValueError):
        renew(scope)
    assert token.read_text() == "original-private-test-token"
    if when == "before":
        assert calls == ["GET"]
