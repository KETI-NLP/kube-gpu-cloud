"""Package the fixed signer's evidence contract and systemd cgroup reader for Helm."""

import argparse
import shutil
from pathlib import Path


def package(target):
    root = Path(__file__).resolve().parents[1]
    shutil.copytree(root / "deploy/incident-node-epoch", target)
    shutil.copyfile(
        root / "packages/evidence/src/gpu_platform_evidence/incident_device_epoch.py",
        target / "incident_device_epoch.py",
    )
    shutil.copyfile(
        root / "deploy/runtime-pod-cgroup-review/review.py", target / "cgroup_review.py"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", type=Path)
    package(p.parse_args().target)
