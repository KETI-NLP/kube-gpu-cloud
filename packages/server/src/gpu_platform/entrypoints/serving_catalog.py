"""Offline operator review. No database, network, signing key or runtime activation."""

import argparse
import json

from gpu_platform.adapters.serving_catalog import AcceptanceFiles
from gpu_platform.domain.serving_acceptance import AcceptanceBundle, CatalogConfiguration


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["review", "schema"])
    parser.add_argument("--config")
    args = parser.parse_args()
    if args.command == "schema":
        print(
            json.dumps(
                {
                    "catalog": CatalogConfiguration.model_json_schema(),
                    "acceptance": AcceptanceBundle.model_json_schema(),
                },
                sort_keys=True,
            )
        )
        return
    if not args.config:
        parser.error("review requires --config")
    try:
        result = AcceptanceFiles(args.config).review()
    except Exception:
        # Validation errors can embed file contents/credentials. Never print them.
        parser.exit(1, "Catalog review failed; check trusted configuration and evidence.\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
