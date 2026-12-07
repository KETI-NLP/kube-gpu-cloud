"""Stage the recovery chart with the same host-session agent code used locally."""

import argparse
import shutil
from pathlib import Path


def package(destination: Path):
    root = Path(__file__).resolve().parents[1]
    source = root / "packages/agent/src/gpu_platform_agent/incident_host_session_stop.py"
    chart = root / "deploy/runtime-recovery"
    shutil.copytree(chart, destination)
    shutil.copyfile(source, destination / "files" / source.name)
    overlays = destination / "modules"
    overlays.mkdir()
    for component, names in (
        ("contracts", ("incident_custody",)),
        ("evidence", ("incident_host_only_closure", "incident_pre_native_closure")),
        (
            "agent",
            (
                "incident_systemd_session",
                "incident_pre_native",
                "incident_native_retirement",
                "incident_s1_write_fence",
                "incident_host_session_stop",
                "incident_interrupted_session",
            ),
        ),
    ):
        package_name = f"gpu_platform_{component}"
        for name in names:
            leaf = root / f"packages/{component}/src/{package_name}/{name}.py"
            shutil.copyfile(leaf, overlays / f"{package_name}__{leaf.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    package(parser.parse_args().destination)
