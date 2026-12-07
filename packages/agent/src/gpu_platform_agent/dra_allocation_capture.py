"""Append one authenticated allocator transition and its driver proof to the node's outbox."""

import argparse
from datetime import UTC, datetime
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import ZERO, snapshot
from gpu_platform_evidence.dra_allocator_transition import confirmed_transition, writer_transition
from gpu_platform_evidence.dra_claim import same_opening
from gpu_platform_evidence.node_observation import public_key, shape

from gpu_platform_agent.allocation_outbox import AllocationOutbox, decode
from gpu_platform_agent.authority_relay import read_registration
from gpu_platform_agent.dra_checkpoint_capture import capture, read_input
from gpu_platform_agent.node_journal import private_read, write_new
from gpu_platform_agent.runtime_bootstrap import key_at
from gpu_platform_agent.strict_json import decode_json


def append_transition(box, context, event, before, authority, proof, identity, *, closed):
    """The source receives the approved allocation context and records from its trusted sink."""
    shape(context, "serving_scope allocation")
    if context["serving_scope"] != box.registered["serving_scope"]:
        raise ValueError("DRAServingScopeChanged")
    if public_key(box.private_key) != box.registered["registration"]["public_key"]:
        raise ValueError("DRAAllocationSignerChanged")
    allocation = context["allocation"]
    shape(
        allocation,
        "rank allocation_id generation group_id attempt_id node_uid boot_id "
        "pod_uid container_id device_uuids gpu cpu memory",
    )
    verifier = confirmed_transition
    if "writer_public_key" in authority:
        if any(authority[k] != context["serving_scope"][k] for k in ("deployment_id", "scope_id")):
            raise ValueError("DRAWriterServingScopeChanged")
        verifier = writer_transition
    transition = verifier(
        event, before, authority, proof, identity, box.registered["dra_public_key"], closed=closed
    )
    claim = identity["claimUID"]
    stamp = transition["acknowledged_at"]
    if stamp.endswith("Z"):
        stamp = stamp[:-1] + "+00:00"
    opening = None
    if closed:
        row = box.c.execute(
            "SELECT raw FROM snapshots WHERE session=? AND seq=1", (claim,)
        ).fetchone()
        if row is None:
            raise ValueError("MissingDRAAllocationOpening")
        opening = decode(row[0])
    value = dict(
        schema="allocation-authority-snapshot-v1",
        session_id=claim,
        sequence=2 if closed else 1,
        previous_hash=digest(opening) if closed else ZERO,
        observed_at=datetime.now(UTC).isoformat(),
        allocation=dict(
            allocation,
            started_at=opening["allocation"]["started_at"] if opening is not None else stamp,
            ended_at=stamp if closed else None,
        ),
        dra=proof,
        accounting_eligible=False,
        release_verified=False,
        execution_enabled=False,
    )
    snapshot(value, box.registered)
    if closed and not same_opening(opening, value):
        raise ValueError("DRAOriginalOpeningChanged")
    # Publish the immutable inputs before advancing the outbox. A retry after either commit
    # recovers the first observation time, including when two collectors raced to publish it.
    path = box.directory / f"{claim}.{value['sequence']}.allocator.json"
    record = dict(
        event=event,
        before=before,
        authority=authority,
        transition=transition,
        snapshot=value,
        registration_digest=digest(box.registered),
    )
    try:
        write_new(path, canonical(record))
    except FileExistsError:
        original = decode_json(
            private_read(path, 12 * 1024 * 1024), "retained allocator transition"
        )
        value["observed_at"] = original["snapshot"]["observed_at"]
        if record != original:
            raise ValueError("RetainedDRAAllocatorRecordChanged") from None
    box.append(value)
    return dict(session_id=claim, sequence=value["sequence"], snapshot_hash=digest(value))


def source_outbox(directory, registered, key_path, *, initialize=False):
    key = key_at(str(key_path))
    if public_key(key) != registered["registration"]["public_key"]:
        raise ValueError("DRAAllocationSignerChanged")
    return AllocationOutbox(directory, registered, key, create=initialize)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepared", "unprepared"))
    for name in (
        "directory",
        "driver-originals",
        "context",
        "identity",
        "registration",
        "key-file",
        "previous-claim",
        "allocator-authority",
    ):
        parser.add_argument("--" + name, type=Path, required=True)
    allocator = parser.add_mutually_exclusive_group(required=True)
    allocator.add_argument("--allocator-audit-event", type=Path)
    allocator.add_argument("--writer-receipt", type=Path)
    args = parser.parse_args()
    registered = read_registration(args.registration)
    identity = read_input(args.identity, 4096)
    proof = capture(args.driver_originals, identity, registered["dra_public_key"], args.phase)
    box = source_outbox(args.directory, registered, args.key_file)
    try:
        result = append_transition(
            box,
            read_input(args.context, 8192),
            read_input(args.allocator_audit_event or args.writer_receipt, 8 * 1024 * 1024),
            read_input(args.previous_claim, 2 * 1024 * 1024),
            read_input(args.allocator_authority, 4096),
            proof,
            identity,
            closed=args.phase == "unprepared",
        )
        print(canonical(result).decode())
    finally:
        box.close()


if __name__ == "__main__":
    main()
