"""Offline witness trust-root inspection; does not measure, enroll, sign or enable a runtime."""

import argparse
import json

from gpu_platform.adapters.serving_witness import FileWitnessAuthority
from gpu_platform.domain.serving_witness import WitnessEnvelope, WitnessRoot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["review", "schema"])
    parser.add_argument("--config")
    args = parser.parse_args()
    if args.command == "schema":
        print(
            json.dumps(
                {
                    "root": WitnessRoot.model_json_schema(),
                    "witness": WitnessEnvelope.model_json_schema(),
                },
                sort_keys=True,
            )
        )
        return
    if not args.config:
        parser.error("review requires --config")
    try:
        result = FileWitnessAuthority(args.config).review()
    except Exception:
        parser.exit(1, "Witness authority review failed; check trusted configuration.\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
