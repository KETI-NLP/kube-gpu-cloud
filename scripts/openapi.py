"""Generate/check the public contract without a running database or credentials."""

import json
import sys
from pathlib import Path

from gpu_platform.application.service import Service
from gpu_platform.transport.api import create_app


def unavailable():
    raise RuntimeError("Schema generation cannot access a database")


def snapshot():
    app = create_app(
        Service(unavailable), lambda f: f(), "schema-generation-only-not-a-runtime-key"
    )
    return json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n"


def main():
    path = Path(__file__).resolve().parents[1] / "api/openapi.json"
    generated = snapshot()
    if "--check" in sys.argv:
        if path.read_text() != generated:
            raise SystemExit("OpenAPI snapshot differs; regenerate and review the contract.")
        print("OpenAPI snapshot: current")
    else:
        path.write_text(generated)
        print("Generated api/openapi.json")


if __name__ == "__main__":
    main()
