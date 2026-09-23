"""Release-fact outbox restart and response-loss recovery."""

# ruff: noqa: F811

import copy
from datetime import timedelta
from uuid import uuid4

import pytest
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_evidence import digest
from test_release_authority import allocation, release_fact, source_registration
from test_user_serving_metering import metered_user  # noqa: F401


class Remote:
    def __init__(self, registered, lose=False):
        self.registered = registered
        self.receipts = {}
        self.values = {}
        self.lose = lose

    def list_sessions(self):
        sessions = {}
        for sid, seq in self.values:
            sessions[sid] = max(sessions.get(sid, 0), seq)
        return {
            "items": [{"session_id": sid, "maximum_sequence": seq} for sid, seq in sessions.items()]
        }

    def get_session(self, sid):
        items = [(seq, item) for (item_sid, seq), item in self.values.items() if item_sid == sid]
        if not items:
            return None
        seq, item = max(items)
        r = self.registered["registration"]
        return {
            "session_id": sid,
            "source_id": r["source_id"],
            "epoch": r["epoch"],
            "current_registration": True,
            "head_sequence": seq,
            "head_hash": digest(item),
            "maximum_sequence": seq,
            "state": "Current",
        }

    def get_receipt(self, sid, seq):
        return self.receipts.get((sid, seq))

    def append_fact(self, envelope):
        body = envelope["body"]
        item = body["fact"]
        key = item["session_id"], item["sequence"]
        receipt = {
            "id": str(uuid4()),
            "source_id": body["source_id"],
            "epoch": body["epoch"],
            "session_id": key[0],
            "sequence": key[1],
            "fact_hash": body["fact_hash"],
            "envelope_hash": digest(envelope),
            "registration_revision": body["registration_revision"],
            "registration_digest": body["registration_digest"],
            "decision": "Accepted",
            "head_sequence": key[1],
            "head_hash": digest(item),
            "accounting_eligible": False,
            "release_verified": False,
            "settlement_authorized": False,
            "execution_enabled": False,
        }
        self.values[key] = copy.deepcopy(item)
        self.receipts[key] = receipt
        if self.lose:
            self.lose = False
            raise RuntimeError("response lost after durable accept")
        return receipt


def test_response_loss_lookup_before_retry_and_restart(tmp_path, metered_user):
    f = metered_user
    key, registered = source_registration(f, "physical_release", 0)
    directory = tmp_path / "release"
    directory.mkdir(mode=0o700)
    item = release_fact(f, registered, allocation(f, registered, 0))
    remote = Remote(registered, lose=True)
    box = ReleaseOutbox(directory, registered, key)
    box.append(item)
    with pytest.raises(RuntimeError, match="response lost"):
        box.flush(remote)
    box.close()
    restarted = ReleaseOutbox(directory, registered)
    result = restarted.flush(remote)
    assert result["delivered"] == result["retained"] == result["acknowledged"] == 1
    assert result["release_verified"] is result["settlement_authorized"] is False
    assert restarted.flush(remote)["delivered"] == 0
    restarted.close()


def test_local_conflict_and_remote_divergence_quarantine(tmp_path, metered_user):
    f = metered_user
    key, registered = source_registration(f, "launch_fence", 0)
    directory = tmp_path / "release"
    directory.mkdir(mode=0o700)
    first = release_fact(f, registered, allocation(f, registered, 0))
    box = ReleaseOutbox(directory, registered, key)
    box.append(first)
    second = release_fact(
        f,
        registered,
        first["allocation"],
        session=first["session_id"],
        sequence=2,
        previous=digest(first),
    )
    box.append(second)
    with pytest.raises(ValueError, match="LocalSequenceConflict"):
        changed = copy.deepcopy(second)
        changed["observed_at"] = (f["now"] + timedelta(microseconds=1)).isoformat()
        box.append(changed)
    remote = Remote(registered)
    remote.values[(first["session_id"], 3)] = copy.deepcopy(second)
    with pytest.raises(ValueError, match="RemoteSessionConflict"):
        box.flush(remote)
    assert box.status()["quarantined"] is True
    box.close()
