"""Explicit preservation of an unresolved publication; NEVER a successful publish.

Retain the SAME original body inode inside its own directory. Do not touch the
active leaf, signal a process, retry publication, rewrite history, or infer an
absent host/GPU effect. The existing checked restore remains a separate action.
"""

import os
import re
from dataclasses import asdict
from pathlib import Path

from gpu_platform_evidence import canonical

from gpu_platform_agent import runtime_kubelet_route as route
from gpu_platform_agent import runtime_kubelet_transition as transition
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_host_plan import identity

PROFILE = "gpu-platform-unresolved-route-retention/v1"
INTENT = "unresolved-publication-retention-intent.json"
RECEIPT = "unresolved-publication-retained.json"


def retain(directory, *, plan_sha256, transition_sha256):
    for value in (plan_sha256, transition_sha256):
        route.check(type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None)
    transition.root()
    with transition.locked(directory):
        with route.operation(directory) as (own, target, value):
            route.check(value["sha256"] == plan_sha256)
            route.check(transition.saved(own, value)["sha256"] == transition_sha256)
            route.history(own, value)

            def current():
                route.check(
                    value["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
                )
                route.check(route.snapshot(Path(value["host"])) == value["expected"])
                route.check(route.exists(own, "publish-intent.json"))
                route.check(not route.exists(target, route.LEAF))
                # Eligibility for this preservation path, NOT proof of no effects.
                for name in ("published.json", "retired.json") + tuple(
                    direction + "-signal-" + suffix + ".json"
                    for direction in ("activate", "restore")
                    for suffix in ("intent", "returned", "exited")
                ):
                    route.check(not route.exists(own, name))
                route.original(own, "body", value)

            current()
            result = dict(
                profile=PROFILE,
                plan_sha256=plan_sha256,
                transition_sha256=transition_sha256,
                original_inode_retained=True,
                publication_outcome_unknown=True,
                active_leaf_changed=False,
                signal_sent=False,
                restoration_verified=False,
                runtime_or_GPU_or_accounting_authority=False,
            )
            intent = {k: v for k, v in result.items() if k != "original_inode_retained"}
            route.record(own, INTENT, intent)  # Durable BEFORE the hard-link effect.
            if not route.exists(own, "retained"):
                route.check(not route.exists(own, RECEIPT))
                fd = os.open("body", os.O_RDONLY | os.O_NOFOLLOW, dir_fd=own)
                try:
                    route.check(route.pin(os.fstat(fd)) == value["body_pin"])
                    current()
                    os.link(f"/proc/self/fd/{fd}", "retained", dst_dir_fd=own, follow_symlinks=True)
                finally:
                    os.close(fd)
            route.original(own, "retained", value)
            os.fsync(own)
            current()
            route.record(own, RECEIPT, result)
            return result


class RestorationWitness:
    """New read-only witness of an explicit CURRENT kubelet, not owner adoption.

    Hold our own pidfd BEFORE the existing original owner's restore signal. Only
    that kernel object's readiness and the exact durable signal's fd pin permit
    the existing transition engine to record exit. No signal/retry/native/GPU path.
    """

    def __init__(self, directory, current, *, plan_sha256, transition_sha256):
        transition.root()
        self.pid, self.closed = os.getpid(), False
        self.directory = Path(directory)
        self.directory_pin = route.DirectoryPin.capture(str(self.directory))
        self.plan_sha256, self.transition_sha256 = plan_sha256, transition_sha256
        self.original = canonical(current)
        with transition.locked(self.directory) as (own, value):
            route.check(value["sha256"] == plan_sha256)
            saved = transition.saved(own, value)
            route.check(saved["sha256"] == transition_sha256)
            transition.compatible(current, saved["original"])
            route.check(not route.exists(own, "restore-signal-intent.json"))
            self.handle = KernelProcessHandle(identity(current))
            try:
                route.check(canonical(asdict(self.handle.inspect())) == self.original)
                transition.process(self.handle, value)
                self.fd_pin = transition.fd_pin(self.handle.fd)
                self.binding = (
                    self.pid,
                    self.directory,
                    self.directory_pin,
                    self.plan_sha256,
                    self.transition_sha256,
                    self.original,
                    self.handle,
                    self.fd_pin,
                )
            except BaseException:
                self.handle.close()
                raise

    def observe(self):
        route.check(not self.closed and os.getpid() == self.pid)
        route.check(
            self.binding
            == (
                self.pid,
                self.directory,
                self.directory_pin,
                self.plan_sha256,
                self.transition_sha256,
                self.original,
                self.handle,
                self.fd_pin,
            )
        )
        route.check(transition.fd_pin(self.handle.fd) == self.fd_pin)
        with transition.locked(self.directory) as (own, value):
            self.directory_pin.matches(own)
            route.check(value["sha256"] == self.plan_sha256)
            route.check(transition.saved(own, value)["sha256"] == self.transition_sha256)
            event = transition.intent_record(own, value, "restore")
            route.check(canonical(event["original"]) == self.original)
            route.check(event["pidfd_pin"] == self.fd_pin)
            return transition.observe_at(own, value, "restore", self.handle.fd)

    def close(self):
        route.check(os.getpid() == self.pid)
        if not self.closed:
            self.handle.close()  # Our read-only duplicate only; never signal.
            self.closed = True
