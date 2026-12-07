import hashlib
import json
from pathlib import Path
from runpy import run_path

import pytest

review = run_path(str(Path(__file__).resolve().parents[1] / "deploy/runtime-exit-review/review.py"))
digest = review["digest"]
verify = review["verify"]


@pytest.fixture
def original_pair(tmp_path):
    receipts = {}
    footers = {}
    for uid in ("first", "second"):
        target = {"boot_id": f"boot-{uid}", "node_uid": uid}
        attempt = f"attempt-{uid}"
        journal = {"attempt_id": attempt, "host_bootstrap": {"target": target}}
        header = {"header_sha256": "f" * 64, "event_head": "0" * 64}
        originals = {"bootstrap_journal": header, "startup": {"journal": journal}}
        receipt = {**header, "attempt_id": attempt, "boot_id": target["boot_id"]}
        receipts[uid] = {**receipt, "originals_sha256": digest(originals)}
        report = {
            "originals": originals,
            "event": "NativeExecutionBootstrapRetained",
            "prepared_before_reserve": True,
            "originals_sha256": digest(originals),
        }
        footer = {
            "attempt_id": attempt,
            "boot_id": target["boot_id"],
            "event": "RuntimeHostRelayTerminal",
            "exit_code": 0,
        }
        footers[uid] = footer
        (tmp_path / f"s1-{uid}.json").write_text(json.dumps(report) + "\n")
        (tmp_path / f"preparation-terminal-{uid}.json").write_text(json.dumps(footer))
    return receipts, digest(footers)


def test_retained_wire_and_close_commitment(tmp_path, original_pair):
    result = verify(tmp_path, *original_pair)
    assert result == verify(tmp_path, *original_pair)
    assert result["s1_wire_sha256"] == {
        uid: hashlib.sha256((tmp_path / f"s1-{uid}.json").read_bytes()).hexdigest()
        for uid in original_pair[0]
    }
    assert result["physical_return_verified"] is False


@pytest.mark.parametrize(
    "change",
    ["cross-node", "wrong-boot", "boolean-exit", "changed-footer", "truncated", "oversize"],
)
def test_rejects_mismatched_originals(tmp_path, original_pair, change):
    path = tmp_path / "preparation-terminal-first.json"
    footer = json.loads(path.read_bytes())
    if change == "cross-node":
        (tmp_path / "s1-first.json").write_bytes((tmp_path / "s1-second.json").read_bytes())
    elif change == "truncated":
        path.write_bytes(b"{")
    elif change == "oversize":
        path.write_bytes(b" " * 4096 + b"{}")
    else:
        updates = {
            "wrong-boot": {"boot_id": "other"},
            "boolean-exit": {"exit_code": False},
            "changed-footer": {"extra": True},
        }
        path.write_text(json.dumps({**footer, **updates[change]}))
    with pytest.raises(ValueError):
        verify(tmp_path, *original_pair)
