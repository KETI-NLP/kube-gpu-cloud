"""Actual CRI wire in the EXISTING S1 store, never a native/current grant.

First received bytes are private and immutable. Public host state contains
only hashes/IDs. Intent without result is Unknown; reopening NEVER resends.
Original signed member custody and central Owned checks remain independent.
"""

import base64
import copy
import hashlib
import os
from dataclasses import dataclass

from gpu_platform_evidence import canonical as canonical_json
from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha, shape
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, decode, incoming_request, message

from gpu_platform_agent.runtime_gpu_host_plan import check, validate
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget

PROFILE = "original-host-cri-journal-v1"
METHODS = ("RunPodSandbox", "CreateContainer", "StartContainer")
PHASES = frozenset({"HostCRIIntent", "HostCRIResult"})


def encoded(raw):
    return base64.b64encode(raw).decode()


def decoded(value):
    check(type(value) is str and len(value) <= (MAX_WIRE + 2) // 3 * 4)
    raw = base64.b64decode(value, validate=True)
    check(len(raw) <= MAX_WIRE and encoded(raw) == value)
    return raw


def member(value, header):
    target = SandboxMemberTarget.from_record(value)
    check(
        all(getattr(target.scope, k) == header[k] for k in ("cluster_uid", "node_uid", "boot_id"))
    )
    return target


def event(value, host, header):
    shape(value, "phase plan execution_sha256 member method wire_base64")
    check(value["phase"] in PHASES and value["method"] in METHODS)
    validate(value["plan"], header)
    check(all(s["plan"] == value["plan"] for s in host.values()))
    sha(value["execution_sha256"])
    target = member(value["member"], header)
    raw = decoded(value["wire_base64"])
    key = value["execution_sha256"]
    operation = value["method"]
    store = host.get("cri_requests")
    if store is None:
        check(value["phase"] == "HostCRIIntent" and operation == METHODS[0])
        store = dict(plan=copy.deepcopy(value["plan"]), response={"executions": {}})
        host["cri_requests"] = store
    executions = store["response"]["executions"]
    state = executions.get(key)
    if state is None:
        check(value["phase"] == "HostCRIIntent" and operation == METHODS[0])
        check(not executions)  # Original whole runtime owns one original execution.
        state = dict(member=copy.deepcopy(value["member"]), requests={})
        executions[key] = state
    check(state["member"] == value["member"])
    requests = state["requests"]
    if value["phase"] == "HostCRIIntent":
        check(host.get("daemon", {}).get("response") is not None)
        check(not host["daemon"]["stop_requested"] and "creator_stop" not in host)
        check(not host.get("gpu_references", {}).get("response", {}).get("closed", False))
        check(operation not in requests)
        index = METHODS.index(operation)
        check(list(requests) == list(METHODS[:index]))
        check(all(r["response_sha256"] is not None for r in requests.values()))
        canonical = incoming_request(raw, operation + "Request")
        request = message(operation + "Request").FromString(canonical)
        if operation == "RunPodSandbox":
            from gpu_platform_evidence.runtime_cri_wire import sandbox_request

            sandbox_request(
                canonical,
                pod_name=request.config.metadata.name,
                pod_uid=target.pod_uid,
                namespace=target.binding.namespace.name,
                runtime_handler=target.binding.runtime_class.handler,
            )
        elif operation == "CreateContainer":
            check(request.pod_sandbox_id == requests[METHODS[0]]["id"])
            check(
                hashlib.sha256(
                    request.sandbox_config.SerializeToString(deterministic=True)
                ).hexdigest()
                == requests[METHODS[0]]["sandbox_config_sha256"]
            )
            check(request.sandbox_config.metadata.uid == target.pod_uid)
            check(request.sandbox_config.metadata.namespace == target.binding.namespace.name)
        else:
            check(request.container_id == requests[METHODS[1]]["id"])
        requests[operation] = dict(
            request_sha256=hashlib.sha256(raw).hexdigest(),
            canonical_sha256=hashlib.sha256(canonical).hexdigest(),
            response_sha256=None,
            id=None,
        )
        if operation == METHODS[0]:
            requests[operation]["sandbox_config_sha256"] = hashlib.sha256(
                request.config.SerializeToString(deterministic=True)
            ).hexdigest()
    else:
        check(operation in requests and requests[operation]["response_sha256"] is None)
        response = decode(raw, operation + "Response")
        identifier = None
        if operation != "StartContainer":
            identifier = getattr(
                response, "pod_sandbox_id" if operation == METHODS[0] else "container_id"
            )
            sha(identifier)
            check(operation == METHODS[0] or identifier != requests[METHODS[0]]["id"])
        requests[operation].update(response_sha256=hashlib.sha256(raw).hexdigest(), id=identifier)


def unknown(host):
    return any(
        r["response_sha256"] is None
        for e in host.get("cri_requests", {}).get("response", {}).get("executions", {}).values()
        for r in e["requests"].values()
    )


@dataclass(frozen=True, repr=False)
class OriginalCRIView:
    """Private retained wire only, NOT an execution/native dispatch grant."""

    sandbox_raw: bytes
    create_raw: bytes
    start_raw: bytes
    sandbox_id: str
    container_id: str


def owned_view(owner, execution_sha256, *, allow_unconfirmed_start=False):
    """Reopen actual Create view via existing signed joint Owned recovery.

    No source admission, new frame, pending-intent completion or native IO.
    Every publication rechecks all existing Owned permissions and store/native
    bindings. Return the exact first wire, not a synthesized future request.
    """
    from gpu_platform_agent.runtime_host_owned import OwnedHostRecovery

    check(type(owner) is OwnedHostRecovery)
    check(type(allow_unconfirmed_start) is bool)
    sha(execution_sha256)
    with owner._leases():
        owner._permissions()
        journal = owner.gpu.journal
        before = journal.host_read()
        store = before["operations"].get("cri_requests")
        check(store is not None and store["plan"] == owner.gpu.plan.record())
        executions = store["response"]["executions"]
        check(set(executions) == {execution_sha256})
        state = executions[execution_sha256]
        target = SandboxMemberTarget.from_record(state["member"])
        cpu = owner.sandbox.runtime.handler.native.target
        gpu = owner.gpu.root_node.handler.native.target
        check(target == cpu.member)
        check(gpu.container_id != cpu.container_id)
        requests = state["requests"]
        check(set(requests) == set(METHODS))
        # A missing Start ACK cannot invalidate independently signed original
        # CID ownership for read/stop. It remains Unknown in the SAME store;
        # never invent a result or replay Start. Ordinary inspection stays strict.
        checked = METHODS[:2] if allow_unconfirmed_start else METHODS
        check(all(requests[m]["response_sha256"] is not None for m in checked))
        check(requests[METHODS[0]]["id"] == cpu.container_id)
        check(requests[METHODS[1]]["id"] == gpu.container_id)
        raw = tuple(
            journal.host_cri_wire(execution_sha256, method, "HostCRIIntent") for method in METHODS
        )
        check(all(type(v) is bytes for v in raw))
        check(
            all(
                hashlib.sha256(v).hexdigest() == requests[m]["request_sha256"]
                for m, v in zip(METHODS, raw, strict=True)
            )
        )
        owner._permissions()
        check(journal.host_read() == before)
        return OriginalCRIView(raw[0], raw[1], raw[2], cpu.container_id, gpu.container_id)


class OriginalHostCRICapture:
    """Original runtime/frame/S1 only; not a callback or execution provider."""

    def __init__(self, frame):
        from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
        from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
        from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan

        check(type(frame) is OriginalGPUHostExecution)
        self.frame, self.runtime, self.pid = frame, frame.runtime, os.getpid()
        self.journal, self.plan = self.runtime.host.journal, self.runtime.host.plan
        check(type(self.journal) is S1InstallJournal and type(self.plan) is GPUHostPlan)
        check(self.plan.scope == frame.target.scope)
        self.execution = digest(frame.value)
        self.target = frame.target
        self.pin = (
            frame,
            self.runtime,
            self.pid,
            self.journal,
            self.plan,
            self.execution,
            self.target,
        )
        self.current()

    def current(self):
        check(
            self.pin
            == (
                self.frame,
                self.runtime,
                self.pid,
                self.journal,
                self.plan,
                self.execution,
                self.target,
            )
        )
        check(self.pid == os.getpid())
        check(
            self.pin
            == (
                self.frame,
                self.frame.runtime,
                os.getpid(),
                self.runtime.host.journal,
                self.runtime.host.plan,
                digest(self.frame.value),
                self.frame.target,
            )
        )
        self.frame._local()
        self.journal.host_read()

    def creation_mount_current(self, method):
        """Creation-only gate; NEVER a condition of Owned/result/read/close."""
        self.current()
        if method not in {"CreateContainer", "StartContainer"}:
            return
        policy = self.frame.value.get("rpc", {}).get("termination_mount")
        if policy is None:
            return  # Legacy exact opaque policy is unchanged.
        from gpu_platform_agent.runtime_termination_mount import OriginalTerminationMount

        original = self.frame.termination_mount
        check(type(original) is OriginalTerminationMount)
        check(canonical_json(original.policy) == canonical_json(policy))
        check(original.pod_uid == self.target.pod_uid)
        original.current()

    def begin(self, method, canonical, received=None):
        self.current()
        received = canonical if received is None else received
        check(incoming_request(received, method + "Request") == canonical)
        self.creation_mount_current(method)
        result = self.journal.host_cri_event(
            self.plan.record(),
            self.execution,
            self.target.record(),
            method,
            "HostCRIIntent",
            received,
        )
        check(result == "Recorded")  # Existing intent, even a known result, NEVER permits resend.
        self.current()

    def result(self, method, raw):
        self.current()
        self.journal.host_cri_event(
            self.plan.record(), self.execution, self.target.record(), method, "HostCRIResult", raw
        )
        self.current()
