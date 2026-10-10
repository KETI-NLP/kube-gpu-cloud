"""Prepare offline user LWS images and intent; never admit or execute a workload.

No downloads, extraction, cluster/DB access, UID invention, permission changes,
source registration or accounting. Keep the caller's raw documents and reuse
the existing policy planner and full OCI config/layer/tree verifier. A policy
snapshot and these artifacts are not current operator or runtime authority.
"""

import argparse
import hashlib
import json
import os
import sys
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval  # noqa: E402
from gpu_platform_agent.scoped_runc import (  # noqa: E402
    DirectoryPin,
    file_bytes,
    file_identity,
    opened,
)
from gpu_platform_agent.strict_json import decode_json  # noqa: E402
from gpu_platform_agent.user_workloads import policy_digest  # noqa: E402
from gpu_platform_contracts.user_serving import UserServingDraft, serving_plan  # noqa: E402
from gpu_platform_contracts.workloads import PolicySnapshot  # noqa: E402
from gpu_platform_evidence import canonical  # noqa: E402

from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    _private_output_directory,
    _write_new,
)

CONTRACT = "gpu-platform-user-serving-offline-images/v1"
MAX_DOCUMENT = 1_048_576
CHUNK = 1_048_576


def check(condition):
    if not condition:
        raise ValueError("UserServingOfflineImagesRejected")


def _current(path, fd, pin):
    check(file_identity(os.fstat(fd)) == pin)
    with opened(str(path), directory=False) as current:
        check(file_identity(os.fstat(current)) == pin)


def _copy(source, destination, maximum):
    """Copy only the retained regular input FD; keep partial output on failure."""
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    head, count = hashlib.sha256(), 0
    try:
        os.lseek(source, 0, os.SEEK_SET)
        while raw := os.read(source, CHUNK):
            head.update(raw)
            count += len(raw)
            check(count <= maximum)
            view = memoryview(raw)
            while view:
                written = os.write(fd, view)
                check(written > 0)
                view = view[written:]
        os.fsync(fd)
    finally:
        os.close(fd)
    return head.hexdigest(), count


def prepare(output, draft_file, policy_file, archives, *, now=None):
    """A fresh output only; failure/restart never overwrites or adopts partial work."""
    now = now or datetime.now(UTC)
    with ExitStack() as stack:
        documents, inputs = {}, []
        for name, path in (("draft", draft_file), ("policy", policy_file)):
            fd = stack.enter_context(opened(str(path), directory=False))
            pin = file_identity(os.fstat(fd))
            raw = file_bytes(fd, MAX_DOCUMENT)
            _current(path, fd, pin)
            documents[name] = raw
            inputs.append((path, fd, pin))
        draft = UserServingDraft.model_validate(decode_json(documents["draft"], CONTRACT))
        policy = PolicySnapshot.model_validate(decode_json(documents["policy"], CONTRACT))
        plan = serving_plan(draft, policy, now=now)
        wanted = {image.architecture: image.reference for image in draft.spec.images}
        check(type(archives) is dict and set(archives) == set(wanted))
        approvals = {}
        for architecture, reference in sorted(wanted.items()):
            path = archives[architecture]
            fd = stack.enter_context(opened(str(path), directory=False))
            pin = file_identity(os.fstat(fd))
            approval = SandboxImageApproval.from_archive(str(path), reference, architecture)
            check(approval.archive_pin == pin and pin[2] == os.getuid() and not pin[3] & 0o077)
            approvals[architecture] = (approval, fd, pin)
            inputs.append((path, fd, pin))
        for path, fd, pin in inputs:
            _current(path, fd, pin)
        # No output is created for an invalid policy/image/document.
        output = Path(output)
        with opened(str(output.parent), directory=True):
            root = _private_output_directory(output)
        root_pin = DirectoryPin.capture(str(root))
        outputs = []

        def retain(path):
            fd = stack.enter_context(opened(str(path), directory=False))
            outputs.append((path, fd, file_identity(os.fstat(fd))))

        def current():
            with opened(str(root), directory=True) as fd:
                root_pin.matches(fd)
            for path, fd, pin in inputs + outputs:
                _current(path, fd, pin)

        files, images = {}, []
        for name, raw in documents.items():
            current()
            leaf = name + ".json"
            _write_new(root / leaf, raw, 0o600)
            retain(root / leaf)
            files[leaf] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        for architecture, (approval, fd, pin) in approvals.items():
            current()
            leaf = architecture + ".tar"
            checksum, size = _copy(fd, root / leaf, pin[5])
            check(size == pin[5])
            current()
            copied = SandboxImageApproval.from_archive(
                str(root / leaf), approval.reference, architecture
            )
            check(
                (copied.manifest_sha256, copied.config_sha256, copied.tree_sha256, copied.config)
                == (
                    approval.manifest_sha256,
                    approval.config_sha256,
                    approval.tree_sha256,
                    approval.config,
                )
            )
            retain(root / leaf)
            files[leaf] = {"sha256": checksum, "bytes": size}
            images.append(
                {
                    "architecture": architecture,
                    "archive": leaf,
                    "reference": approval.reference,
                    "manifest_sha256": copied.manifest_sha256,
                    "config_sha256": copied.config_sha256,
                    "tree_sha256": copied.tree_sha256,
                }
            )
        current()
        value = {
            "contract": CONTRACT,
            "state": "OfflineImagesVerifiedNotAdmitted",
            "files": files,
            "images": images,
            "revision_sha256": plan["revision_sha256"],
            "options_sha256": plan["options_sha256"],
            "policy_sha256": policy_digest(policy.model_dump(mode="json")),
            "execution_enabled": False,
            "reservation_created": False,
            "current_policy_verified": False,
            "native_authority_verified": False,
        }
        # Last durable marker only; existing/partial output is never a replay.
        _write_new(root / "manifest.json", canonical(value) + b"\n", 0o600)
        current()
        with opened(str(root), directory=True) as fd:
            root_pin.matches(fd)
            os.fsync(fd)
        return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draft", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--image", action="append", required=True, metavar="ARCH=PRIVATE_OCI_TAR")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        images = {}
        for entry in args.image:
            architecture, path = entry.split("=", 1)
            check(architecture in {"amd64", "arm64"} and architecture not in images)
            images[architecture] = Path(path)
        value = prepare(args.output, args.draft, args.policy, images)
    except Exception:
        # Pydantic/archive failures can embed private argv/env/paths. No traceback.
        parser.exit(
            1, "UserServingOfflineImagesRejected; retain partial output; use a new output.\n"
        )
    print(
        json.dumps(
            {
                key: value[key]
                for key in ("contract", "state", "execution_enabled", "reservation_created")
            }
            | {"images_verified": len(value["images"])},
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
