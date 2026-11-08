"""Explicit cleanup-only view of a SAME rejected original activation pipe.

Never repair/re-enable the normal port or consume its unresolved activation.
No new process, FD adoption, activation/start, automatic cleanup or replay.
Unexpected/late/ambiguous replies fail closed; no drain/resynchronization.
Remote original code still performs current pidfd, route, bootstrap and Ready
checks. This transport metadata cannot authorize GPU return or settlement.
"""

import os
import re
import threading
from typing import Any, cast

from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical

from scripts.runtime_original_installer_port import (
    OriginalInstallerOperationRejected,
    OriginalInstallerPort,
    check,
)
from scripts.runtime_original_native_frame import validate_failure_diagnostic


class RejectedActivationCleanup:
    def __init__(self, original, *, plan_sha256):
        check(type(original) is OriginalInstallerPort)
        check(type(plan_sha256) is str and re.fullmatch(r"[a-f0-9]{64}", plan_sha256))
        self.original, self.plan_sha256 = original, plan_sha256
        self.child, self.stdin, self.stdout = original.child, original.stdin, original.stdout
        self.timeout = original.timeout
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.policy = original.policy
        self.pending = None
        self.buffer = b""
        self.effects = set()
        self.restore_acknowledged = self.checked = self.closed = self.rejected = False
        self.closed_info = None
        self.binding = (original, plan_sha256, self.policy, self.pid, self.tid, self.timeout)
        check(not hasattr(original, "_rejected_activation_cleanup"))
        self._owner(claim=False)
        # One append-only local claim, NOT a normal-port flag reset. Losing this
        # view cannot justify creating another view and resending an effect.
        original._rejected_activation_cleanup = self
        self._owner()

    def _owner(self, *, allow_closed=False, claim=True):
        p = self.original
        check(type(p) is OriginalInstallerPort and not self.rejected)
        check(self.binding == (p, self.plan_sha256, self.policy, self.pid, self.tid, self.timeout))
        check(not claim or getattr(p, "_rejected_activation_cleanup", None) is self)
        check(os.getpid() == self.pid == p.pid and threading.get_native_id() == self.tid == p.tid)
        check(p.child is self.child and p.stdin is self.stdin and p.stdout is self.stdout)
        check(self.policy == p.policy == p._policy())
        check(
            p.transport_rejected is True
            and p.pending == "activate"
            and p.effects == {"bind", "activate"}
            and p.buffer == b""
            and p.pending_observation is p.pending_recovery is None
            and not p.closed
            and not p.close_attempted
            and (allow_closed or not self.closed)
        )

    # Reuse bounded byte IO, not its normal-port ownership/authority interface.
    _line = cast(Any, OriginalInstallerPort._line)

    def _fresh(self):
        self._owner()
        value = self.original.fresh_identity()
        self._owner()
        identity(value)
        return value

    def receive_pending(self):
        self._owner()
        check(self.pending is not None)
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
                check("failed" not in answer and "failure_diagnostic" not in answer)
                if operation in {"restore", "restore-ready"}:
                    result = answer.get("transition")
                    check(type(result) is dict)
                    check(
                        result.get("profile") == "gpu-platform-kubelet-route-transition/v1"
                        and result.get("plan_sha256") == self.plan_sha256
                        and result.get("direction") == "restore"
                    )
                    check(
                        all(
                            result.get(k) is False
                            for k in (
                                "runtime_or_GPU_or_accounting_authority",
                                "supervisor_restart_verified",
                                "native_whole_route_verified",
                            )
                        )
                    )
                    if operation == "restore":
                        check(
                            result.get("signal_intent_durable") is True
                            and result.get("signal_return_recorded") is True
                            and type(result.get("original_process_exited")) is bool
                            and result.get("automatic_signal_retry") is False
                        )
                    else:
                        check(
                            result.get("current_original_incarnation_checked") is True
                            and result.get("metadata_route_and_Ready_checked") is True
                            and type(result.get("live_endpoint")) is str
                            and result["live_endpoint"].startswith("unix:///")
                        )
                else:
                    check(operation == "close")
                    check(
                        answer.get("original_frame_closed") is True
                        and answer.get("no_runtime_attempt") is False
                        and answer.get("restored_ready_checked") is True
                    )
        except TimeoutError:
            raise  # SAME pending operation; never resend on a timeout.
        except BaseException:
            self.rejected = True
            raise
        self.pending = None
        if answer.get("failed") is True:
            # An explicit failed cleanup still cannot be automatically retried.
            raise OriginalInstallerOperationRejected(operation, answer.get("failure_diagnostic"))
        if operation == "restore":
            self.restore_acknowledged = True  # NOT kernel death or restoration proof.
        elif operation == "restore-ready":
            self.checked = True
        else:
            self.closed = True
        return answer

    def _once(self, operation, **values):
        self._owner()
        check(operation in {"restore", "restore-ready", "close"})
        check(operation == "restore" or self.restore_acknowledged)
        check(operation != "close" or self.checked)
        check(self.pending is None and operation not in self.effects)
        self.effects.add(operation)  # Before any partial write / unknown outcome.
        return cast(Any, OriginalInstallerPort._call)(self, operation, **values)

    def restore(self):
        return self._once("restore", identity=self._fresh())

    def restored_ready(self):
        self._owner()
        check(self.restore_acknowledged)
        return self._once("restore-ready", identity=self._fresh())

    def close(self):
        self._owner()
        check(self.restore_acknowledged and self.checked)
        return self._once("close")

    def observe_closed(self):
        self._owner(allow_closed=True)
        check(self.closed and self.pending is None)
        if self.closed_info is None:
            try:
                answer = self._line()
                check(type(answer) is dict)
                check(answer.get("event") == "NativeExecutionCredentialsClosed")
                check(
                    all(
                        answer.get(k) is True
                        for k in (
                            "original_FDs_closed",
                            "original_namespace_restored",
                            "bootstrap_journal_prepared",
                            "normal_route_restoration_checked",
                            "private_credentials_removed",
                            "native_root_preserved",
                        )
                    )
                    and all(
                        answer.get(k) is False
                        for k in ("no_runtime_attempt", "no_S1_or_GPU_effects", "authority")
                    )
                )
            except TimeoutError:
                raise
            except BaseException:
                self.rejected = True
                raise
            self.closed_info = canonical(answer)
        return dict(
            record=decode_json(self.closed_info, "original route cleanup terminal"),
            terminal_exit_code=self.child.poll(),
            GPU_return_or_settlement=False,
        )
