"""Offline operator CLI. Compiled files contain user argv/env, never Secret material."""

import argparse
import json
import math
import os
import stat

from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from pydantic import ValidationError

from gpu_platform_agent.user_workloads import compile_workload
from gpu_platform_agent.workload_dependencies import check_dependencies


def read_json(path, limit):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result

    def constant(value):
        raise ValueError("nonfinite number")

    def number(value):
        result = float(value)
        if not math.isfinite(result):
            raise ValueError("nonfinite number")
        return result

    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("regular file required")
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("input too large")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant, parse_float=number)


def write_private(path, raw):
    # No overwrite, including symlinks. Any interrupted/partial output fails exact validation.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("binding-schema")
    compile_parser = commands.add_parser("compile")
    for name in ("spec", "policy", "binding", "output"):
        compile_parser.add_argument("--" + name, required=True)
    compile_parser.add_argument(
        "--dependencies", help="Optional JSON array of supplied Kubernetes objects"
    )
    args = parser.parse_args(argv)
    try:
        if args.command == "binding-schema":
            result = WorkloadBinding.model_json_schema()
        else:
            spec, policy = read_json(args.spec, 262144), read_json(args.policy, 262144)
            binding = read_json(args.binding, 16 * 1024 * 1024)
            plan = compile_workload(spec, policy, binding)
            result = plan.summary()
            if args.dependencies:
                result["dependency_snapshot"] = check_dependencies(
                    spec, binding, read_json(args.dependencies, 32 * 1024 * 1024)
                )
            write_private(args.output, plan.raw)
    except DraftError as exc:
        result, code = {"error": exc.code}, 2
    except ValidationError:
        result, code = {"error": "InvalidContract"}, 2
    except (ValueError, OSError, TypeError, KeyError, AttributeError, RecursionError):
        result, code = {"error": "InvalidDocumentOrOutput"}, 2
    else:
        code = 0
    print(json.dumps(result, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
