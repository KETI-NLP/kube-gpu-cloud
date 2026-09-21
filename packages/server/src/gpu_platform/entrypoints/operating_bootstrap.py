"""Plan or apply the offline, database-owner operating bootstrap."""

import argparse
import json
import os
import stat
from pathlib import Path

from gpu_platform.adapters.postgres.operating_bootstrap import apply, plan
from gpu_platform.entrypoints.deployment_config import load

MAX_FILE = 4 * 1024 * 1024


def private_json(path: Path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ValueError("configuration inputs must be owner-private regular files")
        if info.st_size > MAX_FILE:
            raise ValueError("configuration input is too large")
        with os.fdopen(fd, "r", encoding="utf-8") as source:
            fd = -1
            return json.load(source)
    finally:
        if fd >= 0:
            os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "apply"])
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True)
    args = parser.parse_args()
    try:
        config = private_json(args.config)
        if config.get("profile") == "pilot":
            config = load(args.config, "migrate")
        values = private_json(args.spec)
        if config.get("auth_mode") != "oidc-access-token":
            raise ValueError("explicit oidc-access-token configuration required")
        if config.get("bootstrap_authority") != "database-owner-offline-v1":
            raise ValueError("explicit database-owner bootstrap authority required")
        parsed, _, result = plan(values)
        if config.get("oidc", {}).get("issuer") != parsed.issuer:
            raise ValueError("bootstrap issuer must match the configured OIDC issuer")
        if args.command == "apply":
            result = apply(config["database_url"], values)
    except Exception as error:
        # Do not let validation input or database URLs containing credentials reach stderr.
        parser.error(type(error).__name__ + ": operating bootstrap failed")
    print(json.dumps(result, default=str, sort_keys=True))


if __name__ == "__main__":
    main()
