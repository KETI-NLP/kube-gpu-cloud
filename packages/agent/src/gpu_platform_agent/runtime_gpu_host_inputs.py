"""Original host installation inputs, not a metadata/native positive provider.

Declared BEFORE pinned member construction. Final spec and original shim arrive
only through the SAME accepted handoff; create the existing concrete GPU reader
BEFORE first node/bootstrap. Retain uncertain attempts, never edit member maps.
"""

import os

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_allocation_head import (
    RuntimeAllocationHeadInputs,
    RuntimeAllocationHeadReader,
)
from gpu_platform_agent.runtime_creator_lease import (
    OriginalGPUCreationLease,
    OriginalGPUPlanCreationLease,
)
from gpu_platform_agent.runtime_gpu_current import GPUNativeInstallation, InstalledGPUCurrent
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from gpu_platform_agent.runtime_provision import InitialBundle
from gpu_platform_agent.scoped_runc import DirectoryPin, path_parts
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.systemd_private_manager import PrivateManagerPolicy


class GPUHostInputsError(ValueError):
    def __init__(self):
        super().__init__("OriginalGPUHostInputsRejected")


def check(value):
    if not value:
        raise GPUHostInputsError()


class OriginalGPUHostNativeInputs:
    def __init__(
        self,
        runtime,
        creation_lease,
        *,
        binary,
        binary_sha256,
        root,
        root_pin,
        manager,
        allocation_head_inputs=None,
    ):
        check(type(runtime) is OriginalGPUHostRuntime)
        check(type(creation_lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease})
        check(creation_lease.owner is runtime.owner)
        check(type(root_pin) is DirectoryPin and type(manager) is PrivateManagerPolicy)
        check(manager == runtime.host.manager.policy)
        path_parts(binary)
        path_parts(root)
        sha(binary_sha256)
        check(
            allocation_head_inputs is None
            or type(allocation_head_inputs) is RuntimeAllocationHeadInputs
        )
        self.allocation_head_inputs = allocation_head_inputs
        self.runtime, self.lease = runtime, creation_lease
        self.controller, self.manager = runtime.owner.creator_identity, manager
        self.binary, self.binary_sha256, self.root, self.root_pin = (
            binary,
            binary_sha256,
            root,
            root_pin,
        )
        self.pid = os.getpid()
        self.pin = self._policy()
        self.factory: dict | None = None
        self.target: RuntimeTarget | None = None
        self.target_pin: str | None = None
        self.origin: str | None = None
        self.factory_pin: tuple | None = None
        self.origin_pin: str | None = None
        self.remote_pin: tuple | None = None
        self.attempted = False
        self.attempted_pin = False
        self.installation: GPUNativeInstallation | None = None
        self.reader: InstalledGPUCurrent | None = None
        self.installation_pin: str | None = None
        self.reader_pin: InstalledGPUCurrent | None = None
        self.head_reader: RuntimeAllocationHeadReader | None = None
        self.head_reader_pin: RuntimeAllocationHeadReader | None = None
        self.current()

    def _policy(self):
        return (
            self.runtime,
            self.lease,
            self.controller,
            self.manager,
            self.binary,
            self.binary_sha256,
            self.root,
            self.root_pin,
            self.pid,
            (id(self.allocation_head_inputs), self.allocation_head_inputs),
        )

    def current(self):
        check(self.pid == os.getpid() and self.pin == self._policy())
        check(self.runtime.owner is self.lease.owner)
        check(self.controller == self.runtime.owner.creator_identity)
        check(self.manager == self.runtime.host.manager.policy)
        check((None if self.target is None else self.target.sha256) == self.target_pin)
        check(self.attempted is self.attempted_pin and self.reader is self.reader_pin)
        check(self.head_reader is self.head_reader_pin)
        if self.allocation_head_inputs is not None:
            self.allocation_head_inputs.current()
            if self.head_reader is not None:
                check(self.installation is not None)
                assert self.installation is not None
                self.allocation_head_inputs.matches(
                    self.head_reader, self.installation.target.sha256
                )
        check(
            (None if self.installation is None else digest(self.installation.record()))
            == self.installation_pin
        )
        check(self.origin == self.origin_pin)
        if self.factory is not None:
            check(tuple(sorted(self.factory.items())) == self.factory_pin)
            remote = self.factory["permission_remote"]
            check(remote.transport.server == self.origin)
            check((remote.transport, remote.transport.kind, remote.clock) == self.remote_pin)

    def check_factory(self, target, factory):
        from gpu_platform_agent.runtime_permission_reader import (
            RuntimePermissionRemote,
            permission_origin,
        )

        self.current()
        check(type(target) is RuntimeTarget and type(factory) is dict)
        if self.allocation_head_inputs is not None:
            check("head_reader" not in factory)  # Never pick between two source policies.
            check(
                self.allocation_head_inputs.remote.server
                == factory["permission_remote"].transport.server
            )
        check(target.spec_sha256 == "0" * 64)
        check(factory.get("gpu_native_inputs") is self)
        check(factory["creation_lease"] is self.lease)
        check(factory["gpu_host_runtime"] is self.runtime)
        check(
            (
                factory["binary"],
                factory["binary_sha256"],
                factory["runtime_root"],
                factory["root_pin"],
            )
            == (self.binary, self.binary_sha256, self.root, self.root_pin)
        )
        check(factory.get("os_reader") is None)  # No legacy TEST OS port at native stage.
        check(type(factory["permission_remote"]) is RuntimePermissionRemote)
        if self.factory is None:
            check(not self.attempted)
            self.factory, self.target, self.target_pin = dict(factory), target, target.sha256
            self.origin = factory["permission_remote"].transport.server
            permission_origin(self.origin)
            self.origin_pin = self.origin
            remote = factory["permission_remote"]
            check(remote.transport.kind in {"allocation", "release"})
            self.remote_pin = remote.transport, remote.transport.kind, remote.clock
            self.factory_pin = tuple(sorted(self.factory.items()))
        else:
            assert self.target is not None
            check(factory == self.factory and target.record() == self.target.record())
        self.current()

    def materialize(self, bundle, original_shim, factory):
        """Same original lease; one concrete reader, BEFORE any journal/claim.

        UID0/caps/kernel/OS validation belongs to existing GPUNativeInstallation
        and InstalledGPUCurrent, not metadata declarations or callbacks.
        """
        check(self.pid == os.getpid())
        with self.lease.owner.metadata:
            self.current()
            check(type(bundle) is InitialBundle and not self.attempted)
            check(self.factory is not None and self.target is not None)
            assert self.target is not None
            self.check_factory(self.target, factory)
            check(bundle.plan.gpu_managed and bundle.target.scope == self.runtime.host.plan.scope)
            check(
                bundle.target.record()
                == (self.target.record() | {"spec_sha256": bundle.target.spec_sha256})
            )
            self.lease._target(bundle.target)
            self.runtime.current()
            self.current()
            self.attempted = self.attempted_pin = True  # Before IO; never re-create after loss.
            self.installation = GPUNativeInstallation(
                self.controller,
                self.manager,
                bundle.target,
                self.binary,
                self.binary_sha256,
                self.root,
                self.root_pin,
                bundle.directory,
                bundle.directory_pin,
            )
            self.installation_pin = digest(self.installation.record())
            candidate = InstalledGPUCurrent(
                self.installation, self.runtime, self.lease, original_shim=original_shim
            )
            # Do not remember a replacement made during constructor OS I/O as
            # the new original. Close only the handle we acquired on rejection.
            try:
                self.current()
            except Exception:
                candidate.close()
                raise
            self.reader = self.reader_pin = candidate
            self.current()
            self.runtime.current()
            self.current()
            if self.allocation_head_inputs is not None:
                candidate_head = self.allocation_head_inputs.for_target(bundle.target)
                self.current()
                self.head_reader = self.head_reader_pin = candidate_head
                self.runtime.current()
                self.current()
            return self.reader
