"""Stage the Helm reader and its read-only replay dependencies from this checkout."""

import argparse
import shutil
import zipfile
from pathlib import Path


def package(destination):
    root = Path(__file__).resolve().parents[1]
    shutil.copytree(root / "deploy/authority-outbox-review", destination)
    modules = {
        "agent": (
            "__init__",
            "allocation_outbox",
            "dra_checkpoint_capture",
            "node_journal",
            "release_outbox",
            "authority_relay",
            "kubernetes_http",
            "pinned_https",
            "strict_json",
            "journal",
            "commands",
        ),
        "evidence": (
            "__init__",
            "allocation_authority",
            "dra_claim",
            "release_authority",
            "allocation_lifecycle",
            "node_observation",
            "operational_release",
        ),
    }
    with zipfile.ZipFile(destination / "relay.zip", "w") as archive:
        for component, names in modules.items():
            for name in names:
                relative = f"gpu_platform_{component}/{name}.py"
                path = root / "packages" / component / "src" / relative
                archive.writestr(zipfile.ZipInfo(relative), path.read_bytes(), zipfile.ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    package(parser.parse_args().destination)
