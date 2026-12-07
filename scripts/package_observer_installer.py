"""Create an offline installer image build context from the controller and a pinned Helm binary."""

import argparse
import hashlib
import shutil
from pathlib import Path

from scripts.package_runtime_controller_chart import MODULES


def package(output, helm, helm_sha256):
    root = Path(__file__).resolve().parents[1]
    if hashlib.file_digest(helm, "sha256").hexdigest() != helm_sha256:
        raise ValueError("InstallerHelmDigestChanged")
    helm.seek(0)
    output.mkdir(mode=0o700)
    with (output / "helm").open("xb") as dest:
        shutil.copyfileobj(helm, dest)
    (output / "helm").chmod(0o755)
    modules = output / "scripts"
    modules.mkdir()
    for name in (
        *MODULES,
        "install_scheduled_compact_observers",
        "runtime_observer_group_binding",
        "runtime_meter_approval",
        "runtime_meter_workloads",
    ):
        shutil.copyfile(root / "scripts" / (name + ".py"), modules / (name + ".py"))
    shutil.copytree(
        root / "deploy/runtime-compact-observer", output / "deploy/runtime-compact-observer"
    )
    shutil.copytree(
        root / "deploy/runtime-observer-installer", output / "deploy/runtime-observer-installer"
    )
    contracts = output / "contracts"
    contracts.mkdir()
    for name in ("workload_bindings", "serving_scopes", "serving_resources"):
        shutil.copyfile(
            root / "packages/contracts/src/gpu_platform_contracts" / (name + ".py"),
            contracts / (name + ".py"),
        )
    (output / "Dockerfile").write_text(
        "ARG BASE_IMAGE\nFROM ${BASE_IMAGE}\n"
        "COPY helm /usr/local/bin/helm\n"
        "COPY scripts/ /opt/runtime-controller/scripts/\n"
        "COPY contracts/ /opt/runtime-controller/python/gpu_platform_contracts/\n"
        "COPY deploy/ /opt/runtime-controller/deploy/\n"
        "WORKDIR /opt/runtime-controller\nUSER 10001:10001\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--helm", required=True, type=argparse.FileType("rb"))
    parser.add_argument("--helm-sha256", required=True)
    args = parser.parse_args()
    with args.helm as binary:
        package(args.output, binary, args.helm_sha256)
