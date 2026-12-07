"""Retain the enrolled driver's original claim events on a persistent source volume."""

import argparse
import os
import stat
from pathlib import Path

from gpu_platform_evidence import canonical
from gpu_platform_evidence.dra_claim import checkpoint_proof, verified_proof
from gpu_platform_evidence.node_observation import uuid

from gpu_platform_agent.node_journal import private_read, write_new
from gpu_platform_agent.strict_json import decode_json


def capture(directory, identity, public_key, phase, checkpoint=None):
    """A missing checkpoint requests replay only. A terminal capture needs a retained opening."""
    if phase not in {"prepared", "unprepared"}:
        raise ValueError("UnknownDRAPhase")
    claim = identity["claimUID"]
    uuid(claim)
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("PrivateDRADirectoryRequired")
    opening_path = directory / f"{claim}.prepared.json"
    closed = phase == "unprepared"
    path = directory / f"{claim}.{phase}.json"
    pin = None
    if closed:
        opening = decode_json(private_read(opening_path, 32768), "retained DRA opening")
        _, _, pin = verified_proof(opening, identity, public_key, closed=False)
    if checkpoint is not None:
        proof = checkpoint_proof(checkpoint, identity, public_key, prepared_signature_sha=pin)
        try:
            write_new(path, canonical(proof))
        except FileExistsError:
            pass
    retained = decode_json(private_read(path, 32768), "retained DRA proof")
    _, _, retained_pin = verified_proof(retained, identity, public_key, closed=closed)
    if (closed and retained_pin != pin) or (checkpoint is not None and retained != proof):
        raise ValueError("RetainedDRAOriginalChanged")
    return retained


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepared", "unprepared"))
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--identity", required=True, type=Path)
    parser.add_argument("--public-key", required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--checkpoint", type=Path)
    inputs.add_argument("--replay", action="store_true")
    parser.add_argument(
        "--allocator-audit-event", type=Path, help="Authenticated API ResponseComplete record"
    )
    parser.add_argument(
        "--previous-claim", type=Path, help="ResourceClaim at the submitted resourceVersion"
    )
    parser.add_argument(
        "--allocator-authority", type=Path, help="Independent namespace, claim and API actor pins"
    )
    args = parser.parse_args()
    audit_inputs = (args.allocator_audit_event, args.previous_claim, args.allocator_authority)
    if any(audit_inputs) and not all(audit_inputs):
        parser.error(
            "Allocator audit capture requires the event, previous claim and authority pins together"
        )
    identity = read_input(args.identity, 4096)
    checkpoint = read_input(args.checkpoint, 16 * 1024 * 1024) if args.checkpoint else None
    result = capture(args.directory, identity, args.public_key, args.phase, checkpoint)
    if args.allocator_audit_event:
        from gpu_platform_evidence.dra_allocator_transition import confirmed_transition

        transition = confirmed_transition(
            read_input(args.allocator_audit_event, 8 * 1024 * 1024),
            read_input(args.previous_claim, 2 * 1024 * 1024),
            read_input(args.allocator_authority, 4096),
            result,
            identity,
            args.public_key,
            closed=args.phase == "unprepared",
        )
        result = {"dra": result, "claim_transition": transition}
    print(canonical(result).decode())


def read_input(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("DRAInputTooLarge")
    value = decode_json(data, "DRA capture input")
    if not isinstance(value, dict):
        raise ValueError("DRAInputObjectRequired")
    return value


if __name__ == "__main__":
    main()
