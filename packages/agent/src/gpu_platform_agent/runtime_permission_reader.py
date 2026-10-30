"""Current CENTRAL permissions mask a real provider; never grant its GPU rights."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit
from uuid import uuid4

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_member_preparation as member_preparation
from gpu_platform_evidence import runtime_member_resolution as resolution
from gpu_platform_evidence import runtime_operating_review as operating_review
from gpu_platform_evidence import runtime_permissions as contract
from gpu_platform_evidence import runtime_program_preparation as preparation
from gpu_platform_evidence import runtime_sandbox_preparation as sandbox_preparation
from gpu_platform_evidence import runtime_settlement_receipt as settlement_receipt

from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_sandbox_execution import (
    CurrentSandboxRuntime,
    SandboxExecutionTarget,
)
from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime, RuntimeTarget


class RuntimePermissionError(ValueError):
    def __init__(self):
        super().__init__("RuntimePermissionUnavailable")


def check(value):
    if not value:
        raise RuntimePermissionError()


def binding_reference(target):
    from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget

    if type(target) is SandboxMemberTarget:
        value = {
            "target_sha256": target.sha256,
            "binding_sha256": digest(target.binding.model_dump(mode="json")),
            "group_id": target.group_id,
            "attempt_id": str(target.binding.attempt_id),
            "generation": target.generation,
            "rank": target.rank,
            "cluster_uid": target.scope.cluster_uid,
            "node_uid": target.scope.node_uid,
            "boot_id": target.boot_id,
            "pod_uid": target.pod_uid,
            "start_before": target.start_before.astimezone(UTC).isoformat(),
            "deadline": target.binding.deadline.astimezone(UTC).isoformat(),
        }
        sandbox_preparation.reference(value)
        return value
    check(type(target) is RuntimeTarget)
    value = {
        "target_sha256": target.sha256,
        "binding_sha256": digest(target.binding.model_dump(mode="json")),
        "group_id": target.group_id,
        "attempt_id": str(target.binding.attempt_id),
        "allocation_id": target.allocation_id,
        "generation": target.generation,
        "rank": target.rank,
        "cluster_uid": target.scope.cluster_uid,
        "node_uid": target.scope.node_uid,
        "boot_id": target.boot_id,
        "pod_uid": target.pod_uid,
        "container_id": target.container_id,
        "spec_sha256": target.spec_sha256,
        "allocation_sha256": target.allocation_sha256,
        "start_before": target.start_before.astimezone(UTC).isoformat(),
        "deadline": target.binding.deadline.astimezone(UTC).isoformat(),
    }
    if target.allocation_binding_profile != "snapshot-v1":
        value["allocation_binding_profile"] = target.allocation_binding_profile
    contract.reference(value, custody=False)
    return value


def reference(target, custody_sha256, program=None):
    if type(target) is SandboxExecutionTarget:
        check(program is None)
        value = binding_reference(target.member)
        value["member_sha256"] = value["target_sha256"]
        value.update(
            target_sha256=target.sha256,
            custody_sha256=custody_sha256,
            **{
                k: getattr(target, k)
                for k in ("receipt_sha256", "container_id", "spec_sha256", "policy_sha256")
            },
        )
        contract.sandbox_reference(value)
        return value
    value = binding_reference(target) | {"custody_sha256": custody_sha256}
    if program is not None:
        from gpu_platform_agent.runtime_program import ServingProgram

        check(type(program) is ServingProgram)
        value |= {
            "program_intent_sha256": program.intent_sha256(target),
            "program_options_sha256": program.options_sha256,
        }
    contract.reference(value)
    return value


def permission_origin(value):
    """Fixed credential-free origin syntax, no HTTP/TLS read or credential IO."""
    check(type(value) is str and 0 < len(value) <= 4096)
    parsed = urlsplit(value)
    check(parsed.scheme in {"http", "https"} and parsed.hostname)
    check(parsed.scheme != "http" or parsed.hostname in {"127.0.0.1", "::1", "localhost"})
    check(parsed.username is None and parsed.password is None)
    check(not parsed.query and not parsed.fragment and parsed.path in {"", "/"})
    return value


def sandbox_permission_binding(target, custody_sha256, remote, peer_sha256):
    """Credential-free original CPU central identity for the signed bootstrap.

    This is a required reader composition, NOT a central/native grant. Credentials
    may rotate at the same origin; no bearer, CA contents or positive bits persist.
    """
    from gpu_platform_evidence.node_observation import sha

    check(type(target) is SandboxExecutionTarget and type(remote) is RuntimePermissionRemote)
    check(type(remote.transport) is AuthorityRemote)
    sha(peer_sha256)
    permission_origin(remote.transport.server)
    check(remote.transport.kind in {"allocation", "release"})
    return {
        "profile": contract.SANDBOX_PROFILE,
        "reference": reference(target, custody_sha256),
        "peer_sha256": peer_sha256,
        "origin": remote.transport.server,
        "transport_kind": remote.transport.kind,
    }


def gpu_permission_binding(target, custody_sha256, remote, peer_sha256, program):
    """Credential-free GPU origin/peer/ref retained in the SAME bootstrap."""
    from gpu_platform_evidence.node_observation import sha

    from gpu_platform_agent.runtime_program import ServingProgram

    check(type(target) is RuntimeTarget and type(remote) is RuntimePermissionRemote)
    check(type(program) is ServingProgram)
    check(type(remote.transport) is AuthorityRemote)
    sha(peer_sha256)
    permission_origin(remote.transport.server)
    check(remote.transport.kind in {"allocation", "release"})
    return dict(
        profile=contract.PROFILE,
        reference=reference(target, custody_sha256, program),
        peer_sha256=peer_sha256,
        origin=remote.transport.server,
        transport_kind=remote.transport.kind,
    )


class RuntimePermissionRemote:
    """Reuse existing pinned fixed-origin HTTP mechanics, NOT source credential.

    Supply a CURRENT product operator credential; an allocation ingest bearer is
    not permitted. The existing transport kind is only its reused library slot.
    No cache or retry. Every request carries a new nonce bound to its response.
    """

    def __init__(self, transport, *, clock=lambda: datetime.now(UTC)):
        check(type(transport) is AuthorityRemote and callable(clock))
        self.transport, self.clock = transport, clock

    def inspect(self, ref, operation, phase):
        try:
            before = self.clock()
            query = {
                "profile": (
                    contract.SANDBOX_PROFILE if "member_sha256" in ref else contract.PROFILE
                ),
                "nonce": str(uuid4()),
                "reference": ref,
                "operation": operation,
                "phase": phase,
            }
            contract.request(query)
            result = self.transport.request("/internal/v1/runtime-permissions:check", query)
            contract.response(result, query)
            after = self.clock()
            self._timely(before, after, result)
            return result
        except Exception:
            raise RuntimePermissionError() from None

    def settlement_receipt(
        self, ref, settlement_id, *, current, with_request=False, operating=False
    ):
        """Fresh original central review, NOT claim release or a native fact.

        Keep the same original custody around this I/O; no cache/retry, new
        nonce, strict response binding and existing bounded clock checks.
        """
        try:
            check(callable(current))
            query = {
                "profile": settlement_receipt.OPERATING_PROFILE
                if operating
                else settlement_receipt.PROFILE,
                "nonce": str(uuid4()),
                "reference": ref,
                "settlement_id": settlement_id,
            }
            settlement_receipt.request(query)
            current()
            before = self.clock()
            result = self.transport.request(settlement_receipt.PATH, query)
            after = self.clock()
            settlement_receipt.response(result, query)
            self._timely(before, after, result)
            current()
            self._timely(before, self.clock(), result)  # Include slow final native readback.
            return (query, result) if with_request else result
        except Exception:
            raise RuntimePermissionError() from None

    def retain_operating(self, ref, journal, mode, *, phase, current):
        """Pin/retain original bytes via existing fixed origin and current operator.

        A retention response is never a grant, return verdict or settlement.
        Same original custody is checked around bounded I/O, including retries.
        """
        try:
            query = dict(
                profile=operating_review.PROFILE,
                nonce=str(uuid4()),
                reference=ref,
                journal=journal,
                mode=mode,
                phase=phase,
            )
            operating_review.request(query)
            current()
            before = self.clock()
            result = self.transport.request(operating_review.PATH, query)
            after = self.clock()
            operating_review.response(result, query)
            self._timely(before, after, result)
            current()
            self._timely(before, self.clock(), result)
            return result
        except Exception:
            raise RuntimePermissionError() from None

    @staticmethod
    def _timely(before, after, result):
        observed = contract.timestamp(result["observed_at"])
        check(before.tzinfo is not None and after.tzinfo is not None)
        check(before <= after and after - before <= timedelta(seconds=10))
        check(before - timedelta(seconds=2) <= observed <= after + timedelta(seconds=2))

    def prepare_program(self, target, runtime_environment, *, current):
        """Read original central draft before OCI/custody/claim; no grant/cache.

        Caller holds the SAME original creator lease and supplies its mandatory
        current/held-origin check, rechecked before/after central I/O. Runtime env
        is trusted original manager input, NOT an incoming task/user provider.
        Existing first factory still checks FINAL custody/central/native rights.
        """
        from gpu_platform_agent.runtime_program import ServingProgram

        try:
            check(type(target) is RuntimeTarget and callable(current))
            query = {
                "profile": preparation.PROFILE,
                "nonce": str(uuid4()),
                "reference": binding_reference(target),
                "operation": "create",
                "phase": "NewAdmission",
            }
            preparation.request(query)
            current()
            before = self.clock()
            result = self.transport.request(preparation.PATH, query)
            after = self.clock()
            preparation.response(result, query)
            self._timely(before, after, result)
            program = ServingProgram.prepare(
                target,
                result["draft"],
                options_sha256=result["program_options_sha256"],
                runtime_environment=runtime_environment,
            )
            check(program.intent_sha256(target) == result["program_intent_sha256"])
            current()
            return program
        except Exception:
            raise RuntimePermissionError() from None

    def prepare_member(self, target, *, current):
        """Original installer read before future bundle/Ready; never enroll CID.

        Caller holds SAME creation lease and original metadata/current custody.
        Response supplies approved central LWS UID/template only; the installer
        must still independently verify actual Pod owner/rank and ORIGINAL daemon
        CID/role/sandbox metadata. No callback/default allocator/GPU authority.
        """
        from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
        from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget

        try:
            check(type(target) in {RuntimeTarget, SandboxMemberTarget} and callable(current))
            preparation_contract = (
                sandbox_preparation if type(target) is SandboxMemberTarget else member_preparation
            )
            query = {
                "profile": preparation_contract.PROFILE,
                "nonce": str(uuid4()),
                "reference": binding_reference(target),
                "operation": "create",
                "phase": "NewAdmission",
            }
            preparation_contract.request(query)
            current()
            before = self.clock()
            result = self.transport.request(preparation_contract.PATH, query)
            after = self.clock()
            preparation_contract.response(result, query)
            self._timely(before, after, result)
            prepared = PreparedRuntimeMember.from_response(target, result)
            current()
            check(target.sha256 == prepared.target_sha256 == query["reference"]["target_sha256"])
            return prepared
        except Exception:
            raise RuntimePermissionError() from None

    def resolve_member(self, selector, *, current):
        """Fresh actual central binding, without caller-invented attempt/times.

        No cache/retry or Pod/boot/allocation grant. The existing current member
        graph and native gates must independently verify the supplied selectors.
        """
        from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
        from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget

        try:
            check(callable(current))
            query = {
                "profile": resolution.PROFILE,
                "nonce": str(uuid4()),
                "reference": dict(selector),
                "operation": "create",
                "phase": "NewAdmission",
            }
            resolution.request(query)
            current()
            before = self.clock()
            result = self.transport.request(resolution.PATH, query)
            after = self.clock()
            resolution.response(result, query)
            self._timely(before, after, result)
            target = SandboxMemberTarget.from_record(result["target"])
            prepared = PreparedRuntimeMember.from_response(target, result)
            current()
            self._timely(before, self.clock(), result)
            return target, prepared
        except Exception:
            raise RuntimePermissionError() from None


class CentralRuntimePermissions:
    """Explicit original authority composition; no positive provider default.

    Request phases derive from the SAME original journal, not network flags. The
    independent provider must STILL serialize actual ownership/allocation/fence
    with this custody. Central point-in-time snapshots are not a distributed lock.
    """

    def __init__(self, authority, target, remote, peer_sha256, *, program=None):
        from gpu_platform_evidence.node_observation import sha

        check(type(authority) is RuntimeDispatchAuthority)
        check(type(target) in {RuntimeTarget, SandboxExecutionTarget})
        check(type(remote) is RuntimePermissionRemote)
        check(type(target) is not SandboxExecutionTarget or program is None)
        sha(peer_sha256)
        self.program = program
        self.authority, self.target, self.remote, self.peer_sha256 = (
            authority,
            target.detached() if type(target) is SandboxExecutionTarget else target,
            remote,
            peer_sha256,
        )
        with authority.lease(target, "state"):
            check(
                callable(authority.current_reader)
                and type(authority.current_reader) is not CentralRuntimePermissions
            )
            self.original_reader = authority.current_reader
            from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
            from gpu_platform_agent.runtime_gpu_owned import OwnedGPUCurrent
            from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader

            gpu_reader = self.original_reader
            if type(target) is RuntimeTarget and type(gpu_reader) is OriginalNativeCurrentReader:
                check(gpu_reader is authority.gpu_native_reader)
                gpu_reader._check()
                gpu_reader = gpu_reader.original_reader

            self.gpu_binding = (
                gpu_permission_binding(
                    target,
                    authority.journal.binding["custody_sha256"],
                    remote,
                    peer_sha256,
                    program,
                )
                if type(gpu_reader) in {InstalledGPUCurrent, OwnedGPUCurrent}
                else None
            )
            self.gpu_binding_pin = (
                digest(self.gpu_binding) if self.gpu_binding is not None else None
            )
            self.ref = reference(target, authority.journal.binding["custody_sha256"], self.program)
            self.cpu_binding = (
                sandbox_permission_binding(target, self.ref["custody_sha256"], remote, peer_sha256)
                if type(target) is SandboxExecutionTarget
                else None
            )
            authority.current_reader = self

    def check_gpu_binding(self):
        check(
            self.gpu_binding_pin
            == (digest(self.gpu_binding) if self.gpu_binding is not None else None)
        )
        if self.gpu_binding is not None:
            check(
                self.gpu_binding
                == gpu_permission_binding(
                    self.target,
                    self.authority.journal.binding["custody_sha256"],
                    self.remote,
                    self.peer_sha256,
                    self.program,
                )
            )

    def _inspect(self, operation):
        check(self.authority.current_reader is self)
        self.check_gpu_binding()
        if type(self.target) is SandboxExecutionTarget:
            check(
                self.cpu_binding
                == sandbox_permission_binding(
                    self.target, self.ref["custody_sha256"], self.remote, self.peer_sha256
                )
            )
        check(
            self.ref
            == reference(
                self.target, self.authority.journal.binding["custody_sha256"], self.program
            )
        )
        old = self.authority.journal.state()["operations"].get(operation)
        # A NEW call writes Dispatch BEFORE I/O. Pending/Unresolved must NOT
        # downgrade its before/after-effect checks to the recovery-only phase.
        phase = (
            "NewAdmission"
            if operation in contract.ADMISSION and (old is None or old["exit_code"] is None)
            else "Owned"
        )
        result = self.remote.inspect(self.ref, operation, phase)
        self.check_gpu_binding()
        return result

    def authorize(self, peer_sha256, target_sha256, custody_sha256, operation):
        try:
            with self.authority.lease(self.target, "state"):
                check(peer_sha256 == self.peer_sha256 and target_sha256 == self.target.sha256)
                check(custody_sha256 == self.ref["custody_sha256"])
                self._inspect("state" if operation == "claim-release" else operation)
        except Exception:
            raise RuntimePermissionError() from None

    def __call__(self, target, operation):
        try:
            with self.authority.lease(target, operation):
                check(target.sha256 == self.target.sha256)
                snapshot = self._inspect(operation)
                # Original native state is read AFTER potentially slow HTTP I/O.
                current = self.original_reader(target, operation)
                self.check_gpu_binding()
                check(
                    type(current)
                    is (
                        CurrentSandboxRuntime
                        if type(target) is SandboxExecutionTarget
                        else CurrentRuntime
                    )
                )
                check(current.target_sha256 == target.sha256)
                return replace(
                    current,
                    permission_current=current.permission_current
                    and snapshot["permission_current"],
                    ownership_current=current.ownership_current and snapshot["ownership_current"],
                )
        except Exception:
            raise RuntimePermissionError() from None
