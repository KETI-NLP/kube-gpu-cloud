"""Borrow the SAME live original-installer pipes; never reconstruct a node owner.

This is installer transport/ordering, not native or allocation/fence authority.
The existing remote OriginalFirstKubelet performs all real current checks,
signals, publication, original-child stop and checked normal restoration.
"""

import os
import select
import subprocess
import threading
import time
from pathlib import Path

from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_kubelet_fd_custody import metadata_summary_valid
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical, digest

from scripts.runtime_original_native_frame import validate_failure_diagnostic


class OriginalInstallerOperationRejected(ValueError):
    """Exact failed reply, not proof of an absent effect or permission to retry."""

    def __init__(self, operation, diagnostic=None):
        super().__init__("OriginalInstallerOperationRejected")
        self.operation = operation
        self._diagnostic = (
            None if diagnostic is None else canonical(validate_failure_diagnostic(diagnostic))
        )

    @property
    def diagnostic(self):
        return (
            None
            if self._diagnostic is None
            else decode_json(self._diagnostic, "original failure diagnostic")
        )


class KubeletDependentRouteControlRejected(ValueError):
    """Known self-dependent transport; never a positive independence grant."""


def check(value):
    if not value:
        raise ValueError("OriginalInstallerPortRejected")


class OriginalInstallerPort:
    def __init__(self, child, fresh_identity, *, timeout=30):
        check(type(child) is subprocess.Popen and child.poll() is None)
        check(child.stdin is not None and child.stdout is not None)
        check(not child.text_mode)
        check(fresh_identity is None or callable(fresh_identity))
        check(type(timeout) in (int, float) and 0 < timeout <= 60)
        self.child, self.fresh_identity, self.timeout = child, fresh_identity, timeout
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.stdin, self.stdout = child.stdin, child.stdout
        self.policy = self._policy()
        self.pending = None
        self.buffer = b""
        self.closed = False
        self.effects = set()
        self.close_attempted = False
        self.closed_info = None
        self.transport_rejected = False
        self.pending_observation = None
        self.pending_recovery = None

    def _policy(self):
        return (
            id(self.child),
            self.child.pid,
            id(self.child.stdin),
            id(self.child.stdout),
            self._pin(self.stdin),
            self._pin(self.stdout),
            id(self.fresh_identity),
            self._argv(),
        )

    def _argv(self):
        value = self.child.args
        check(type(value) in (list, tuple) and all(type(v) is str for v in value))
        return tuple(value)  # Local immutable pin; never output command/credential bytes.

    def reject_kubelet_dependent_route_control(self):
        """Deny known kubectl/oc exec BEFORE reserve/activate, not cleanup.

        Merely passing this negative check does NOT prove another transport
        survives a kubelet restart or grant native/allocation/restore authority.
        The supported kubectl transport cannot carry its own kubelet restart.
        """
        self._owner()
        argv = self._argv()
        check(bool(argv))
        before_remote = argv[: argv.index("--")] if "--" in argv else argv
        if Path(argv[0]).name in {"kubectl", "oc"} and "exec" in before_remote[1:]:
            raise KubeletDependentRouteControlRejected("KubeletDependentRouteControlRejected")

    @staticmethod
    def _pin(stream):
        info = os.fstat(stream.fileno())
        return (info.st_dev, info.st_ino, info.st_mode)

    def _owner(self, *, allow_closed=False):
        check(
            (allow_closed or not self.closed)
            and os.getpid() == self.pid
            and threading.get_native_id() == self.tid
        )
        check(self._policy() == self.policy)
        check(not self.transport_rejected)

    def _line(self):
        # Cleanup views borrow this method without inheriting the whole port.
        return OriginalInstallerPort._line_with_raw(self)[1]

    def _line_with_raw(self):
        """Return original wire bytes too; never re-encode a journal hash."""
        deadline = time.monotonic() + self.timeout
        while b"\n" not in self.buffer:
            check(len(self.buffer) <= 2 * 1024**2)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("OriginalInstallerReplyPending")
            ready, _, _ = select.select([self.stdout.fileno()], [], [], remaining)
            if not ready:
                raise TimeoutError("OriginalInstallerReplyPending")
            raw = os.read(self.stdout.fileno(), min(65536, 2 * 1024**2 + 1 - len(self.buffer)))
            if not raw:
                raise EOFError("OriginalInstallerTransportLost")
            self.buffer += raw
        raw, self.buffer = self.buffer.split(b"\n", 1)
        check(len(raw) <= 2 * 1024**2)
        return raw + b"\n", decode_json(raw, "original installer response")

    def receive_pending(self):
        """Observation timeout retains the SAME pending request; never resend."""
        self._owner()
        check(self.pending is not None and self.pending != "read-s1")
        operation = self.pending
        try:
            answer = self._line()
            check(
                type(answer) is dict
                and answer.get("event") == "OriginalFirstInstaller"
                and answer.get("operation") == operation
                and answer.get("authority") is False
            )
            if answer.get("failed") is True:
                check(answer.get("same_originals_retained") is True)
                if "failure_diagnostic" in answer:
                    validate_failure_diagnostic(answer["failure_diagnostic"])
            else:
                check("failed" not in answer)
                check("failure_diagnostic" not in answer)
                self._validate_answer(operation, answer)
                if operation == "recover-raw":
                    check(type(self.pending_recovery) is bytes)
                    assert isinstance(self.pending_recovery, bytes)
                    options = decode_json(self.pending_recovery, "original raw recovery options")
                    if options.get("committed_prefix_only") is True:
                        result = answer["recovery"]
                        check(result.get("committed_prefix_raw_recovered") is True)
                        check(type(result.get("committed_close_raw_recovered")) is bool)
                        check(
                            all(
                                result.get(key, False) is False
                                for key in (
                                    "allocation_authority_verified",
                                    "independent_deadline_verified",
                                    "accounting_eligible",
                                    "release_verified",
                                    "execution_enabled",
                                    "native_invoked",
                                )
                            )
                        )
                if operation in {"observation", "operating"}:
                    from gpu_platform_agent.runtime_control_transport import result_valid

                    check(type(self.pending_observation) is bytes)
                    assert isinstance(self.pending_observation, bytes)
                    request = decode_json(
                        self.pending_observation, "original observation reference"
                    )
                    check(answer["request_sha256"] == digest(request))
                    result_valid(answer["result"], request)
        except TimeoutError:
            raise  # partial bytes and the same pending request remain recoverable
        except Exception:
            # EOF/ambiguous/malformed replies cannot be silently resynchronized.
            # Retain caller-owned processes/pipes, but never issue another command.
            self.transport_rejected = True
            raise
        self.pending = None  # only an exact validated response consumes this request
        self.pending_observation = None
        self.pending_recovery = None
        if answer.get("failed") is True:
            raise OriginalInstallerOperationRejected(operation, answer.get("failure_diagnostic"))
        if operation == "close":
            self.closed = True  # applies also when observing a late ORIGINAL reply
        return answer

    @staticmethod
    def _validate_answer(operation, answer):
        if operation == "poll":
            check(
                all(
                    type(answer.get(k)) is bool
                    for k in ("activation_attempted", "frontend_attempted")
                )
            )
        elif operation == "bind":
            check(
                answer.get("actual_member_current_resolved") is True
                and answer.get("host_effect_attempted") is False
            )
        elif operation == "activate":
            check(type(answer.get("exit_code")) is int and answer["exit_code"] == 0)
        elif operation == "observe-activation":
            check(
                type(answer.get("transition")) is dict
                and type(answer["transition"].get("original_process_exited")) is bool
            )
        elif operation == "fresh-kubelet":
            identity(answer.get("identity"))
        elif operation == "observer-read":
            check(
                "result" in answer and (answer["result"] is None or type(answer["result"]) is dict)
            )
        elif operation == "start":
            check(
                answer.get("native_ready") is False
                and type(answer.get("original_FD_metadata")) is dict
            )
            metadata_summary_valid(answer["original_FD_metadata"])
        elif operation == "observe-frontend":
            check(type(answer.get("original_child_exited")) is bool)
        elif operation in {"observation", "operating"}:
            check(type(answer.get("request_sha256")) is str and type(answer.get("result")) is dict)
        elif operation == "stop":
            check(answer.get("original_child_exited") is True)
        elif operation in {"cleanup-original", "recover-raw"}:
            result = answer.get("cleanup" if operation == "cleanup-original" else "recovery")
            check(type(result) is dict)
            check(result.get("physical_release_verified") is False)
            check(result.get("settlement_authorized") is False)
            check(
                result.get(
                    "original_app_cleanup_recorded"
                    if operation == "cleanup-original"
                    else "original_parent_custody_retained"
                )
                is True
            )
        elif operation in {"restore", "restore-ready"}:
            check(type(answer.get("transition")) is dict)
        elif operation in {"restore-route", "retire-route"}:
            route = answer.get("route")
            check(type(route) is dict)
            check(
                route.get("route_leaf_absent") is True
                and route.get("original_bytes_retained") is True
            )
        elif operation == "close":
            check(answer.get("original_frame_closed") is True)
            check(
                all(
                    type(answer.get(k)) is bool
                    for k in ("no_runtime_attempt", "restored_ready_checked")
                )
            )
            check(answer["no_runtime_attempt"] or answer["restored_ready_checked"])
        else:
            check(False)

    def _call(self, operation, **value):
        self._send(operation, **value)
        return self.receive_pending()

    def _send(self, operation, **value):
        self._owner()
        check(self.pending is None and self.child.poll() is None)
        packet = canonical(dict(operation=operation, **value)) + b"\n"
        check(len(packet) <= 32768)
        self.pending = operation  # before transport effect / lost response
        fd = self.stdin.fileno()
        blocking = os.get_blocking(fd)
        deadline = time.monotonic() + self.timeout
        os.set_blocking(fd, False)
        try:
            offset = 0
            while offset < len(packet):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("OriginalInstallerWriteUncertain")
                _, ready, _ = select.select([], [fd], [], remaining)
                if not ready:
                    raise TimeoutError("OriginalInstallerWriteUncertain")
                try:
                    offset += os.write(fd, packet[offset:])
                except BlockingIOError:
                    continue
        finally:
            os.set_blocking(fd, blocking)  # borrowed descriptor policy restored

    def replay_s1(self, original):
        """Ask the original owner to recheck its handles and return the first wire."""
        self._owner()
        check(type(original) is bytes and self.child.poll() is None)
        if self.pending is None:
            self._send("read-s1")
        check(self.pending == "read-s1")
        try:
            wire, reply = self._line_with_raw()
            diagnostic = None
            if wire == original:
                check(self.child.poll() is None)
            else:
                check(
                    type(reply) is dict
                    and reply.get("event") == "OriginalFirstInstaller"
                    and reply.get("operation") == "read-s1"
                    and reply.get("authority") is False
                    and reply.get("failed") is True
                    and reply.get("same_originals_retained") is True
                )
                diagnostic = reply.get("failure_diagnostic")
                if diagnostic is not None:
                    validate_failure_diagnostic(diagnostic)
        except TimeoutError:
            raise  # Read the same pending command on the next call.
        except Exception:
            self.transport_rejected = True
            raise
        self.pending = None
        if wire != original:
            raise OriginalInstallerOperationRejected("read-s1", diagnostic)
        return wire

    def _once(self, operation, **value):
        self._owner()
        check(operation not in self.effects and self.pending is None)
        self.effects.add(operation)  # unknown outcomes cannot be replayed
        return self._call(operation, **value)

    def _fresh(self):
        self._owner()
        if self.fresh_identity is None:
            value = self._call("fresh-kubelet")["identity"]
        else:
            value = self.fresh_identity()
        self._owner()
        identity(value)  # same existing identity shape; remote opens/rechecks actual fresh pidfd
        return value

    def current(self):
        answer = self._call("poll")
        check(
            type(answer.get("activation_attempted")) is bool
            and type(answer.get("frontend_attempted")) is bool
        )
        return answer

    def read_observer(self, request):
        self._owner()
        check(self.fresh_identity is None)
        return self._call("observer-read", request=request)["result"]

    def bind(self, member):
        answer = self._once("bind", member=member)
        check(
            answer.get("actual_member_current_resolved") is True
            and answer.get("host_effect_attempted") is False
        )
        return answer

    def activate(self):
        self.reject_kubelet_dependent_route_control()
        answer = self._once("activate")
        check(type(answer.get("exit_code")) is int and answer["exit_code"] == 0)
        return answer

    def observe_activation(self):
        answer = self._call("observe-activation")
        check(answer.get("transition", {}).get("original_process_exited") is True)
        return answer

    def start(self):
        answer = self._once("start", identity=self._fresh())
        check(answer.get("native_ready") is False)
        return answer

    def observe_frontend(self):
        answer = self._call("observe-frontend")
        check(type(answer.get("original_child_exited")) is bool)
        return answer

    def observation(self, request):
        """Original binding metadata and two observation effects; no auto retry/authority.

        A timeout retains this SAME reference and pending response. A failed
        reply does not imply no Raw/ACK commit. Reconcile the original journal.
        """
        from scripts.runtime_original_native_frame import observation_request

        self._owner()
        check(self.pending is None)
        request = observation_request(request)
        self.pending_observation = canonical(request)
        return self._call("observation", request=request)

    def operating(self, request):
        """Explicit original v4 end/producer/claim request, never automatic replay.

        A timeout keeps the same pending request/bytes. Current peer, original
        v4 service and normal native/central checks are revalidated remotely.
        """
        from gpu_platform_agent.runtime_operating_control import request as validate

        self._owner()
        check(self.pending is None)
        request = validate(request)
        self.pending_observation = canonical(request)
        return self._call("operating", request=request)

    def stop(self):
        answer = self._once("stop")
        check(answer.get("original_child_exited") is True)
        return answer

    def restore(self):
        self._once("restore-route")
        return self._once("restore", identity=self._fresh())

    def retire_unstarted_route(self):
        return self._once("retire-route")

    def cleanup_original(self):
        """Same surviving frame/parent; current Owned checks run remotely."""
        return self._call("cleanup-original")

    def recover_original_raw(
        self, *, capability="allocation", flush=False, committed_prefix_only=False
    ):
        """Existing source/raw only; pending/lost reply is never a new retry."""
        self._owner()  # Reject fork/thread reuse before even a lazy helper import.
        from gpu_platform_agent.runtime_allocation_raw import recovery_options

        options = recovery_options(
            capability=capability, flush=flush, committed_prefix_only=committed_prefix_only
        )
        check(self.pending is None and self.child.poll() is None)
        self.pending_recovery = canonical(options)
        return self._call("recover-raw", **options)

    def restored_ready(self):
        return self._call("restore-ready", identity=self._fresh())

    def close(self):
        self._owner()
        # A pending original reply must be reconciled on this SAME pipe first.
        # No close write was attempted, so do not consume its FIRST-only marker.
        check(not self.close_attempted and self.pending is None)
        self.close_attempted = True
        answer = self._once("close")
        # Caller still observes its original terminal/namespace/credential cleanup.
        # Never close borrowed pipes, terminate, restart or infer physical return.
        return answer

    def observe_closed(self):
        """Keep/read any buffered followup; separately observe the SAME Popen exit."""
        self._owner(allow_closed=True)
        check(self.closed and self.pending is None)
        if self.closed_info is None:
            try:
                answer = self._line()
                check(
                    type(answer) is dict
                    and answer.get("event") == "NativeExecutionCredentialsClosed"
                )
                check(
                    all(
                        answer.get(key) is True
                        for key in (
                            "original_FDs_closed",
                            "original_namespace_restored",
                            "private_credentials_removed",
                        )
                    )
                )
                check(answer.get("authority") is False)
            except TimeoutError:
                raise
            except Exception:
                self.transport_rejected = True
                raise
            self.closed_info = answer
        return dict(
            record=decode_json(canonical(self.closed_info), "original closure record"),
            terminal_exit_code=self.child.poll(),
            GPU_return_or_settlement=False,
        )
