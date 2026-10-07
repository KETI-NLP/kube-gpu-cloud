"""Native OS deadline linkage under runtime custody, not a deadline grant.

Production metadata must match the retained original plan and invocations. This
read-only gate does not create units or convert metadata into independent fence,
allocation, physical return or settlement authority. The separate current
provider must still establish independent deadline enforcement.
"""

import os

from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget, aware
from gpu_platform_agent.systemd_deadline import SystemdDeadlineReader, usec


class RuntimeDeadlineError(ValueError):
    def __init__(self):
        super().__init__("RuntimeNativeDeadlineRejected")


def check(value):
    if not value:
        raise RuntimeDeadlineError()


class RuntimeDeadlineGate:
    """Same original native plan and OS invocation pins, no lookup-based rebase."""

    def __init__(self, reader, *, service_invocation, timer_invocation, clock, kernel_custody=None):
        try:
            check(type(reader) is SystemdDeadlineReader and not reader.plan.diagnostic)
            check(callable(clock))
            for pin in (service_invocation, timer_invocation):
                check(
                    type(pin) is str
                    and len(pin) == 32
                    and all(c in "0123456789abcdef" for c in pin)
                    and pin != "0" * 32
                )
            check(service_invocation != timer_invocation)
            if kernel_custody is not None:
                from gpu_platform_agent.runtime_gpu_deadline_kernel import GPUDeadlineKernelCustody
                from gpu_platform_agent.runtime_sandbox_kernel import SandboxDeadlineKernelCustody

                check(
                    type(kernel_custody) in {SandboxDeadlineKernelCustody, GPUDeadlineKernelCustody}
                )
                check(
                    (type(kernel_custody) is GPUDeadlineKernelCustody)
                    == (type(reader.plan.target) is RuntimeTarget)
                )
                check(kernel_custody.reader is reader)
                check(kernel_custody.original.service_invocation == service_invocation)
                check(kernel_custody.original.timer_invocation == timer_invocation)
            self.kernel_custody = kernel_custody
            self.original_kernel_custody = kernel_custody
            self.reader, self.clock = reader, clock
            self.owner_pid = os.getpid()
            self.target_sha256, self.plan_sha256 = reader.plan.target.sha256, reader.plan.sha256
            self.service_invocation, self.timer_invocation = service_invocation, timer_invocation
        except Exception:
            raise RuntimeDeadlineError() from None

    def inspect(self, target):
        try:
            check(
                os.getpid() == self.owner_pid
                and type(target) in {RuntimeTarget, SandboxExecutionTarget}
            )
            check(target.sha256 == self.target_sha256)
            check(not self.reader.plan.diagnostic and self.reader.plan.sha256 == self.plan_sha256)
            before = aware(self.clock())
            result = self.reader.inspect(self.service_invocation, self.timer_invocation, now=before)
            check(self.kernel_custody is self.original_kernel_custody)
            if self.kernel_custody is not None:
                self.kernel_custody.inspect(target)
                # Re-read metadata after kernel IO; a settings change cannot ride
                # on the old successful readback. Still no independent grant.
                check(
                    self.reader.inspect(self.service_invocation, self.timer_invocation, now=before)
                    == result
                )
                check(self.kernel_custody is self.original_kernel_custody)
            after = aware(self.clock())
            check(target.binding.issued_at <= before <= after < target.start_before)
            check(after < target.binding.expires_at and after < target.binding.deadline)
            check(
                type(result) is dict
                and set(result)
                == {
                    "contract",
                    "plan_sha256",
                    "target_sha256",
                    "deadline_us",
                    "service_invocation",
                    "timer_invocation",
                    "native_metadata_matches",
                    "production_OS_timer_metadata_current",
                    "independent_deadline_verified",
                    "allocation_authority_verified",
                    "physical_release_verified",
                    "settlement_authorized",
                }
            )
            check(result["contract"] == "gpu-platform-systemd-deadline-readback/v1")
            check(result["plan_sha256"] == self.plan_sha256)
            check(result["target_sha256"] == self.target_sha256)
            check(type(result["deadline_us"]) is int)
            check(result["deadline_us"] == usec(target.binding.deadline))
            check(result["service_invocation"] == self.service_invocation)
            check(result["timer_invocation"] == self.timer_invocation)
            check(result["native_metadata_matches"] is True)
            check(result["production_OS_timer_metadata_current"] is True)
            check(
                all(
                    result[k] is False
                    for k in (
                        "independent_deadline_verified",
                        "allocation_authority_verified",
                        "physical_release_verified",
                        "settlement_authorized",
                    )
                )
            )
            check(self.reader.plan.sha256 == self.plan_sha256)
            return result
        except Exception:
            raise RuntimeDeadlineError() from None
