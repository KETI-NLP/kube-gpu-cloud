"""Original program/image inputs for the same pre-native CRI handoff.

Original creator lease/current/bundle are mandatory. Reads existing central
program policy and already unpacked offline image; never extracts/pulls/rewrites,
creates custody/authority, or adopts a warm bundle. Native/central accounting
still belong to the same existing handoff/factory/owner/journal.
"""

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from gpu_platform_evidence import digest
from gpu_platform_evidence.runtime_allocation import INTENT

from gpu_platform_agent.runtime_image import ImageRootfs
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.scoped_runc import DirectoryPin, opened
from gpu_platform_agent.scoped_runtime_guard import (
    CurrentRuntime,
    RuntimeTarget,
    aware,
    validate_current,
)
from gpu_platform_agent.strict_json import decode_json


class CRIInputsError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIInputsRejected")


def check(value):
    if not value:
        raise CRIInputsError()


def original_current(target, target_sha, pid, bundle, bundle_pin, current_reader, clock):
    check(os.getpid() == pid and target.sha256 == target_sha)
    check(target.allocation_binding_profile == INTENT and target.spec_sha256 == "0" * 64)
    check(type(bundle) is str and bundle.rsplit("/", 1)[-1] == target.container_id)
    with opened(bundle, directory=True) as fd:
        bundle_pin.matches(fd)
        for name in ("initial-custody.json", "init.pid"):
            try:
                os.stat(name, dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise CRIInputsError()  # Restore original bootstrap, never prepare again.
    state = current_reader(target, "create")
    now = aware(clock())
    validate_current(state, target, launch=False, now=now)
    check(state.scope == target.scope)
    check(
        target.binding.issued_at
        <= now
        < min(target.start_before, target.binding.expires_at, target.binding.deadline)
    )


@dataclass(frozen=True, repr=False)
class PreparedCRIInputs:
    target: RuntimeTarget
    program: ServingProgram
    image: ImageRootfs
    bundle: str
    bundle_pin: DirectoryPin
    remote: RuntimePermissionRemote = field(repr=False)
    creation_lease: Callable[[RuntimeTarget], Any] = field(repr=False)
    current_reader: Callable[[RuntimeTarget, str], CurrentRuntime] = field(repr=False)
    clock: Callable[[], datetime] = field(repr=False)
    _identity: tuple = field(repr=False)

    def __repr__(self):
        return "PreparedCRIInputs()"  # No private argv/environment/Secret values.

    def _current(self):
        check(
            self._identity
            == (self.target.sha256, self.program.sha256, digest(self.image.record()), os.getpid())
        )
        original_current(
            self.target,
            self._identity[0],
            self._identity[3],
            self.bundle,
            self.bundle_pin,
            self.current_reader,
            self.clock,
        )

    def current(self):
        """Preparation-only recheck; NOT recovery, a grant or native admission."""
        try:
            with self.creation_lease(self.target):
                self._current()
                self.image.current()
                other = self.remote.prepare_program(
                    self.target,
                    decode_json(self.program.runtime_environment_json.encode(), "runtime env"),
                    current=self._current,
                )
                check(other.sha256 == self.program.sha256)
                self.image.current()  # Never carry image contents across central I/O.
                self._current()
                return self
        except Exception:
            raise CRIInputsError() from None


def prepare(
    target,
    *,
    remote,
    creation_lease,
    current_reader,
    clock,
    runtime_environment,
    archive,
    root,
    bundle,
    bundle_pin,
):
    """Original post-activation creator inputs; no incoming request enrollment.

    Bundle/rootfs/lease/current and runtime env are installer/manager inputs.
    Central returns its original draft; neither OCI args nor caller image names
    select it. Same ImageRootfs verifies the original digest/architecture/tree.
    Return program/image for SAME handoff_bundle/create_cri_node. The first
    factory STILL checks final custody/current native/central rights before claim.
    """
    try:
        check(type(target) is RuntimeTarget and type(remote) is RuntimePermissionRemote)
        check(type(bundle_pin) is DirectoryPin and callable(creation_lease))
        check(callable(current_reader) and callable(clock))
        check(target.allocation_binding_profile == INTENT and target.spec_sha256 == "0" * 64)
        check(type(bundle) is str and bundle.rsplit("/", 1)[-1] == target.container_id)
        target_sha, pid = target.sha256, os.getpid()

        def current():
            original_current(target, target_sha, pid, bundle, bundle_pin, current_reader, clock)

        with creation_lease(target):
            current()
            program = remote.prepare_program(target, runtime_environment, current=current)
            image = ImageRootfs.prepare(
                archive,
                reference=program.binding(target),
                architecture=target.binding.nodes[target.rank].architecture,
                root=root,
            )
            current()
            result = PreparedCRIInputs(
                target,
                program,
                image,
                bundle,
                bundle_pin,
                remote,
                creation_lease,
                current_reader,
                clock,
                (target.sha256, program.sha256, digest(image.record()), pid),
            )
            result.current()
            return result
    except Exception:
        raise CRIInputsError() from None
