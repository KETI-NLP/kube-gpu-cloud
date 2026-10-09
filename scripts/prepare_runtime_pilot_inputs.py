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
from contextlib import ExitStack, contextmanager
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval  # noqa: E402
from gpu_platform_agent.scoped_runc import file_identity, opened, path_parts  # noqa: E402
from gpu_platform_agent.strict_json import decode_json  # noqa: E402
from gpu_platform_evidence import canonical  # noqa: E402

from scripts.install_runtime_pilot_inputs import (
    CONTENT_PROFILE,
    FRESH_PROFILE,
    FRONTEND_BINARY,
    FRONTEND_PROFILE,
    READY_PROFILE,
    WHOLE_FRONTEND_PROFILE,
    WHOLE_PAIR_PROFILE,
    content_prefix,
    dependency_target,
    frontend_elf,
    installation_prefix,
    runtime_config_policy,
    whole_frontend_inputs,
)
from scripts.install_runtime_pilot_inputs import (  # noqa: E402
    FRESH_PREFIX as INSTALL_FRESH_PREFIX,
)
from scripts.install_runtime_pilot_inputs import (
    READY_PREFIX as INSTALL_READY_PREFIX,
)
from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    _private_output_directory,
    _write_new,
)

PROFILE = "gpu-platform-runtime-pilot-offline-input-capsule/v1"
RUNTIME = "io.containerd.gpu-platform.v1"
PREFIX = "/var/lib/gpu-platform/runtime-pilot"
FRESH_PREFIX = str(INSTALL_FRESH_PREFIX)
READY_PREFIX = str(INSTALL_READY_PREFIX)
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


def config_policy(raw, image_reference, profile=PROFILE, *, payload=None):
    binding = {"contract": profile}
    if profile == FRESH_PROFILE:
        binding["installation_prefix"] = FRESH_PREFIX
    elif profile == READY_PROFILE:
        binding["installation_prefix"] = READY_PREFIX
    elif profile in {CONTENT_PROFILE, FRONTEND_PROFILE, WHOLE_FRONTEND_PROFILE}:
        binding["package_payload"] = payload
        binding["source_payload_sha256"] = hashlib.sha256(canonical(payload)).hexdigest()
        binding["installation_prefix"] = str(content_prefix(binding["source_payload_sha256"]))
    runtime_config_policy(raw, image_reference, installation_prefix(binding))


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
    profile=PROFILE,
):
    """One immutable local output; an interrupted leaf is retained, never adopted."""
    try:
        # Build-only packaging dependency must not break installed CLI --help.
        from scripts.verify_release_install import _dependency_wheel_manifest, _runtime_payload

        paths = {
            "project_root": Path(project_root),
            "pair_manifest": Path(pair_manifest),
            "wheel_dir": Path(wheel_dir),
            "dependency_requirements": Path(dependency_requirements),
            "dependency_wheelhouse": Path(dependency_wheelhouse),
            "image_archive": Path(image_archive),
            "runtime_config": Path(runtime_config),
            "uv_binary": Path(uv_binary),
            "output_dir": Path(output_dir),
        }
        check(all(p.is_absolute() for p in paths.values()))
        raw = input_bytes(paths["pair_manifest"])
        pair_pin, _ = input_hash(paths["pair_manifest"])
        check(pair_pin == pair_sha256 == hashlib.sha256(raw).hexdigest())
        pair = decode_json(raw, PROFILE)
        whole = profile == WHOLE_FRONTEND_PROFILE
        frontend = profile in {FRONTEND_PROFILE, WHOLE_FRONTEND_PROFILE}
        check(
            pair["profile"]
            == (
                WHOLE_PAIR_PROFILE
                if whole
                else "gpu-platform-original-runtime-build-pair/v2"
                if frontend
                else "gpu-platform-original-runtime-build-pair/v1"
            )
        )
        check(pair["os"] == "linux" and pair["architecture"] in {"amd64", "arm64"})
        check(pair["offline_same_overlay_build"] is True)
        artifacts = pair["artifacts"]
        names = {"containerd", "containerd-shim-gpu-platform-v1"}
        if frontend:
            names.add(FRONTEND_BINARY)
            from scripts.build_runtime_daemon_overlay import frontend_inventory

            def current_frontend():
                if whole:
                    return frontend_inventory(paths["project_root"], whole=True)
                return frontend_inventory(paths["project_root"])

            frontend_inputs = current_frontend()
            check(pair["kubelet_frontend_inputs_sha256"] == frontend_inputs)
        check(type(artifacts) is list and len(artifacts) == len(names))
        check({a["name"] for a in artifacts} == names)
        files = {}
        for artifact in artifacts:
            check(artifact["architecture"] == pair["architecture"])
            path = paths["pair_manifest"].parent / (
                artifact["name"] + "-linux-" + pair["architecture"]
            )
            h, pin = input_hash(path)
            check(h == artifact["sha256"] and pin[5] == artifact["bytes"])
            if frontend:
                frontend_elf(input_bytes(path, maximum=64 * 1024**2), pair["architecture"])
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
        if whole:
            dependency_target(dependency_manifest, pair["architecture"])
            frontend_elf(
                input_bytes(paths["uv_binary"], maximum=64 * 1024**2), pair["architecture"]
            )
        payload = _runtime_payload(paths["wheel_dir"], paths["project_root"])
        if whole:
            check(frontend_inputs["package_payload_sha256"] == payload)
        elif frontend:
            check(
                all(payload.get(name) == h for name, h in frontend_inputs["python_sha256"].items())
            )
        input_hash(paths["image_archive"])
        image = SandboxImageApproval.from_archive(
            str(paths["image_archive"]), image_reference, pair["architecture"]
        )
        config_policy(
            input_bytes(paths["runtime_config"]), image_reference, profile, payload=payload
        )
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
        if frontend:
            check(current_frontend() == frontend_inputs)
        config_policy(
            input_bytes(paths["runtime_config"]), image_reference, profile, payload=payload
        )
        directory = _private_output_directory(paths["output_dir"])
        manifest = {
            "contract": profile,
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
        if profile == FRESH_PROFILE:
            manifest["installation_prefix"] = FRESH_PREFIX
        elif profile == READY_PROFILE:
            manifest["installation_prefix"] = READY_PREFIX
        elif profile in {CONTENT_PROFILE, FRONTEND_PROFILE, WHOLE_FRONTEND_PROFILE}:
            manifest["source_payload_sha256"] = hashlib.sha256(canonical(payload)).hexdigest()
            manifest["installation_prefix"] = str(content_prefix(manifest["source_payload_sha256"]))
        if whole:
            manifest["kubelet_frontend"] = dict(
                inputs_sha256=frontend_inputs,
                source_sha256=whole_frontend_inputs(frontend_inputs),
                protocol="GPCRID05",
            )
        elif frontend:
            manifest["kubelet_frontend"] = dict(
                python_sha256=frontend_inputs["python_sha256"],
                source_sha256=hashlib.sha256(canonical(frontend_inputs)).hexdigest(),
            )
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
        if frontend:
            check(current_frontend() == frontend_inputs)
        check(all(input_hash(p)[0] == entries[n]["sha256"] for n, (p, _) in files.items()))
        archive_sha, archive_pin = input_hash(directory / "inputs.tar")
        return {
            "contract": profile,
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
    parser.add_argument(
        "--profile",
        choices=[
            PROFILE,
            FRESH_PROFILE,
            READY_PROFILE,
            CONTENT_PROFILE,
            FRONTEND_PROFILE,
            WHOLE_FRONTEND_PROFILE,
        ],
        default=PROFILE,
    )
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
