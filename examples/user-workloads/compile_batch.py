"""Offline demonstration with synthetic identities; never contact/apply to a cluster."""

import argparse
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from gpu_platform_agent.user_workloads import compile_workload, policy_digest
from gpu_platform_agent.workload_compile import write_private
from gpu_platform_contracts.planning import plan_workload


def identity(name):
    return {"name": name, "uid": str(uuid5(NAMESPACE_URL, "offline-example/" + name))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    directory = Path(__file__).resolve().parent
    spec = json.loads((directory / "batch.json").read_text())
    policy = json.loads((directory / "policy.json").read_text())
    now = datetime.now(UTC)
    binding = {
        "contract": "user-workload-binding-v1",
        "revision_sha256": plan_workload(spec, policy, now=now)["revision_sha256"],
        "policy_sha256": policy_digest(policy),
        "attempt_id": identity("attempt")["uid"],
        "cluster_uid": identity("cluster")["uid"],
        "namespace": identity("offline-example"),
        "scope_id": identity("scope")["uid"],
        "service_account": identity("runner"),
        "nodes": [{**identity("node-0"), "rank": 0, "architecture": "amd64"}],
        "network": {
            "profile": spec["network_profile"],
            "contract": "attempt-peers-dns-v1",
            "dns_addresses": ["192.0.2.53"],
        },
        "storage": [
            {
                "rank": 0,
                "storage_id": ref["storage_id"],
                "claim": identity(f"claim-{i}"),
                "volume": identity(f"volume-{i}"),
                "access_mode": "ReadWriteOnce",
            }
            for i, ref in enumerate(spec["storage_refs"])
        ],
        "issued_at": now.isoformat(),
        "expires_at": (now + timedelta(seconds=60)).isoformat(),
        "deadline": (now + timedelta(seconds=spec["max_allocated_seconds"])).isoformat(),
    }
    plan = compile_workload(spec, policy, binding, now=now)
    write_private(args.output, plan.raw)
    print(json.dumps(plan.summary(), sort_keys=True))


if __name__ == "__main__":
    main()
