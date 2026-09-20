"""Draft a dedicated training route offline without reading credentials or contacting Kubernetes."""

import argparse
import json
from datetime import UTC, datetime

from gpu_platform_contracts.training_references import UserTrainingReferences
from gpu_platform_contracts.training_routes import TrainingAgentRoute

from gpu_platform_agent.journal import ProtocolError, canonical, digest
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_agent.workload_compile import read_json, write_private


def build_route(values, valid_until, now=None):
    cfg = UserTrainingConfig(values)
    grants = UserTrainingReferences.model_validate(cfg.values.get("references", {})).grants()
    route = TrainingAgentRoute.model_validate(
        {
            "contract": "user-training-route-v1",
            **{
                k: cfg[k]
                for k in (
                    "pool_id",
                    "scope_id",
                    "namespace_uid",
                    "queue",
                    "gpu_class",
                    "gpu_resource",
                )
            },
            **{key: value for key, value in grants.items() if value},
            **(
                {"report_profile": cfg["report_profile"]}
                if cfg.values.get("report_profile")
                else {}
            ),
            **(
                {"checkpoint_profile": cfg["checkpoint_profile"]}
                if cfg.values.get("checkpoint_profile")
                else {}
            ),
            "nodes": cfg["ranks"],
            "max_gpu_per_node": 4 if cfg["gpu_class"] else 0,
            "configuration_sha256": digest(cfg.values),
            "valid_until": valid_until,
        }
    )
    if route.valid_until <= (now or datetime.now(UTC)):
        raise ValueError("future validity required")
    return route.model_dump(
        mode="json", exclude_none=True, exclude={k for k in grants if not grants[k]}
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("config", "valid-until", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    try:
        result = build_route(read_json(args.config, 262144), args.valid_until)
        write_private(args.output, (canonical(result) + "\n").encode())
    except (OSError, ValueError, TypeError, KeyError, ProtocolError):
        parser.exit(
            2, "Training route generation failed; check configuration, validity and output path.\n"
        )
    print(json.dumps({"state": "OperatorRouteDraft", "registered": False, "live_verified": False}))


if __name__ == "__main__":
    main()
