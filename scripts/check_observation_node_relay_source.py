"""Read-only source preflight for one exact relay plan; not a write permit or fence."""

import argparse
import base64
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.observation_archive import negotiate  # noqa: E402
from gpu_platform_agent.observation_remote import ObservationRemote  # noqa: E402
from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.node_observation import uuid  # noqa: E402
from gpu_platform_evidence.observation import ZERO, verify  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.prepare_observation_node_relay import PLAN, validate  # noqa: E402
from scripts.run_release_pilot_scope_operator import _unique_json  # noqa: E402

CONTRACT = "gpu-platform-node-observation-source-check/v1"


def check(condition):
    if not condition:
        raise ValueError("NodeRelaySourceCheckInvalid")


def load(directory, expected_sha256):
    return validate(
        _unique_json(read_private(Path(directory) / PLAN, maximum=1048576), "NodeRelayPlanInvalid"),
        expected_sha256,
    )


def inputs(plan):
    data = plan["objects"][0]["data"]
    return {k: base64.b64decode(v, validate=True) for k, v in data.items()}


def session(remote, target, registered):
    sid, count = target["session_id"], target["retained_batches"]
    catalog = remote.list_sessions()
    check(catalog == {"items": [{"session_id": sid, "maximum_sequence": count}]})
    # bool is numerically equal to int in Python; never accept it as a head.
    check(type(catalog["items"][0]["maximum_sequence"]) is int)
    row = remote.get_session(sid)
    check(type(row) is dict)
    r = registered["registration"]
    check(
        row.get("session_id") == sid
        and row.get("source_id") == r["source_id"]
        and row.get("epoch") == r["epoch"]
        and row.get("current_registration") is True
        and row.get("state") in {"Configured", "Observing", "Gap"}
        and all(
            type(row.get(k)) is int and row[k] == count
            for k in ("head_sequence", "maximum_sequence")
        )
        and row.get("head_hash") == target["head_hash"]
        and row.get("accounting_eligible") is False
        and row.get("execution_enabled") is False
    )
    return catalog, row


def inspect(remote, plan):
    """Only existing source GETs. No outbox constructor, SQL, ACK, POST or key access."""
    plan = validate(plan, plan["plan_sha256"])
    target = plan["target"]
    registered = _unique_json(inputs(plan)["registration.json"], "NodeRelayRegistrationInvalid")
    negotiate(remote)
    before = session(remote, target, registered)
    sid, count = target["session_id"], target["retained_batches"]
    r, previous, rows, stores = registered["registration"], ZERO, [], set()
    for seq in range(1, count + 1):
        receipt = remote.get_receipt(sid, seq)
        response = remote.get_archive(sid, seq)
        check(type(receipt) is dict and type(response) is dict)
        descriptor, bundle = response.get("descriptor"), response.get("bundle")
        check(type(descriptor) is dict and type(bundle) is dict)
        check(set(bundle) == {"schema", "registration", "raw", "envelope", "receipt"})
        check(
            bundle["schema"] == "observation-archive-v1"
            and canonical(bundle["registration"]) == canonical(registered)
            and bundle["receipt"] == receipt
        )
        raw, envelope = bundle["raw"], bundle["envelope"]
        check(verify(envelope, registered) == raw)
        check(
            raw["session_id"] == sid and raw["sequence"] == seq and raw["previous_hash"] == previous
        )
        previous = digest(raw)
        expected = {
            "source_id": r["source_id"],
            "epoch": r["epoch"],
            "registration_revision": r["revision"],
            "registration_digest": digest(registered),
            "session_id": sid,
            "sequence": seq,
            "batch_hash": previous,
            "envelope_hash": digest(envelope),
        }
        check(all(receipt.get(k) == v for k, v in expected.items()))
        uuid(receipt.get("id"))
        check(
            type(receipt.get("sequence")) is int
            and type(receipt.get("registration_revision")) is int
            and receipt.get("decision") in {"Accepted", "Gap"}
            and receipt.get("accounting_eligible") is False
            and receipt.get("execution_enabled") is False
            and descriptor.get("protocol") == "observation-archive-v1"
            and descriptor.get("session_id") == sid
            and type(descriptor.get("sequence")) is int
            and descriptor["sequence"] == seq
            and descriptor.get("receipt") == receipt
            and descriptor.get("state") == "ArchiveVerified"
            and descriptor.get("hot_present") is True
            and descriptor.get("purged_at") is None
            and descriptor.get("accounting_eligible") is False
            and descriptor.get("execution_enabled") is False
            and type(descriptor.get("object_bytes")) is int
            and descriptor["object_bytes"] == len(canonical(bundle))
            and descriptor.get("object_hash") == digest(bundle)
        )
        uuid(descriptor.get("archive_id"))
        uuid(descriptor.get("store_id"))
        stores.add(descriptor["store_id"])
        rows.append(
            {
                "sequence": seq,
                "receipt_sha256": digest(receipt),
                "object_sha256": descriptor["object_hash"],
                "archive_id": descriptor["archive_id"],
            }
        )
    check(previous == target["head_hash"] and len(stores) == 1)
    negotiate(remote)
    check(session(remote, target, registered) == before)
    return {
        "contract": CONTRACT,
        "plan_sha256": plan["plan_sha256"],
        "source_id": r["source_id"],
        "epoch": r["epoch"],
        "registration_revision": r["revision"],
        "registration_digest": digest(registered),
        "session_id": sid,
        "head_sequence": count,
        "head_hash": previous,
        "session_state": before[1]["state"],
        "source_snapshot_verified": True,
        "verified_receipts": count,
        "verified_archives": count,
        "store_id": next(iter(stores)),
        "readback_sha256": digest(rows),
        "source_get_requests": 2 * count + 6,
        "gap_is_not_continuity": True,
        "source_snapshot_is_not_write_authorization": True,
        "node_original_outbox_read_or_written": False,
        "closed_writer_scope_verified": False,
        "source_private_key_read": False,
        "submitted": 0,
        "accounting_eligible": False,
        "physical_release_verified": False,
        "execution_enabled": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--ca-file", required=True, type=Path)
    parser.add_argument("--connect-address")
    args = parser.parse_args(argv)
    try:
        plan = load(args.directory, args.plan_sha256)
        remote = ObservationRemote(
            "https://gpu-platform-api." + plan["target"]["namespace"] + ".svc.cluster.local:8443",
            inputs(plan)["source.token"].decode("ascii"),
            ca_file=args.ca_file,
            ca_sha256=plan["input_sha256"]["api-ca.pem"],
            connect_address=args.connect_address,
        )
        result = inspect(remote, plan)
        # Scope changes in a local plan during network reads are not accepted.
        check(load(args.directory, args.plan_sha256) == plan)
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception:
        print(json.dumps({"error": "NodeRelaySourceCheckFailed"}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
