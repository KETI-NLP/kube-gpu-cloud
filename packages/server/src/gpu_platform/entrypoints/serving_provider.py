"""Operator schema/RBAC review and explicitly requested read-only permission probe; no install."""

import argparse
import json

from gpu_platform.adapters.object_provider import private_read
from gpu_platform.adapters.serving_catalog import object_json
from gpu_platform.adapters.serving_provider import ServingWitnessProvider
from gpu_platform.adapters.serving_reader_policy import rbac
from gpu_platform.domain.serving_provider import ServingProviderConfiguration


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["schema", "rbac", "inspect", "probe"])
    parser.add_argument("--config")
    args = parser.parse_args()
    if args.command == "schema":
        print(json.dumps(ServingProviderConfiguration.model_json_schema(), sort_keys=True))
        return
    if not args.config:
        parser.error("configuration required")
    try:
        if args.command == "rbac":
            c = ServingProviderConfiguration.model_validate(
                object_json(private_read(args.config, 32768))
            )
            result = rbac(c)
        else:
            provider = ServingWitnessProvider(args.config)
            try:
                result = (
                    provider.verify()
                    if args.command == "probe"
                    else {
                        "status": "ProviderFilesVerified",
                        "reader_verified": False,
                        "runtime_measurement_verified": False,
                        "launch_authority": False,
                    }
                )
            finally:
                provider.close()
    except Exception:
        parser.exit(
            1, "Serving provider review failed; check configuration and independent evidence.\n"
        )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
