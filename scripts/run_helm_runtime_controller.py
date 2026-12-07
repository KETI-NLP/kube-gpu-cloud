"""Start one original runtime controller from a private, Kubernetes-mounted input."""

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path
from uuid import UUID

from scripts.runtime_original_installer_startup import INSTALLED_CODE_PINS

MAX_INPUT_BYTES = 8 * 1024 * 1024
INPUT_NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}\Z")


def create_private_directory(path):
    # A Kubernetes fsGroup volume can pass its setgid bit to new directories.
    # Normalize only a directory exclusively created by this invocation.
    path.mkdir(mode=0o700)
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) not in (0o700, 0o2700):
            raise ValueError("ControllerPrivateDirectoryInvalid")
        os.fchmod(fd, 0o700)
    finally:
        os.close(fd)


def stage_inputs(source, destination, expected_sha):
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha):
        raise ValueError("ControllerConfigHashInvalid")
    # Kubernetes projects one Secret revision through an atomic ..data symlink.
    # Pin the projection directory once so all input files have the same revision.
    snapshot = (source / "..data").resolve(strict=True)
    if snapshot.parent != source:
        raise ValueError("ControllerSecretProjectionInvalid")
    files = tuple(snapshot.iterdir())
    if not 1 <= len(files) <= 64:
        raise ValueError("ControllerSecretProjectionInvalid")
    create_private_directory(destination)
    remaining = MAX_INPUT_BYTES
    for file in files:
        if not INPUT_NAME.fullmatch(file.name) or not file.is_file() or file.is_symlink():
            raise ValueError("ControllerSecretProjectionInvalid")
        with file.open("rb") as reader:
            raw = reader.read(remaining + 1)
        if not 0 < len(raw) <= remaining:
            raise ValueError("ControllerSecretSizeInvalid")
        remaining -= len(raw)
        path = destination / file.name
        with path.open("xb") as writer:
            writer.write(raw)
    config = destination / "controller.json"
    if hashlib.sha256(config.read_bytes()).hexdigest() != expected_sha:
        raise ValueError("ControllerConfigHashMismatch")
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--access-uid")
    parser.add_argument("--host-inputs-sha")
    parser.add_argument("--prepare-s1", action="store_true")
    parser.add_argument("--executor-review")
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--config-sha256", required=True)
    parser.add_argument("--source-sha256", required=True)
    parser.add_argument("--native-frame-sha256")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        source = Path(__file__).with_name("runtime_first_serving.py").read_bytes()
        if (
            str(UUID(args.attempt)) != args.attempt
            or hashlib.sha256(source).hexdigest() != args.source_sha256
            or not INSTALLED_CODE_PINS
            or (
                args.native_frame_sha256 is not None
                and args.native_frame_sha256 != INSTALLED_CODE_PINS["frame"]
            )
        ):
            raise ValueError("ControllerAttemptInvalid")
        config = stage_inputs(args.input, args.private, args.config_sha256)
        if args.access_uid:
            metadata = json.loads((args.private / "access.json").read_bytes())
            if not (
                str(UUID(args.access_uid)) == args.access_uid == metadata["secret_uid"]
                and json.loads(config.read_bytes()).get("access_secret_uid") == args.access_uid
            ):
                raise ValueError("ControllerAccessBindingChanged")
        if args.executor_review:
            configured = json.loads(config.read_bytes())
            if configured["node_identity_release"]["executor_review"] != json.loads(
                args.executor_review
            ):
                raise ValueError("ControllerExecutorReviewMismatch")
        if args.host_inputs_sha:
            from scripts.runtime_host_input_records import verify_projected

            access = json.loads((args.private / "access.json").read_bytes())
            if not args.access_uid or access["request_uid"] != json.loads(config.read_bytes()).get(
                "s1_request_uid"
            ):
                raise ValueError("ControllerHostRequestMismatch")
            verify_projected(args.private, args.host_inputs_sha)
        attempt = args.evidence_root / args.attempt
        # A replacement Pod must never reopen the same original session.
        create_private_directory(attempt)
        fd = os.open(args.evidence_root, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        os.execv(
            sys.executable,
            [
                sys.executable,
                "-B",
                "-m",
                "scripts.run_original_native_operator",
                "--stdin",
                "--cluster-network",
                *(["--host-inputs-sha", args.host_inputs_sha] if args.host_inputs_sha else []),
                *(["--prepare-s1"] if args.prepare_s1 else []),
                "--config",
                str(config),
                "--config-sha256",
                args.config_sha256,
                "--directory",
                str(attempt / "evidence"),
            ],
        )
    except (OSError, ValueError):
        raise SystemExit("RuntimeControllerStartupRejected") from None


if __name__ == "__main__":
    main()
