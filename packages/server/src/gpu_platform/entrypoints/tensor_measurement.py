"""Offline operator review of tensor layout/identity policy. No runtime or network access."""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from gpu_platform_evidence import digest

from gpu_platform.adapters.object_provider import private_read
from gpu_platform.adapters.serving_catalog import object_json
from gpu_platform.domain.tensor_measurement import MeasurementPolicy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("schema")
    review = commands.add_parser("review")
    review.add_argument("--policy", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "schema":
        result = MeasurementPolicy.model_json_schema()
    else:
        try:
            if not args.policy.is_absolute():
                raise ValueError("absolute path required")
            policy = MeasurementPolicy.model_validate(object_json(private_read(args.policy, 2**20)))
            if policy.valid_until <= datetime.now(UTC):
                raise ValueError("expired policy")
            result = {
                "status": "LocalMeasurementPolicyValid",
                "layout_sha256": digest(policy.layout.model_dump(mode="json")),
                "ranks": len(policy.identities),
                "total_tensor_bytes": sum(r.tensors.total_bytes for r in policy.layout.ranks),
                "runtime_measurement_verified": False,
                "launch_authority": False,
            }
        except Exception:
            print("Tensor measurement policy review failed", file=sys.stderr)
            return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
