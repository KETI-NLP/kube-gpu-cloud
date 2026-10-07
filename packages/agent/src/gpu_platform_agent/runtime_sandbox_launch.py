"""Installer-owned CPU launch inputs on existing precreate/control/launch owner.

No listener binding, discovery, key/provider/journal or image/spec generation.
Original member accepts endpoint metadata and supplies its retained creator.
"""

import os
import threading
import time
from dataclasses import dataclass, field

from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_cri_control import PreCreateControl
from gpu_platform_agent.runtime_cri_launch import OriginalLaunch
from gpu_platform_agent.runtime_cri_launch_owner import OriginalLaunchOwner
from gpu_platform_agent.runtime_daemon_supply import check
from gpu_platform_agent.runtime_sandbox_cni import OriginalSandboxCNI
from gpu_platform_agent.runtime_sandbox_inputs import capture, validate_factory
from gpu_platform_agent.runtime_sandbox_installation import OriginalSandboxInstaller
from gpu_platform_agent.runtime_sandbox_oci import SandboxOCIApproval


@dataclass(frozen=True, repr=False)
class OriginalSandboxLaunchInputs:
    factory: dict
    archive: str
    reference: str
    image_config: bytes
    expected_spec_sha256: str | SandboxOCIApproval
    network_namespace: str | OriginalSandboxCNI
    cpu_milli: int
    memory_bytes: int
    caller_executable_sha256: str
    argv_prefix: tuple
    native_inputs: tuple
    launch_inputs: tuple
    launch_root: str
    workers: int = 4
    _identity: tuple = field(init=False)

    def __repr__(self):
        return "OriginalSandboxLaunchInputs()"

    def __post_init__(self):
        validate_factory(self.factory)
        from gpu_platform_agent.runtime_cri import CRINativeOptions
        from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation

        p = self.factory["preparation"]
        check(type(p) is OriginalSandboxMemberPreparation and p.pid == os.getpid())
        check(self.factory["creation_lease"] is p.creation_lease)
        check(type(self.factory["cri"]) is CRINativeOptions)
        check(
            callable(self.factory["current_reader"])
            or type(self.factory["current_reader"]) is OriginalSandboxInstaller
        )
        check(callable(self.factory["clock"]))
        if type(self.expected_spec_sha256) is SandboxOCIApproval:
            self.expected_spec_sha256.declared(
                p,
                image_config=self.image_config,
                network_namespace=self.network_namespace,
                cpu_milli=self.cpu_milli,
                memory_bytes=self.memory_bytes,
                deadline_anchor_sha256=self.factory.get("deadline_anchor_sha256"),
                archive=self.archive,
                reference=self.reference,
            )
        else:
            sha(self.expected_spec_sha256)
        sha(self.caller_executable_sha256)
        check(type(self.argv_prefix) is tuple and 0 < len(self.argv_prefix) <= 8)
        check(type(self.native_inputs) is type(self.launch_inputs) is tuple)
        check(len(self.native_inputs) == len(self.launch_inputs) == 4)
        check(type(self.workers) is int and 1 <= self.workers <= 32)
        object.__setattr__(self, "factory", dict(self.factory))
        object.__setattr__(self, "_identity", self.identity())

    def identity(self):
        return (
            dict(self.factory),
            self.archive,
            self.reference,
            self.image_config,
            self.expected_spec_sha256.identity()
            if type(self.expected_spec_sha256) is SandboxOCIApproval
            else self.expected_spec_sha256,
            self.network_namespace,
            self.cpu_milli,
            self.memory_bytes,
            self.caller_executable_sha256,
            self.argv_prefix,
            self.native_inputs,
            self.launch_inputs,
            self.launch_root,
            self.workers,
            os.getpid(),
        )

    def current(self, member):
        check(self.identity() == self._identity)
        if type(self.expected_spec_sha256) is SandboxOCIApproval:
            self.expected_spec_sha256.current()
        validate_factory(self.factory)
        check(self.factory["preparation"] is member.preparation)
        check(self.factory["creation_lease"] is member.preparation.creation_lease)

    def prepare(self, member, approved):
        """Metadata publication ONLY; first authenticated worker does genesis."""
        self.current(member)
        spec_sha256 = (
            self.expected_spec_sha256.resolve(member.target, member.preparation)
            if type(self.expected_spec_sha256) is SandboxOCIApproval
            else self.expected_spec_sha256
        )
        endpoint = member.endpoint_reader()
        factory = dict(self.factory)
        installer = factory["current_reader"]
        original = None
        if type(installer) is OriginalSandboxInstaller:
            # Original Connect is held before Task.Create and before resolving
            # the reader. Neither an incoming first caller nor metadata alone
            # supplies an installation identity.
            original = member.held.enter_context(endpoint.scope())
            reader = installer.resolve(member.target, member.preparation, original, spec_sha256)
            member.held.callback(reader.close_unbound)
            factory["current_reader"] = reader
            validate_factory(factory)
        handoff = dict(
            directory=endpoint.bundle,
            directory_pin=endpoint.bundle_pin,
            creation_lease=member.preparation.creation_lease,
        )
        plan = capture(
            member.target,
            member.preparation,
            archive=self.archive,
            reference=self.reference,
            image_config=self.image_config,
            expected_spec_sha256=spec_sha256,
            network_namespace=(
                self.expected_spec_sha256.network_path(member.target.container_id)
                if type(self.expected_spec_sha256) is SandboxOCIApproval
                else self.network_namespace
            ),
            cpu_milli=self.cpu_milli,
            memory_bytes=self.memory_bytes,
            bundle=endpoint.bundle,
            bundle_pin=endpoint.bundle_pin,
            current_reader=factory["current_reader"],
            clock=self.factory["clock"],
            deadline_anchor_sha256=self.factory.get("deadline_anchor_sha256"),
            deadline_naming=(
                self.expected_spec_sha256.deadline_naming
                if type(self.expected_spec_sha256) is SandboxOCIApproval
                else "receipt-v1"
            ),
            user_policy=(
                self.expected_spec_sha256.user_policy
                if type(self.expected_spec_sha256) is SandboxOCIApproval
                else None
            ),
        )
        if original is None:
            original = member.held.enter_context(endpoint.scope())  # BEFORE Task.Create mutex.
        member.original, member.plan = original, plan
        listener, path, parent_pin, socket_pin = self.native_inputs
        member.control = PreCreateControl(
            endpoint,
            self.caller_executable_sha256,
            self.argv_prefix,
            target=member.target,
            handoff=handoff,
            factory=factory,
            listener=listener,
            path=path,
            parent_pin=parent_pin,
            socket_pin=socket_pin,
            workers=self.workers,
            group_origin=original,
            input_plan=plan,
        )
        listener, path, parent_pin, socket_pin = self.launch_inputs
        member.owner = OriginalLaunchOwner(
            OriginalLaunch(member.control, approved),
            listener,
            path,
            parent_pin,
            socket_pin,
            creator=member.creator,
            workers=self.workers,
        )
        member.owner.publish(member.namespace, root=self.launch_root)

    def serve(self, member):
        # Same creator lease is NOT held while native/first worker is awaited.
        member.thread = threading.Thread(target=member._serve)
        member.thread.start()
        until = time.monotonic() + 5
        while not member.owner.accept_ready.is_set():
            check(member.thread.is_alive() and not member.errors and time.monotonic() < until)
            member.stop.wait(0.001)
        member.current()
