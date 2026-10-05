"""Original program before Task.Create; image verification AFTER original mount.

Not a mounter, native grant, authority or new custody. The original task service
mounts its own System rootfs. Only the held authenticated BinaryName caller may
materialize these original inputs, before the SAME handoff/factory/claim.
"""

import os
import stat
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from gpu_platform_agent import runtime_cri_inputs as inputs
from gpu_platform_agent.runtime_image import MAX_BYTES
from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened
from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime, RuntimeTarget
from gpu_platform_agent.strict_json import decode_json


@dataclass(frozen=True, repr=False)
class DeferredCRIInputs:
    target: RuntimeTarget
    program: ServingProgram
    archive: str
    bundle: str
    bundle_pin: DirectoryPin
    remote: RuntimePermissionRemote
    creation_lease: Callable[[RuntimeTarget], Any]
    current_reader: Callable[[RuntimeTarget, str], CurrentRuntime]
    clock: Callable[[], datetime]
    archive_pin: tuple
    membership: OriginalMemberGraph | None
    _identity: tuple

    def __repr__(self):
        return "DeferredCRIInputs()"

    def _current(self):
        inputs.check(
            self._identity
            == (
                self.target.sha256,
                self.program.sha256,
                self.archive,
                self.bundle,
                self.bundle_pin,
                self.remote,
                self.creation_lease,
                self.current_reader,
                self.clock,
                self.archive_pin,
                self.membership,
                os.getpid(),
            )
        )
        self.admission_current()
        inputs.original_current(
            self.target,
            self._identity[0],
            self._identity[-1],
            self.bundle,
            self.bundle_pin,
            self.current_reader,
            self.clock,
        )
        with opened(self.archive, directory=False) as fd:
            inputs.check(file_identity(os.fstat(fd)) == self.archive_pin)

    def admission_current(self):
        """Same typed graph through FIRST factory only, never an Owned gate."""
        inputs.check(self.membership is self._identity[-2])
        if self.membership is not None:
            inputs.check(
                type(self.membership) is OriginalMemberGraph
                and self.membership.target is self.target
                and self.membership.attempted
                and self.membership.receipt is not None
            )
            self.membership.current()

    def bind(self, target, handoff, factory):
        """Original installer inputs only; no incoming request-selected plan."""
        inputs.check(target is self.target)
        inputs.check(
            handoff["directory"] == self.bundle and handoff["directory_pin"] == self.bundle_pin
        )
        inputs.check(not handoff.keys() & {"program", "image"})
        inputs.check(factory["creation_lease"] is self.creation_lease is handoff["creation_lease"])
        inputs.check(factory["permission_remote"] is self.remote)
        inputs.check(
            factory["current_reader"] is self.current_reader and factory["clock"] is self.clock
        )
        self._current()

    def materialize(self, caller_scope):
        """After caller authentication/mount, still BEFORE hardening/claim.

        No lease is held while waiting for native Task.Create on another thread.
        This method runs on its original authenticated worker and reacquires the
        SAME nested creator lease. Failed/uncertain genesis is never retried by
        the original first authorizer/control/hook.
        """
        from gpu_platform_agent.runtime_cri_peer import CRICallerScope

        try:
            inputs.check(type(caller_scope) is CRICallerScope)
            inputs.check(caller_scope.call.operation == "create")
            inputs.check(caller_scope.call.container_id == self.target.container_id)

            def guarded():
                caller_scope()
                # Hash the ORIGINAL shim's mounted view, not an identical stale
                # tree visible from another namespace. Per-thread, no setns.
                view = os.stat("/proc/thread-self/ns/mnt")
                inputs.check((view.st_dev, view.st_ino) == caller_scope.parent.namespaces[0])
                self._current()

            with self.creation_lease(self.target):
                guarded()

                def current(target, operation):
                    guarded()
                    return self.current_reader(target, operation)

                ready = inputs.prepare(
                    self.target,
                    remote=self.remote,
                    creation_lease=self.creation_lease,
                    current_reader=current,
                    clock=self.clock,
                    runtime_environment=decode_json(
                        self.program.runtime_environment_json.encode(), "runtime env"
                    ),
                    archive=self.archive,
                    root=self.bundle + "/rootfs",
                    bundle=self.bundle,
                    bundle_pin=self.bundle_pin,
                )
                inputs.check(ready.program.sha256 == self.program.sha256)
                ready.image.current()
                guarded()
                return ready.program, ready.image
        except Exception:
            raise inputs.CRIInputsError() from None


def capture(
    target,
    *,
    remote,
    creation_lease,
    current_reader,
    clock,
    runtime_environment,
    archive,
    bundle,
    bundle_pin,
    membership=None,
):
    """Original daemon metadata stage; NEVER inspect/mount empty future rootfs."""
    try:
        inputs.check(type(target) is RuntimeTarget and target.binding.runtime_class is not None)
        inputs.check(type(remote) is RuntimePermissionRemote and type(bundle_pin) is DirectoryPin)
        inputs.check(all(callable(p) for p in (creation_lease, current_reader, clock)))
        inputs.check(type(archive) is str and type(bundle) is str)
        target_sha, pid = target.sha256, os.getpid()

        def current():
            if membership is not None:
                inputs.check(
                    type(membership) is OriginalMemberGraph
                    and membership.target is target
                    and membership.attempted
                    and membership.receipt is not None
                )
                membership.current()
            inputs.original_current(
                target, target_sha, pid, bundle, bundle_pin, current_reader, clock
            )

        with creation_lease(target):
            current()
            with opened(archive, directory=False) as fd:
                info = os.fstat(fd)
                inputs.check(
                    stat.S_ISREG(info.st_mode)
                    and info.st_nlink == 1
                    and 0 < info.st_size <= MAX_BYTES
                )
                pin = file_identity(info)
            program = remote.prepare_program(target, runtime_environment, current=current)
            result = DeferredCRIInputs(
                target,
                program,
                archive,
                bundle,
                bundle_pin,
                remote,
                creation_lease,
                current_reader,
                clock,
                pin,
                membership,
                (
                    target.sha256,
                    program.sha256,
                    archive,
                    bundle,
                    bundle_pin,
                    remote,
                    creation_lease,
                    current_reader,
                    clock,
                    pin,
                    membership,
                    pid,
                ),
            )
            result._current()
            return result
    except Exception:
        raise inputs.CRIInputsError() from None
