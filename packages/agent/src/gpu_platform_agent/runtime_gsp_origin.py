"""Original S1 -> owned prospective GSP origin FDs -> existing raw journal.

Internal install port only, not an independent source authentication/physical
profile or a CLI admission shortcut. No caller address/handle/epoch/FD inputs,
pin/recovery/rearm, archive relay or accounting. Actual ARM kernel qualification
is separate from CPU TEST syscall fixtures; raw remains diagnostic-only.
"""

import os
import threading
from typing import cast
from uuid import uuid4

from gpu_platform_evidence import runtime_gsp_diagnostic as contract

from gpu_platform_agent.gsp_actor_port import _OriginPort
from gpu_platform_agent.gsp_origin_trace import _OriginTrace, resolve_send
from gpu_platform_agent.runtime_gsp_raw import GSPRawStale, OriginalGSPRawJournal, check, closed
from gpu_platform_agent.runtime_rm_cleanup_probe import _context
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile

MODE = "allocation-request"
PROFILE = "runtime-original-gsp-allocation-origin/v1"


def opt_in(value):
    """Closed installation option, not an RPC provider or an authority bit."""
    if "gsp_origin_observation" not in value:
        check(
            "gsp_observer" not in value
            and "rm_history_observation" not in value
            and "observation_control" not in value
        )
        return False
    from gpu_platform_evidence.runtime_target_driver import PROFILES

    check(
        type(value["gsp_origin_observation"]) is str and value["gsp_origin_observation"] == PROFILE
    )
    check(
        type(value.get("target_driver_observation")) is str
        and value["target_driver_observation"] in PROFILES
    )
    if "gsp_observer" in value:
        from gpu_platform_agent.runtime_gsp_observer import inputs

        inputs(value["gsp_observer"])
    if "rm_history_observation" in value:
        from gpu_platform_agent.runtime_rm_history_capture import PROFILES as HISTORY_PROFILES

        check(type(value["rm_history_observation"]) is str)
        check(value["rm_history_observation"] in HISTORY_PROFILES)
    if "observation_control" in value:
        from gpu_platform_agent.runtime_observation_lifetime import inputs as control_inputs
        from gpu_platform_agent.runtime_rm_history_capture import CLIENT_STORAGE_PROFILE

        check(
            "gsp_observer" in value
            and value.get("rm_history_observation") == CLIENT_STORAGE_PROFILE
        )
        control_inputs(value["observation_control"])
    return True


class OriginalGSPOriginCapture:
    MODE = MODE

    @closed
    def __init__(self, capture):
        self.recorder = OriginalGSPRawJournal(capture)  # Exact original PID BEFORE locks.
        self.owner = (os.getpid(), threading.get_native_id())
        self.threaded = self.threaded_pin = capture.threaded
        check(type(self.threaded) is bool)
        self.actor = self.actor_pin = None
        if self.threaded:
            from gpu_platform_agent.runtime_target_driver_actor import OriginalTargetTraceActor

            check(
                type(capture.actor) is OriginalTargetTraceActor
                and capture.actor is capture.actor_pin
            )
            self.actor = self.actor_pin = capture.actor
        self.started = self.closed = False
        self.trace = None
        self.close_result = None
        self.end_links = None

    def __repr__(self):
        return "OriginalGSPOriginCapture(<no source/physical/accounting authority>)"

    def _owned(self):
        check(self.owner[0] == os.getpid() and self.threaded is self.threaded_pin)
        check(self.threaded or self.owner[1] == threading.get_native_id())
        check(type(self.recorder) is OriginalGSPRawJournal)
        check(self.actor is self.actor_pin)
        if self.threaded:
            check(self.recorder.capture.actor is self.actor)

    def _current(self):
        self._owned()
        self.recorder._current()

    @closed
    def start(self, *, expected_head):
        self._owned()
        r = self.recorder
        with r.owner.metadata, r.authority.lease(r.target, "state"):
            self._current()
            check(not self.started and not self.closed and r._entry(self.MODE) is None)
            r._cas(expected_head)
            # Read-only exact ARM/root/PIDns/module/hash/symbol checks BEFORE
            # consuming Begin or creating FDs. Addresses never leave Scope.
            if self.threaded:
                assert self.actor is not None
                port = self.actor.origin.port
                send = port.prepare(self._current)
                original = None
            else:
                original, _, _ = _context(
                    r.journal.binding["boot_id"], self._current, driver=True, thread_bound=True
                )
                _compiled_profile(original)
                send = resolve_send(original)
            self.started = True  # No second attach after any uncertain install.
            try:
                r.begin(self.MODE, str(uuid4()), expected_head=expected_head)
                scope = r.origin_scope(send)
                if self.threaded:
                    self.trace = port
                    port.install(scope, self._current)
                else:
                    self.trace = _OriginTrace(original, scope)
                    self.trace.__enter__()  # Both links live, private map STILL disarmed.
                r.ready(
                    self.MODE, self.trace.baseline_coverage, expected_head=r.journal.state()["head"]
                )
                self._current()
                if self.threaded:
                    port.arm(self._current)
                else:
                    self.trace.arm()  # ONE atomic word transition only AFTER durable Ready.
                self._current()
            except BaseException:
                self._finish("Gap")
                raise
            return r._entry(self.MODE)["ready"]

    def _trace_types(self):
        return {_OriginTrace, _OriginPort}

    def _sample(self):
        return (
            cast(_OriginPort, self.trace).sample(self._current)
            if self.threaded
            else cast(_OriginTrace, self.trace).sample()
        )

    @closed
    def retain(self, *, expected_head):
        self._owned()
        r = self.recorder
        with r.owner.metadata:
            check(self.started and not self.closed and type(self.trace) in self._trace_types())
            leased = False
            try:
                with r.authority.lease(r.target, "state"):
                    leased = True
                    return r.retain(
                        self.MODE,
                        self._sample,
                        expected_head=expected_head,
                    )
            except GSPRawStale:
                raise  # A stale reader cannot stop someone else's live capture.
            except BaseException:
                if not leased:
                    self._finish("Gap")  # Close locally BEFORE failed receipt admission.
                    raise
                try:
                    entry = r._entry(self.MODE)
                except BaseException:
                    self._close_owned()  # Even a lost journal cannot gate local cleanup.
                    raise
                if (
                    entry is not None
                    and "raw" in entry
                    and "end" not in entry
                    and entry["raw"]["current_after_read"] is True
                    and self.MODE not in r.capture.gsp_diagnostic_lost_modes
                ):
                    # Raw COMMIT response uncertainty: SAME owner may replay
                    # the exact retained bytes without touching the sensor.
                    raise
                # No timer or resampling. Cleanup only original FDs even if
                # current rights were revoked; preserve any original End/GAP.
                self._finish("Gap")
                raise

    def _close_owned(self):
        self._owned()
        if self.close_result is None:
            self.closed = True  # Consumed BEFORE any DISABLE/close syscall.
            self.close_result = False
            if self.trace is None:
                self.end_links = []
                self.close_result = True
            else:
                try:
                    self.end_links = self.trace.final_links()
                except Exception:
                    self.end_links = None
                try:
                    self.trace.close()
                    self.close_result = self.trace.close_result is True
                except Exception:
                    pass  # Signed false cleanup, never adopt/retry numeric FDs.

    def _finish(self, reason):
        r = self.recorder
        self._close_owned()
        entry = r._entry(self.MODE)
        if entry is None:
            return None
        if "end" not in entry:
            rows = self.end_links
            if "ready" not in entry:
                # Locally installed FDs are still closed above, but an
                # uncommitted Ready cannot supply a signed link identity.
                rows = []
                reason = "Gap"
            elif rows is None or not rows:
                rows = entry.get("raw", entry.get("ready", {})).get("links", [])
                reason = "Gap"  # Last retained metadata, not current final coverage.
            if reason == "Planned":
                try:
                    self._current()
                except Exception:
                    reason = "ScopeLost"
                if not self.close_result or contract.missed(rows):
                    reason = "Gap"
            r.end(
                self.MODE,
                reason=reason,
                resources_closed=self.close_result,
                links=rows,
                expected_head=r.journal.state()["head"],
            )
        result = r.cleanup(
            self.MODE, resources_closed=self.close_result, expected_head=r.journal.state()["head"]
        )
        check(self.close_result)
        return result

    @closed
    def close(self, *, reason, expected_head):
        self._owned()  # No inherited RLock/foreign FD touch in a fork/thread.
        check(type(reason) is str and reason in {"Planned", "ScopeLost", "OwnerLost", "Gap"})
        r = self.recorder
        # Local owned cleanup MUST precede acquiring a potentially unavailable
        # authority lease for signed End/Cleanup. Reuse the SAME metadata ->
        # journal mutex order for CAS, without granting sampling/admission.
        with r.owner.metadata, r.authority.mutex:
            check(r.pin == r._policy())
            if not self.closed:
                try:
                    state = r.journal.state()
                except Exception:
                    self._close_owned()  # Bad/unavailable journal is not a new FD-cleanup gate.
                    raise
                if expected_head != state["head"]:
                    raise GSPRawStale()  # One signed snapshot under SAME mutex, no second preflight.
                if reason == "Planned":
                    entry = state.get("gsp_diagnostics", {}).get(self.MODE)
                    check(entry is not None and "raw" in entry)
            return self._finish(reason)

    @closed
    def _dispose(self):
        """Exact owner's terminal metadata cleanup, NEVER a Planned/GPU end.

        Unlike the explicit reader CAS this cannot be selected by a stale RPC.
        Receipt admission failure must not strand this owner's observing FDs.
        """
        self._owned()
        r = self.recorder
        with r.owner.metadata, r.authority.mutex:
            check(r.pin == r._policy())
            return self._finish("Gap")
