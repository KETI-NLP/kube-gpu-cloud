"""Headless node observer: explicit local CRI, retained evidence, offline verification."""

import argparse
import json
import sqlite3
import time
from contextlib import nullcontext
from pathlib import Path
from types import ModuleType

from gpu_platform_evidence import generate
from gpu_platform_evidence import node_observation as runtime_contract

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.node_journal import MAX_SPOOL, NodeJournal, private_read, write_new
from gpu_platform_agent.node_runtime import CrictlReader, NodeConfig, NodeIdentity, collect
from gpu_platform_agent.strict_json import decode_json


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    keygen = sub.add_parser("keygen")
    keygen.add_argument("--key-file", type=Path, required=True)
    for command in ("init", "collect", "export"):
        cmd = sub.add_parser(command)
        cmd.add_argument("--directory", type=Path, required=True)
        cmd.add_argument("--binding", type=Path, required=True)
        cmd.add_argument("--key-file", type=Path, required=True)
        cmd.add_argument(
            "--profile", choices=["runtime", "device", "checkpoint"], default="runtime"
        )
        if command == "collect":
            cmd.add_argument("--config", type=Path, required=True)
            cmd.add_argument("--crictl", required=True)
            cmd.add_argument("--endpoint", required=True)
            cmd.add_argument("--podresources-socket")
            cmd.add_argument("--nvidia-smi")
            cmd.add_argument("--device-checkpoint")
            cmd.add_argument(
                "--watch-checkpoint",
                action="store_true",
                help="Sample on checkpoint changes and at the regular interval. "
                "Mount its containing directory to observe atomic renames.",
            )
            cmd.add_argument("--samples", type=int, default=1)
            cmd.add_argument("--interval-seconds", type=int, default=1)
        if command == "export":
            cmd.add_argument("--output", type=Path, required=True)
    verify = sub.add_parser("verify")
    verify.add_argument("--bundle", type=Path, required=True)
    verify.add_argument("--binding", type=Path, required=True)
    verify.add_argument("--trusted-public-key", required=True)
    verify.add_argument("--expected-head", required=True)
    verify.add_argument("--profile", choices=["runtime", "device", "checkpoint"], default="runtime")
    verify.add_argument("--allocation-responses", action="store_true")
    handoff = sub.add_parser(
        "verify-reassignment", help="Compare two signed GPU checkpoint bundles"
    )
    handoff.add_argument("--original", type=Path, required=True)
    handoff.add_argument("--successor", type=Path, required=True)
    handoff.add_argument(
        "--pins",
        type=Path,
        required=True,
        help="Independently trusted binding, public_key and head for each bundle",
    )
    args = parser.parse_args(argv)
    if args.command == "verify" and args.allocation_responses and args.profile != "checkpoint":
        parser.error("--allocation-responses requires --profile checkpoint")
    if args.command == "collect" and (
        not 1 <= args.samples <= 60
        or not 1 <= args.interval_seconds <= 60
        or args.samples > 1
        and args.profile != "checkpoint"
    ):
        parser.error("use 1–60 checkpoint samples and a 1–60 second interval")
    if args.command == "collect" and args.watch_checkpoint and args.profile != "checkpoint":
        parser.error("--watch-checkpoint requires --profile checkpoint")
    try:
        if args.command == "verify-reassignment":
            from gpu_platform_evidence.checkpoint_observation import verify_reassignment

            receipts = decode_json(private_read(args.pins, 32768), "Checkpoint pins")
            bundles = [
                decode_json(private_read(path, MAX_SPOOL + 1048576), "Checkpoint bundle")
                for path in (args.original, args.successor)
            ]
            print(json.dumps(verify_reassignment(bundles[0], bundles[1], receipts)))
            return
        if args.command == "keygen":
            private, public = generate()
            write_new(args.key_file, private.encode() + b"\n")
            print(json.dumps({"public_key": public}))
            return
        binding = decode_json(private_read(args.binding, 16384), "Node binding JSON")
        contract: ModuleType = runtime_contract
        if args.profile == "device":
            import gpu_platform_evidence.device_observation as device_observation

            contract = device_observation
        if args.profile == "checkpoint":
            import gpu_platform_evidence.checkpoint_observation as checkpoint_observation

            contract = checkpoint_observation
        if args.command == "verify":
            bundle = decode_json(private_read(args.bundle, MAX_SPOOL + 1048576), "Node bundle JSON")
            replay = (
                contract.verified_allocation_responses
                if args.allocation_responses
                else contract.verify_bundle
            )
            result = replay(
                bundle, binding, args.trusted_public_key, expected_head=args.expected_head
            )
        else:
            private = private_read(args.key_file, 128).decode().strip()
            with NodeJournal(
                args.directory, binding, private, create=args.command == "init", contract=contract
            ) as journal:
                if args.command == "collect":
                    config = NodeConfig(
                        decode_json(private_read(args.config, 16384), "Node config JSON")
                    )
                    identity = NodeIdentity.connect(config)
                    runtime = CrictlReader(args.crictl, args.endpoint)
                    if args.profile in {"device", "checkpoint"}:
                        from gpu_platform_agent.device_collector import collect as collect_devices
                        from gpu_platform_agent.gpu_inventory import NvidiaInventory
                        from gpu_platform_agent.podresources import PodResources

                        if not args.podresources_socket or not args.nvidia_smi:
                            parser.error(
                                "device/checkpoint profile requires --podresources-socket --nvidia-smi"
                            )
                        with PodResources(args.podresources_socket) as resources:
                            if args.profile == "checkpoint":
                                from gpu_platform_agent.checkpoint_changes import checkpoint_changes
                                from gpu_platform_agent.checkpoint_reader import CheckpointReader
                                from gpu_platform_agent.device_checkpoint_collector import (
                                    collect as collect_checkpoint,
                                )
                                from gpu_platform_agent.device_checkpoint_collector import (
                                    failed,
                                )

                                if not args.device_checkpoint:
                                    parser.error("checkpoint profile requires --device-checkpoint")
                                checkpoint = CheckpointReader(args.device_checkpoint)
                                gpu = NvidiaInventory(args.nvidia_smi)

                                watch = (
                                    checkpoint_changes(checkpoint.path)
                                    if args.watch_checkpoint
                                    else nullcontext(time.sleep)
                                )
                                with watch as wait:
                                    for sample in range(args.samples):
                                        if sample:
                                            try:
                                                wait(args.interval_seconds)
                                            except OSError:
                                                now = time.time_ns()
                                                journal.append(
                                                    (now, now, failed("SourceUnavailable"))
                                                )
                                                raise
                                        result = journal.append(
                                            collect_checkpoint(
                                                binding,
                                                identity,
                                                runtime,
                                                resources,
                                                gpu,
                                                checkpoint,
                                            )
                                        )
                            else:
                                observation = collect_devices(
                                    binding,
                                    identity,
                                    runtime,
                                    resources,
                                    NvidiaInventory(args.nvidia_smi),
                                )
                    else:
                        observation = collect(binding, identity, runtime)
                    if args.profile != "checkpoint":
                        result = journal.append(observation)
                elif args.command == "export":
                    journal.export(args.output)
                    result = {"bundle": str(args.output)}
                else:
                    result = {
                        "epoch": journal.identity["epoch"],
                        "public_key": journal.identity["public_key"],
                    }
        print(json.dumps(result))
    except (OSError, ValueError, KeyError, TypeError, RecursionError, sqlite3.Error, ProtocolError):
        parser.exit(2, "Node observation failed; no accounting or release authorized.\n")


if __name__ == "__main__":
    main()
