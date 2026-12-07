"""Measure the installed execution images and retain their original in-process approvals."""

import json
import os

from gpu_platform_evidence import canonical

from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval
from gpu_platform_agent.scoped_runc import path_parts

LIMIT = 16384


def check(value):
    if not value:
        raise ValueError("OriginalKubeletImagePreparationRejected")


def image_inputs(value):
    value = json.loads(canonical(value))
    check(type(value) is dict and set(value) == {"sandbox", "application"})
    check(len(canonical(value)) <= LIMIT // 2)
    for row in value.values():
        check(type(row) is dict and set(row) == {"archive", "reference", "architecture"})
        path_parts(row["archive"])
        check(type(row["reference"]) is str and "@sha256:" in row["reference"])
        check(row["architecture"] in {"amd64", "arm64"})
    return value


class PreparedExecutionImages:
    """Read-only local preparation, never deserialize/fork/rebase this object."""

    def __init__(self, value):
        self.pid = os.getpid()
        self.raw = canonical(image_inputs(value))
        self.images = {
            role: SandboxImageApproval.from_archive(**row)
            for role, row in json.loads(self.raw).items()
        }
        self.original = tuple(self.images.items())
        self.policy = self.pid, self.raw, tuple((role, id(image)) for role, image in self.original)
        self.current()

    def current(self):
        check(self.pid == os.getpid())  # Before inherited objects/locks/IO.
        check(
            self.policy
            == (self.pid, self.raw, tuple((role, id(image)) for role, image in self.original))
        )
        check(tuple(self.images) == tuple(role for role, _ in self.original))
        for role, image in self.original:
            check(self.images[role] is image)
            check(type(image) is SandboxImageApproval)
            row = json.loads(self.raw)[role]
            check(
                (image.archive, image.reference, image.architecture)
                == tuple(row[k] for k in ("archive", "reference", "architecture"))
            )
            image.current()

    def image(self, role, archive, reference, architecture):
        self.current()
        check(role in self.images)
        image = self.images[role]
        check(
            (archive, reference, architecture)
            == (image.archive, image.reference, image.architecture)
        )
        return image  # SAME object; no transcript/digest substitutes.

    def measurements(self):
        """Report the two locally verified OCI archives without exporting their handles."""
        self.current()
        return {
            role: {
                "reference": image.reference,
                "architecture": image.architecture,
                "manifest_sha256": image.manifest_sha256,
                "config_sha256": image.config_sha256,
                "tree_sha256": image.tree_sha256,
            }
            for role, image in self.original
        }
