"""Current central/Pod metadata for the SAME original pre-CID enrollment.

No positive native provider, allocation, source, deadline, fence or return proof.
Final bundle handoff replaces this reader with existing InstalledGPUCurrent.
"""

import os

from gpu_platform_evidence import canonical

from gpu_platform_agent.runtime_daemon_enrollment import OriginalDaemonMemberPlan
from gpu_platform_agent.runtime_gpu_host_assembly import OriginalGPUHostMemberAssembly, _snapshot
from gpu_platform_agent.runtime_gpu_host_service import OriginalGPUHostService
from gpu_platform_agent.runtime_member_graph import validate_store_receipt
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime, RuntimeTarget
from gpu_platform_agent.strict_json import decode_json


def check(value):
    if not value:
        raise ValueError("OriginalGPUHostMetadataRejected")


class OriginalGPUHostMetadataCurrent:
    def __init__(self, assembly, target):
        check(type(assembly) is OriginalGPUHostMemberAssembly and type(target) is RuntimeTarget)
        assembly.current()
        service = assembly.lease.gpu_host_member_service
        check(type(service) is OriginalGPUHostService and service.assembly is assembly)
        plan = service.plan
        check(type(plan) is OriginalDaemonMemberPlan and plan.creation_lease is assembly.lease)
        check(plan.target is target and assembly.lease._bound is target)
        check(type(plan.receipt) is bytes and assembly.graph is not None)
        check(type(assembly.prepared) is PreparedRuntimeMember)
        self.assembly, self.target, self.service, self.plan = assembly, target, service, plan
        self.receipt, self.graph, self.prepared, self.pid = (
            plan.receipt,
            assembly.graph,
            assembly.prepared,
            os.getpid(),
        )
        self.pin = self._policy()
        self._original()

    def __repr__(self):
        return "OriginalGPUHostMetadataCurrent()"

    def _policy(self):
        return _snapshot(
            (
                self.assembly,
                self.target,
                self.target.record(),
                self.service,
                self.plan,
                self.receipt,
                self.graph,
                self.prepared,
                (self.prepared.target_sha256, self.prepared.member_json),
                self.pid,
            )
        )

    def _local(self):
        check(self.pid == os.getpid() and self.pin == self._policy())
        check(self.target.spec_sha256 == "0" * 64)
        check(self.service.assembly is self.assembly and self.service.plan is self.plan)
        check(self.assembly.lease.gpu_host_member_service is self.service)
        check(self.assembly.graph is self.graph and self.assembly.prepared is self.prepared)
        check(self.plan.target is self.target and self.plan.receipt == self.receipt)
        check(self.plan.attempted and not self.plan.closed)
        check(self.plan.pid == self.pid and self.plan.policy == self.plan._policy())
        check(self.plan.creation_lease is self.assembly.lease)
        check(self.graph.target is self.target and self.graph.prepared is self.prepared)
        check(self.graph.upstream is self.assembly.upstream)
        check(self.assembly.metadata_current in {None, self})

    def _original(self):
        self._local()  # Before inherited locks, host/central/Pod I/O.
        self.assembly.current()
        check(self.assembly.lease._bound is self.target)
        validate_store_receipt(self.target, decode_json(self.receipt, "original enrollment"))
        self._local()

    def __call__(self, target, operation):
        self._local()
        check(target is self.target and type(operation) is str and operation == "create")
        with self.assembly.lease.owner.metadata:
            self._original()
            fresh = self.assembly.remote.prepare_member(target, current=self._original)
            check(fresh.target_sha256 == self.prepared.target_sha256)
            check(canonical(fresh.record()) == canonical(self.prepared.record()))
            receipt = decode_json(self.receipt, "original enrollment")
            if self.graph.attempted:
                check(self.graph.receipt == self.receipt)
                self.graph.current()
            else:
                # Read SAME actual Pod graph before member constructor; no
                # invented receipt/accept, Ready/CID discovery or GPU authority.
                self.graph.before_enrollment(receipt)
            self._original()  # Recheck after central and Kubernetes I/O.
            return CurrentRuntime(
                target.sha256,
                target.scope,
                permission_current=True,  # Existing current central preparation.
                ownership_current=True,  # Existing actual original Pod graph.
                allocation_current=False,
                source_current=False,
                independent_deadline_current=False,
                launch_fenced=True,
            )
