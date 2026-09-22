"""Read-only local S1 image import probe; never runtime vulnerability acceptance."""

import argparse
import json
import re
import subprocess

IMAGE_ID = re.compile(r"sha256:[a-f0-9]{64}\Z")
LIBRARIES = ("libc.so", "libcrypto.so", "libsqlite3.so", "libssl.so", "libz.so")
PHASES = {
    "entrypoint_module": "import gpu_platform_agent.nri_canary",
    "identity_port_import": "import gpu_platform_agent.nri_canary,gpu_platform_agent.nri_identity",
}


def _run(args, runner):
    result = runner(args, capture_output=True, text=True, timeout=30, check=False)
    if result.returncode or len(result.stdout) > 1024 * 1024 or len(result.stderr) > 4096:
        raise ValueError("S1RuntimeProbeCommandFailed")
    return result.stdout


def _code(phase):
    return (
        "import json,sys; "
        + PHASES[phase]
        + "; paths=sorted({line.rsplit(' ',1)[-1].strip() for line in "
        "open('/proc/self/maps') if '/' in line}); "
        "print(json.dumps({'phase':" + repr(phase) + ",'sqlite_imported':'sqlite3' in sys.modules,"
        "'ssl_imported':'ssl' in sys.modules,"
        "'libraries':[p for p in paths if any(s in p for s in "
        + repr(LIBRARIES)
        + ")]},sort_keys=True))"
    )


def probe(image_id, *, runner=subprocess.run):
    if not isinstance(image_id, str) or IMAGE_ID.fullmatch(image_id) is None:
        raise ValueError("S1RuntimeImageIDInvalid")
    try:
        inspected = json.loads(_run(["docker", "image", "inspect", image_id], runner))
    except json.JSONDecodeError as exc:
        raise ValueError("S1RuntimeImageInspectInvalid") from exc
    if (
        not isinstance(inspected, list)
        or len(inspected) != 1
        or not isinstance(inspected[0], dict)
        or inspected[0].get("Id") != image_id
        or inspected[0].get("Architecture") != "amd64"
        or inspected[0].get("Os") != "linux"
        or inspected[0].get("RepoDigests") != []
    ):
        raise ValueError("S1RuntimeImageInspectInvalid")
    phases = []
    for phase in PHASES:
        args = [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--user",
            "10001:10001",
            "--entrypoint",
            "/usr/local/bin/python3.12",
            image_id,
            "-c",
            _code(phase),
        ]
        try:
            result = json.loads(_run(args, runner))
        except json.JSONDecodeError as exc:
            raise ValueError("S1RuntimeProbeOutputInvalid") from exc
        if (
            not isinstance(result, dict)
            or set(result) != {"phase", "sqlite_imported", "ssl_imported", "libraries"}
            or result["phase"] != phase
            or result["sqlite_imported"] is not True
            or result["ssl_imported"] is not (phase == "identity_port_import")
            or not isinstance(result["libraries"], list)
            or any(not isinstance(path, str) for path in result["libraries"])
            or result["libraries"] != sorted(set(result["libraries"]))
            or any(
                not path.startswith("/usr/lib/x86_64-linux-gnu/")
                or not any(name in path for name in LIBRARIES)
                for path in result["libraries"]
            )
            or not any("libsqlite3.so" in path for path in result["libraries"])
            or not any("libcrypto.so" in path for path in result["libraries"])
            or not any("libc.so" in path for path in result["libraries"])
            or (any("libssl.so" in path for path in result["libraries"]))
            is not (phase == "identity_port_import")
        ):
            raise ValueError("S1RuntimeProbeOutputInvalid")
        phases.append(result)
    return {
        "image_id": image_id,
        "architecture": "amd64",
        "repo_digests": [],
        "network": "none",
        "host_mounts": 0,
        "read_only_rootfs": True,
        "capabilities": "ALL dropped",
        "phases": phases,
        "vulnerable_function_reachability_proven": False,
        "vulnerability_acceptance": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Probe local S1 image import-only library maps")
    parser.add_argument("--image-id", required=True)
    args = parser.parse_args(argv)
    print(json.dumps(probe(args.image_id), sort_keys=True))


if __name__ == "__main__":
    main()
