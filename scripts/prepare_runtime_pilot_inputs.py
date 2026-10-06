"""Offline runtime installation inputs, never creator/allocation authority.

Uses the existing wheel/source and full image verifiers. No download, unpack,
daemon start, host install, credential/key, journal or accounting side effects.
The independent installer must supply original member/current/creator/CNI/OS
custody before executing anything in this capsule.
"""

import argparse
import hashlib
import io
import json
import os
import stat
import sys
import tarfile
import tomllib
from contextlib import ExitStack, contextmanager
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval  # noqa: E402
from gpu_platform_agent.scoped_runc import file_identity, opened, path_parts  # noqa: E402
from gpu_platform_agent.strict_json import decode_json  # noqa: E402
from gpu_platform_evidence import canonical  # noqa: E402

from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    _private_output_directory,
    _write_new,
)
from scripts.verify_release_install import (  # noqa: E402
    _dependency_wheel_manifest,
    _runtime_payload,
)

PROFILE = "gpu-platform-runtime-pilot-offline-input-capsule/v1"
RUNTIME = "io.containerd.gpu-platform.v1"
PREFIX = "/var/lib/gpu-platform/runtime-pilot"
PENDING = (
    "same actual LWS member/Pod and central preparation",
    "concrete cooperating sole-creator custody and original source/control owner",
    "approved canonical CNI runtime network inputs",
    "original native ELF/PID1/controller policy and signed initial/restore custody",
    "exact host install scope, current-existing-path rejection and recovery",
)


class InputCapsuleError(ValueError):
    def __init__(self):
        super().__init__("RuntimePilotOfflineInputsRejected")


def check(value):
    if not value:
        raise InputCapsuleError()


@contextmanager
def input_file(path):
    # Classify through O_PATH before read-open: never open a device/FIFO or
    # follow a leaf symlink, including a swapped original pathname.
    # Build inputs may live in a group-shared development cache. This read-only
    # artifact walk is NOT the runtime's private custody/permission check.
    # Independent hashes, pinned regular FDs and post-copy rechecks bind bytes;
    # do not chmod the workspace or weaken the existing runtime opened().
    with ExitStack() as stack:
        parts = path_parts(str(path))
        parent = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        stack.callback(os.close, parent)
        for part in parts[:-1]:
            parent = os.open(
                part,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                dir_fd=parent,
            )
            stack.callback(os.close, parent)
        pin = os.open(parts[-1], os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
        try:
            info = os.fstat(pin)
            check(stat.S_ISREG(info.st_mode))
            fd = os.open(f"/proc/self/fd/{pin}", os.O_RDONLY | os.O_CLOEXEC)
            try:
                check(file_identity(os.fstat(fd)) == file_identity(info))
                yield fd
            finally:
                os.close(fd)
        finally:
            os.close(pin)


def input_bytes(path, *, maximum=1048576):
    with input_file(path) as fd:
        pin = file_identity(os.fstat(fd))
        check(0 < pin[5] <= maximum)
        with os.fdopen(os.dup(fd), "rb") as stream:
            raw = stream.read(maximum + 1)
        check(len(raw) == pin[5] and file_identity(os.fstat(fd)) == pin)
        return raw


def input_hash(path):
    with input_file(path) as fd, os.fdopen(os.dup(fd), "rb") as stream:
        pin = file_identity(os.fstat(fd))
        h = hashlib.sha256()
        while chunk := stream.read(1048576):
            h.update(chunk)
        check(file_identity(os.fstat(fd)) == pin)
        return h.hexdigest(), pin


def config_policy(raw, image_reference):
    value = tomllib.loads(raw.decode())
    check(value["version"] == 3)
    check(value["root"] == PREFIX + "/root" and value["state"] == PREFIX + "/state")
    check(value["grpc"]["address"] == PREFIX + "/state/containerd.sock")
    check(not value["grpc"].get("tcp_address"))
    check(value.get("imports", []) == [])
    check("io.containerd.nri.v1.nri" in value["disabled_plugins"])
    check(not value.get("metrics", {}).get("address"))
    plugins = value["plugins"]
    images = plugins["io.containerd.cri.v1.images"]
    check(images["pinned_images"]["sandbox"] == image_reference)
    check(images["snapshotter"] == "native")
    runtime = plugins["io.containerd.cri.v1.runtime"]
    check(runtime["netns_mounts_under_state_dir"] is True)
    check(runtime["cni"]["conf_dir"] == PREFIX + "/cni/conf")
    check(runtime["cni"]["bin_dirs"] == [PREFIX + "/cni/bin"])
    table = runtime["containerd"]
    check(table["default_runtime_name"] == "gpu-platform")
    # containerd merges defaults: explicitly close its inherited runc name on
    # the SAME guarded type. The name never authorizes a member or native call.
    check(set(table["runtimes"]) == {"gpu-platform", "runc"})
    expected = {
        "BinaryName": PREFIX + "/python/bin/gpu-platform-runtime-cri",
        "Root": PREFIX + "/native",
        "SystemdCgroup": False,
        "NoNewKeyring": True,
        "NoPivotRoot": True,
        "IoUid": 0,
        "IoGid": 0,
    }
    for row in table["runtimes"].values():
        check(row["runtime_type"] == RUNTIME and row["sandboxer"] == "podsandbox")
        check(row["runtime_path"] == PREFIX + "/bin/containerd-shim-gpu-platform-v1")
        check(row["snapshotter"] == "native")
        check(canonical(row["options"]) == canonical(expected))


def prepare_runtime_pilot_inputs(
    *,
    project_root,
    pair_manifest,
    pair_sha256,
    wheel_dir,
    dependency_requirements,
    dependency_wheelhouse,
    image_archive,
    image_reference,
    runtime_config,
    uv_binary,
    output_dir,
):
    """One immutable local output; an interrupted leaf is retained, never adopted."""
    try:
        paths = {
            name: Path(value)
            for name, value in locals().copy().items()
            if name not in {"pair_sha256", "image_reference"}
        }
        check(all(p.is_absolute() for p in paths.values()))
        raw = input_bytes(paths["pair_manifest"])
        pair_pin, _ = input_hash(paths["pair_manifest"])
        check(pair_pin == pair_sha256 == hashlib.sha256(raw).hexdigest())
        pair = decode_json(raw, PROFILE)
        check(pair["profile"] == "gpu-platform-original-runtime-build-pair/v1")
        check(pair["os"] == "linux" and pair["architecture"] in {"amd64", "arm64"})
        check(pair["offline_same_overlay_build"] is True)
        artifacts = pair["artifacts"]
        check(type(artifacts) is list and len(artifacts) == 2)
        check({a["name"] for a in artifacts} == {"containerd", "containerd-shim-gpu-platform-v1"})
        files = {}
        for artifact in artifacts:
            check(artifact["architecture"] == pair["architecture"])
            path = paths["pair_manifest"].parent / (
                artifact["name"] + "-linux-" + pair["architecture"]
            )
            h, pin = input_hash(path)
            check(h == artifact["sha256"] and pin[5] == artifact["bytes"])
            files["bin/" + artifact["name"]] = (path, 0o755)
        product = sorted(paths["wheel_dir"].glob("*.whl"))
        dependencies = sorted(paths["dependency_wheelhouse"].glob("*.whl"))
        check(len(product) == 7 and dependencies)
        for path in (*product, *dependencies):
            input_hash(path)
        dependency_manifest = _dependency_wheel_manifest(
            paths["dependency_wheelhouse"],
            input_bytes(paths["dependency_requirements"], maximum=4 * 1048576),
        )
        payload = _runtime_payload(paths["wheel_dir"], paths["project_root"])
        input_hash(paths["image_archive"])
        image = SandboxImageApproval.from_archive(
            str(paths["image_archive"]), image_reference, pair["architecture"]
        )
        config_policy(input_bytes(paths["runtime_config"]), image_reference)
        files.update(
            {
                "bin/uv": (paths["uv_binary"], 0o755),
                "runtime.toml": (paths["runtime_config"], 0o600),
                "images/original-pause.tar": (paths["image_archive"], 0o600),
                "requirements.txt": (paths["dependency_requirements"], 0o600),
            }
        )
        for category, inputs in (("product", product), ("dependencies", dependencies)):
            for path in inputs:
                files["wheelhouse/" + category + "/" + path.name] = (path, 0o600)
        entries = {}
        for name, (path, mode) in files.items():
            h, pin = input_hash(path)
            entries[name] = {"sha256": h, "bytes": pin[5], "mode": mode, "pin": pin}
        image.current()
        # Recheck parsed policy inputs before consuming the output directory.
        check(input_hash(paths["pair_manifest"])[0] == pair_sha256)
        config_policy(input_bytes(paths["runtime_config"]), image_reference)
        directory = _private_output_directory(paths["output_dir"])
        manifest = {
            "contract": PROFILE,
            "architecture": pair["architecture"],
            "pair_manifest_sha256": pair_sha256,
            "files": {n: {k: v for k, v in e.items() if k != "pin"} for n, e in entries.items()},
            "package_payload": payload,
            "dependency_wheel_manifest": dependency_manifest,
            "image": {
                "root_digest": image_reference.rsplit("@", 1)[1],
                "manifest_sha256": image.manifest_sha256,
                "config_sha256": image.config_sha256,
                "tree_sha256": image.tree_sha256,
            },
            "pending_required_original_inputs": list(PENDING),
            "credentials_and_keys_included": 0,
            "metadata_is_not_execution_authority": True,
            "daemon_started": False,
            "pilot_installed": False,
        }
        body = canonical(manifest)
        _write_new(directory / "manifest.json", body, 0o600)
        fd = os.open(
            directory / "inputs.tar",
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
        with os.fdopen(fd, "wb") as stream:
            with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as archive:
                info = tarfile.TarInfo("manifest.json")
                info.size, info.mode = len(body), 0o600
                archive.addfile(info, io.BytesIO(body))
                for name, (path, mode) in sorted(files.items()):
                    with input_file(path) as source:
                        check(file_identity(os.fstat(source)) == entries[name]["pin"])
                        info = tarfile.TarInfo(name)
                        info.size, info.mode = entries[name]["bytes"], mode
                        with os.fdopen(os.dup(source), "rb") as reader:
                            archive.addfile(info, reader)
                        check(file_identity(os.fstat(source)) == entries[name]["pin"])
            stream.flush()
            os.fsync(stream.fileno())
        with opened(str(directory), directory=True) as fd:
            os.fsync(fd)
        image.current()
        check(_runtime_payload(paths["wheel_dir"], paths["project_root"]) == payload)
        check(input_hash(paths["pair_manifest"])[0] == pair_sha256)
        check(all(input_hash(p)[0] == entries[n]["sha256"] for n, (p, _) in files.items()))
        archive_sha, archive_pin = input_hash(directory / "inputs.tar")
        return {
            "contract": PROFILE,
            "architecture": pair["architecture"],
            "capsule_sha256": archive_sha,
            "capsule_bytes": archive_pin[5],
            "manifest_sha256": hashlib.sha256(body).hexdigest(),
            "regular_files": len(files) + 1,
            "product_wheels": len(product),
            "dependency_wheels": len(dependencies),
            "current_source_wheel_payload_files": len(payload),
            "credentials_keys_included": 0,
            "actual_host_installation": False,
            "execution_allocation_fence_GPU_authority": False,
        }
    except Exception:
        raise InputCapsuleError() from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "project-root",
        "pair-manifest",
        "pair-sha256",
        "wheel-dir",
        "dependency-requirements",
        "dependency-wheelhouse",
        "image-archive",
        "image-reference",
        "runtime-config",
        "uv-binary",
        "output-dir",
    ):
        parser.add_argument("--" + name, required=True)
    try:
        print(
            json.dumps(
                prepare_runtime_pilot_inputs(**vars(parser.parse_args(argv))), sort_keys=True
            )
        )
    except InputCapsuleError as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
