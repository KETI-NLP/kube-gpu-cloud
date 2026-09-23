"""Allocation outbox restart and response-loss recovery."""

import copy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_authority import ZERO
from test_allocation_authority_provider import source_registration


def value(registered, *, session=None, sequence=1, previous=ZERO):
    now = datetime.now(UTC)
    r = registered["registration"]
    return {
        "schema": "allocation-authority-snapshot-v1",
        "session_id": session or str(uuid4()),
        "sequence": sequence,
        "previous_hash": previous,
        "observed_at": now.isoformat(),
        "allocation": {
            "rank": 0,
            "allocation_id": str(uuid4()),
            "generation": 1,
            "group_id": str(uuid4()),
            "attempt_id": str(uuid4()),
            "node_uid": r["scope"]["node_uid"],
            "boot_id": r["scope"]["boot_id"],
            "pod_uid": str(uuid4()),
            "container_id": "a" * 64,
            "device_uuids": list(r["devices"]),
            "gpu": 1,
            "cpu": 250,
            "memory": 268435456,
            "started_at": (now - timedelta(seconds=1)).isoformat(),
            "ended_at": None,
        },
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }


class Remote:
    def __init__(self, registered, lose=False):
        self.registered = registered
        self.receipts = {}
        self.values = {}
        self.lose = lose

    def list_sessions(self):
        sessions = {}
        for (sid, seq), _item in self.values.items():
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

    def append_snapshot(self, envelope):
        body = envelope["body"]
        item = body["snapshot"]
        key = item["session_id"], item["sequence"]
        receipt = {
            "id": str(uuid4()),
            "source_id": body["source_id"],
            "epoch": body["epoch"],
            "session_id": key[0],
            "sequence": key[1],
            "snapshot_hash": body["snapshot_hash"],
            "envelope_hash": digest(envelope),
            "registration_revision": body["registration_revision"],
            "registration_digest": body["registration_digest"],
            "decision": "Accepted",
            "head_sequence": key[1],
            "head_hash": digest(item),
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }
        self.values[key] = copy.deepcopy(item)
        self.receipts[key] = receipt
        if self.lose:
            self.lose = False
            raise RuntimeError("response lost after durable accept")
        return receipt


def test_response_loss_lookup_before_retry_and_restart(tmp_path):
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    directory = tmp_path / "allocation"
    directory.mkdir(mode=0o700)
    item = value(registered)
    remote = Remote(registered, lose=True)
    box = AllocationOutbox(directory, registered, key)
    box.append(item)
    with pytest.raises(RuntimeError, match="response lost"):
        box.flush(remote)
    assert box.status()["acknowledged"] == 0
    box.close()
    restarted = AllocationOutbox(directory, registered)
    assert restarted.flush(remote) == {
        "delivered": 1,
        "retained": 1,
        "acknowledged": 1,
        "quarantined": False,
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }
    assert restarted.flush(remote)["delivered"] == 0
    restarted.close()


def test_local_gap_conflict_and_remote_divergence_quarantine(tmp_path):
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    directory = tmp_path / "allocation"
    directory.mkdir(mode=0o700)
    first = value(registered)
    box = AllocationOutbox(directory, registered, key)
    box.append(first)
    second = value(
        registered,
        session=first["session_id"],
        sequence=2,
        previous=digest(first),
    )
    box.append(second)
    with pytest.raises(ValueError, match="LocalSequenceConflict"):
        changed = copy.deepcopy(second)
        changed["allocation"]["allocation_id"] = str(uuid4())
        box.append(changed)
    remote = Remote(registered)
    remote.values[(first["session_id"], 3)] = copy.deepcopy(second)
    with pytest.raises(ValueError, match="RemoteSessionConflict"):
        box.flush(remote)
    assert box.status()["quarantined"] is True
    box.close()
