"""Original GPU pre-store bytes on the SAME execution/creator/central path.

No member construction, store write, live allocation, fence, native authority,
new journal/key or accountant. Accepted store and existing full handoff remain
mandatory. Failed/lost first attempts must retain this original installation.
"""

import hashlib
import os

from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_wire import bind_create_template

from gpu_platform_agent.gpu_device_spec import GPUSpec
from gpu_platform_agent.runtime_gpu_host_assembly import _snapshot
from gpu_platform_agent.runtime_member_requests import pod_view, validate_requests
from gpu_platform_agent.runtime_provision import render_original_gpu_oci, resolved_environment
from gpu_platform_agent.runtime_sandbox_user import SandboxUserPolicy
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_deadline import DeadlinePlan


class GPUOCIError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalGPUOCIRejected")


def check(value):
    if not value:
        raise GPUOCIError()


class OriginalGPUOCIApproval:
    def __init__(self, execution):
        from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease
        from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
        from gpu_platform_agent.runtime_sandbox_cni import OriginalSandboxCNI
        from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval
        from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation

        try:
            check(type(execution) is OriginalGPUHostExecution)
            execution.current()
            check(type(execution.gpu_lease) is OriginalGPUPlanCreationLease)
            check(type(execution.application_image) is SandboxImageApproval)
            check(type(execution.preparation) is OriginalSandboxMemberPreparation)
            check(type(execution.network) is OriginalSandboxCNI)
            self.execution, self.pid = execution, os.getpid()
            self.member_sha256 = execution.gpu_lease.sha256
            self.pin = self.identity()
            self.current()
        except Exception:
            raise GPUOCIError() from None

    def __repr__(self):
        return "OriginalGPUOCIApproval()"

    def identity(self):
        e = self.execution
        return _snapshot(
            (
                self.pid,
                e,
                e.target.record(),
                e.raw,
                e.gpu_lease,
                self.member_sha256,
                e.preparation,
                e.network,
                e.application_image,
                e.application_image.identity(),
                e.remote,
                e.upstream,
                e.value["gpu"],
                e.value["native"]["anchor_sha256"],
            )
        )

    def current(self):
        check(self.pid == os.getpid() and self.pin == self.identity())
        e = self.execution
        e.current()
        check(e.gpu_lease.sha256 == self.member_sha256)
        check(self.pin == self.identity())

    def mount_inputs(self, target, base):
        """Same retained original Pod FDs, never mutate installer mount policy."""
        self.current()
        e = self.execution
        if "native_pod_mounts" not in e.value["rpc"]:
            return dict(mounts=base)
        from gpu_platform_agent.runtime_pod_mounts import OriginalPodMounts

        check(type(e.pod_mounts) is OriginalPodMounts)
        check(e.pod_mounts.execution is e)
        mounts = e.pod_mounts.compose(base)
        e.pod_mounts.check(target, mounts)
        return dict(mounts=mounts, pod_mounts=e.pod_mounts)

    def original(self, plan, target, intent, network, image, user, create):
        """Only the currently active original Create RPC may ask for these bytes.

        The RuntimeTarget here is metadata, NOT bound into the GPU/native lease.
        The existing plan target lease serializes this callback. Full CRI bytes,
        fresh actual Pod projection, central program/environment, original image
        and already bound CPU CNI are checked again on every exact replay.
        """
        from gpu_platform_agent.runtime_daemon_enrollment import OriginalDaemonMemberPlan
        from gpu_platform_agent.runtime_gpu_create_rpc import OriginalGPUCreateRPC
        from gpu_platform_agent.runtime_gpu_host_execution import _rpc_policy
        from gpu_platform_agent.runtime_gpu_host_member import OriginalGPUHostMemberBuilder

        try:
            self.current()
            e = self.execution
            lease = e.gpu_lease
            check(type(plan) is OriginalDaemonMemberPlan and plan.producer is self)
            check(
                plan.creation_lease is lease and type(plan.builder) is OriginalGPUHostMemberBuilder
            )
            check(e.gpu.plan is plan and e.gpu.assembly is plan.builder.builder)
            check(
                not plan.attempted and plan.receipt is plan.target is None and lease._bound is None
            )
            client = lease._create_rpc
            check(type(client) is OriginalGPUCreateRPC and client.plan is plan and client.attempted)
            check(lease._created is None and lease.owner.active_member == lease.sha256)
            check(lease.owner.active_thread is not None)
            check(type(create) is dict and set(create) == {"request_sha256"})
            check(create["request_sha256"] == client.request_sha256)
            check(
                client.request
                == bind_create_template(
                    e.create_template(),
                    sandbox_id=client.sandbox_id,
                    **_rpc_policy(e.target, e.sandbox_wire()),
                )
            )
            check(client.sandbox_request == e.sandbox_wire())
            check(client.sandbox_id == e.sandbox_target.container_id == e.network.container_id)
            client.current()
            e.preparation.current()
            check(canonical(network) == e.network.receipt)
            path = e.network.bound_path(client.sandbox_id)
            e.application_image.original(image)
            config = decode_json(e.application_image.config, "original application image")
            image_config = config.get("config", {})
            check(type(image_config) is dict)
            SandboxUserPolicy(
                self.member_sha256,
                image_config.get("User", ""),
                target.binding.run_as_user,
                target.binding.run_as_group,
                (),
            ).original(user)
            name = e.value["rpc"]["pod_name"]
            before = decode_json(e.preparation.observed_pod(name), "original GPU Create Pod")
            validate_requests(
                e.target,
                e.preparation.prepared,
                before,
                e.sandbox_wire(),
                e.create_template(),
                e.value["gpu"]["runtime_environment"],
                api=e.upstream,
                application_image=e.application_image,
                kubelet_annotations=e.value["rpc"].get("kubelet_annotations"),
            )
            program = e.remote.prepare_program(
                target, e.value["gpu"]["runtime_environment"], current=self.current
            )
            handoff = e.gpu.assembly.handoff
            check(handoff["api"] is e.upstream and handoff["network_namespace"] is e.network)
            mount_inputs = self.mount_inputs(target, handoff["mounts"])
            policy = GPUSpec.prepare(
                target,
                intent,
                handoff["mapping"],
                root="rootfs",
                mounts=mount_inputs["mounts"],
                network_namespace=path,
                program=program,
            )
            raw = render_original_gpu_oci(
                target,
                policy,
                DeadlinePlan(target, handoff["anchor_sha256"], gpu_managed=True),
                resolved_environment(e.upstream, target, program),
                **({"hostname": e.pod_mounts.hostname} if "pod_mounts" in mount_inputs else {}),
            )
            after = decode_json(e.preparation.observed_pod(name), "original GPU Create Pod")
            check(pod_view(before) == pod_view(after))
            check(
                e.network.bound_path(client.sandbox_id) == path
                and canonical(network) == e.network.receipt
            )
            e.application_image.original(image)
            client.current()
            self.current()
            check(len(raw) <= 32768)
            return raw
        except Exception:
            raise GPUOCIError() from None

    def expected_spec(self, plan, target, declared=None):
        """After accepted store: pin pre-store bytes for the existing full handoff."""
        self.current()
        check(plan.producer is self and plan.target is target and plan.attempted)
        check(plan.original_request == target.container_id and type(plan.original_bytes) is bytes)
        check(plan.creation_lease._bound is target)
        expected = hashlib.sha256(plan.original_bytes).hexdigest()
        check(declared is None or (type(declared) is str and declared == expected))
        return expected
