"""Offline fixture journal commands. No runtime provider or production enable switch."""

import argparse
import json
import sqlite3
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from gpu_platform_evidence import boundary_events as contract
from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import require, shape

from gpu_platform_agent.boundary_journal import BoundaryJournal
from gpu_platform_agent.node_journal import private_read, write_new


def read(path):
    return json.loads(private_read(path, contract.MAX_BYTES))


class FixtureSource:
    def __init__(self, value):
        shape(value, "profile scope receipts")
        require(value["profile"] == contract.PROFILE and type(value["receipts"]) is dict)
        contract.scope(value["scope"])
        self.scope, self.receipts = value["scope"], value["receipts"]

    def apply(self, intent):
        return self.lookup(intent)

    def lookup(self, intent):
        return self.receipts.get(intent["operation_id"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=[
            "init",
            "request",
            "drive-fixture",
            "abandon",
            "gap",
            "revoke-source",
            "show",
            "export",
            "verify",
        ],
    )
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--key", type=Path)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--operation-id")
    parser.add_argument("--public-key")
    parser.add_argument("--expected-head")
    args = parser.parse_args(argv)
    try:
        binding = read(args.scope)
        if args.command == "verify":
            require(args.input and args.public_key and args.expected_head)
            state = contract.replay(read(args.input), binding, args.public_key, args.expected_head)
        else:
            require(args.directory and args.key)
            key = private_read(args.key, 128).decode().strip()
            with BoundaryJournal(
                args.directory, binding, key, create=args.command == "init"
            ) as journal:
                if args.command == "request":
                    require(args.input)
                    journal.request(read(args.input))
                elif args.command == "drive-fixture":
                    require(args.input and args.operation_id)
                    journal.drive(args.operation_id, FixtureSource(read(args.input)))
                elif args.command == "abandon":
                    require(args.operation_id)
                    journal.append("Abandon", args.operation_id)
                elif args.command in {"gap", "revoke-source"}:
                    journal.append(
                        "Gap" if args.command == "gap" else "SourceRevoked",
                        payload="OperatorDeclared",
                    )
                state = journal.state()
                if args.command == "export":
                    require(args.output)
                    write_new(args.output, canonical(journal.bundle()))
        summary = {
            key: value for key, value in state.items() if key not in {"operations", "allocations"}
        }
        summary["allocations"] = {
            key: value["state"] for key, value in state["allocations"].items()
        }
        print(canonical(summary).decode())
        return 0
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error, InvalidSignature):
        print('{"error":"BoundaryFixtureRejected"}')
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
