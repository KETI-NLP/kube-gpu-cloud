"""Original CPU ownership reference in the existing S1 installation history.

Recorded after signed bootstrap publication, before deadline/native effects.
This reference is custody, not current permission, source or return evidence.
No discovery, recaptured receipt, new store/key, admission retry or accounting.
"""

import copy
import os

from gpu_platform_evidence.node_observation import public_key, sha, shape

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan, check, identity, validate
from gpu_platform_agent.runtime_sandbox_current import InstalledSandboxCurrent
from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts, sealed_binary

PROFILE = "gpu-platform-original-sandbox-host-reference/v1"


def reference(value, header):
    shape(
        value,
        "profile directory directory_pin bootstrap_sha256 binding public_key plan_sha256 creator_sha256",
    )
    check(value["profile"] == PROFILE)
    path_parts(value["directory"])
    pin = value["directory_pin"]
    shape(pin, "device inode owner mode")
    check(all(type(v) is int for v in pin.values()))
    check(pin["device"] >= 0 and pin["inode"] > 0 and pin["owner"] >= 0)
    check(pin["mode"] & 0o170000 == 0o040000 and not pin["mode"] & 0o077)
    DirectoryPin(**pin)
    for name in ("bootstrap_sha256", "public_key", "plan_sha256", "creator_sha256"):
        sha(value[name])
    from gpu_platform_evidence.runtime_dispatch import scope

    scope(value["binding"])
    check(all(value["binding"][k] == header[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    return value


def event(value, host, header):
    shape(value, "phase plan reference")
    check(value["phase"] == "HostSandboxReference")
    validate(value["plan"], header)
    check(all(s["plan"] == value["plan"] for s in host.values()))
    check(host.get("daemon", {}).get("response") is not None)
    check("creator_stop" not in host and not host["daemon"]["stop_requested"])
    check(not host.get("gpu_references", {}).get("response", {}).get("closed", False))
    check("sandbox_reference" not in host)
    ref = reference(value["reference"], header)
    creator = identity(host["creator"]["response"]["controller"])
    check(ref["creator_sha256"] == creator.sha256)
    host["sandbox_reference"] = dict(plan=value["plan"], response=ref)


def capture(handler, bootstrap_sha256):
    from gpu_platform_agent.runtime_handler import SandboxRuntimeHandler

    check(type(handler) is SandboxRuntimeHandler)
    h = handler
    check(type(h.authority.sandbox_preparation) is OriginalSandboxMemberPreparation)
    check(not h.authority.sandbox_preparation.recovery_only)
    reader = h.authority.sandbox_installation_reader
    check(type(reader) is InstalledSandboxCurrent)
    with h.authority.lease(h.native.target, "state"):
        h._binding()
        reader.check_binding()
        j = h.authority.journal
        directory = str(j.directory)
        body, _, native, plan = bootstrap.load(directory, bootstrap_sha256)
        check(plan is not None and native.sandbox_spec is not None)
        check("sandbox_native_installation" in body and "sandbox_permissions" in body)
        check("sandbox_source_receipt" in body)
        check(body["target"] == h.native.target.record())
        check(native.custody_sha256 == h.native.custody_sha256)
        check(body["plan_sha256"] == h.plan_sha256)
        check(body["public_key"] == public_key(j.key))
        # Before effects, the original concrete installation and signed pins
        # must match. Recovery verifies the signed bytes but not a vanished OCI
        # bundle/source; the existing Owned reader owns current native access.
        check(reader.descriptor(h.native, h.installer.plan) == body["sandbox_native_installation"])
        with opened(native.root, directory=True) as fd:
            native.root_pin.matches(fd)
        with sealed_binary(native.binary, native.binary_sha256):
            pass
        with opened(directory, directory=True) as fd:
            DirectoryPin(**body["directory_pin"]).matches(fd)
            bootstrap.lock_bound(fd, j)
        h._binding()
        return dict(
            profile=PROFILE,
            directory=directory,
            directory_pin=copy.deepcopy(body["directory_pin"]),
            bootstrap_sha256=bootstrap_sha256,
            binding=copy.deepcopy(j.binding),
            public_key=body["public_key"],
            plan_sha256=body["plan_sha256"],
            creator_sha256=reader.installation.controller.sha256,
        )


def verify_reference(journal, plan):
    """Exact retained bytes only. Legacy missing references are not adopted."""
    from gpu_platform_agent.runtime_dispatch_journal import binding
    from gpu_platform_agent.runtime_sandbox_current import SandboxNativeInstallation

    check(type(journal) is S1InstallJournal and type(plan) is GPUHostPlan)
    before = journal.host_read()
    stored = before["operations"].get("sandbox_reference")
    check(stored is not None and stored["plan"] == plan.record())
    ref = reference(stored["response"], journal.header)
    body, _, native, retained_plan = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
    check("sandbox_native_installation" in body and "sandbox_source_receipt" in body)
    check("sandbox_permissions" in body and retained_plan is not None)
    check(native.sandbox_spec is not None and body["directory_pin"] == ref["directory_pin"])
    check(body["public_key"] == ref["public_key"])
    check(binding(native.target, native.custody_sha256) == ref["binding"])
    check(retained_plan.sha256 == ref["plan_sha256"])
    installation = SandboxNativeInstallation.from_record(
        body["sandbox_native_installation"]["installation"]
    )
    check(installation.controller.sha256 == ref["creator_sha256"])
    check(
        installation.controller
        == identity(before["operations"]["creator"]["response"]["controller"])
    )
    check(installation.manager.original == plan.init and native.target.scope == plan.scope)
    check(journal.host_read() == before)
    return copy.deepcopy(ref)


class OriginalSandboxHostReferenceCapture:
    """Concrete original installation port, never a request-selected callback."""

    def __init__(self, runtime, preparation):
        from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime

        check(type(runtime) is OriginalGPUHostRuntime)
        check(
            type(preparation) is OriginalSandboxMemberPreparation and not preparation.recovery_only
        )
        check(type(runtime.host.journal) is S1InstallJournal)
        check(runtime.host.plan.scope == preparation.target.scope)
        self.runtime, self.preparation, self.pid = runtime, preparation, os.getpid()
        self.journal, self.plan = runtime.host.journal, runtime.host.plan
        self.pin = self._policy()
        self.current(preparation)

    def _policy(self):
        return self.runtime, self.preparation, self.pid, self.journal, self.plan

    def current(self, preparation):
        check(self.pin == self._policy() and self.pid == os.getpid())
        check(preparation is self.preparation and not preparation.recovery_only)
        check(self.runtime.host.journal is self.journal and self.runtime.host.plan is self.plan)
        self.runtime.current()

    def retain(self, handler, bootstrap_sha256):
        check(handler.authority.sandbox_preparation is self.preparation)
        self.current(self.preparation)
        ref = capture(handler, bootstrap_sha256)
        self.current(self.preparation)
        check(
            self.journal.host_sandbox_reference(self.plan.record(), ref)
            in {"ReferenceDurable", "AlreadyRecorded"}
        )
        self.current(self.preparation)
        check(capture(handler, bootstrap_sha256) == ref)
        check(verify_reference(self.journal, self.plan) == ref)

    def close(self):
        # Borrowed original runtime/preparation/S1: no effects or ownership close.
        pass
