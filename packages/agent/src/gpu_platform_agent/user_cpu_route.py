"""Create an operator route from a CPU config offline; never reads credentials or contacts a cluster."""

import argparse
import json
from datetime import UTC, datetime

from gpu_platform_contracts.agent_routes import AgentRoute
from gpu_platform_contracts.user_cpu import UserCpuReferences

from gpu_platform_agent.journal import ProtocolError, canonical, digest
from gpu_platform_agent.user_cpu_jobs import UserCpuConfig
from gpu_platform_agent.workload_compile import read_json, write_private


def build_route(values, valid_until, now=None):
    cfg = UserCpuConfig(values)
    refs = UserCpuReferences.model_validate(cfg.values.get("references", {}))
    route = AgentRoute.model_validate(
        {
            "contract": "user-cpu-route-v1",
            **{key: cfg[key] for key in ("pool_id", "scope_id", "namespace_uid", "architecture")},
            "configuration_sha256": digest(cfg.values),
            "valid_until": valid_until,
            "storage_grants": [
                {"storage_id": ref.storage_id, "writable": ref.writable} for ref in refs.storage
            ],
            "secret_grants": [
                {"secret_id": ref.secret_id, "keys": ref.keys} for ref in refs.secrets
            ],
        }
    )
    if route.valid_until <= (now or datetime.now(UTC)):
        raise ValueError("future validity required")
    return route.model_dump(mode="json")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("config", "valid-until", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    try:
        values = read_json(args.config, 262144)
        result = build_route(values, args.valid_until)
        write_private(args.output, (canonical(result) + "\n").encode())
    except (OSError, ValueError, TypeError, KeyError, ProtocolError):
        parser.exit(
            2, "CPU route generation failed; check configuration, validity and output path.\n"
        )
    print(json.dumps({"state": "OperatorRouteDraft", "registered": False, "live_verified": False}))


if __name__ == "__main__":
    main()
