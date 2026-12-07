"""Same parent for original bootstrap, existing admission/observer/native order.

Explicit caller-driven steps, no discovery/restart/automatic retry/close/refund.
The existing native frames and central usage/release own effects and authority.
This transcript records installer operations, never reconstructible FD custody.
"""

import hashlib
import os
import threading
import time
from pathlib import Path

from gpu_platform_agent.runtime_operating_control import request as operating_request
from gpu_platform_evidence import canonical

from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_first_serving import OriginalServingSequence
from scripts.runtime_original_installer_startup import OriginalInstallerStartup, packet


def check(value):
    if not value:
        raise ValueError("FirstPilotDriverRejected")


OBSERVER_PROGRESS = frozenset(
    {
        "RegistrationConfirmed",
        "NRIObjectCreated",
        "StageAccepted",
        "StagePending",
        "ObserverCreated",
        "ObserverPending",
        "PublisherObjectCreated",
        "PublisherObjectsCurrent",
    }
)
TERMINAL_FLAGS = (
    "original_FDs_closed",
    "original_namespace_restored",
    "bootstrap_journal_prepared",
    "no_runtime_attempt",
    "no_S1_or_GPU_effects",
    "normal_route_restoration_checked",
    "private_credentials_removed",
    "native_root_preserved",
    "authority",
)


class FirstPilotDriver:
    def __init__(self, startups, observer, boot_ids, directory, *, clock=None):
        check(type(startups) is dict and len(startups) == 2 and set(startups) == set(boot_ids))
        check(
            all(
                type(s) is OriginalInstallerStartup
                and s.expected["node_uid"] == uid
                and s.expected["boot_id"] == boot_ids[uid]
                for uid, s in startups.items()
            )
        )
        check(len({id(s.port.child) for s in startups.values()}) == 2)
        check(
            all(
                callable(getattr(observer, k, None))
                for k in ("preflight", "prepare", "ready", "advance_once")
            )
        )
        self.startups, self.observer, self.boots = dict(startups), observer, dict(boot_ids)
        self.directory = create_directory(Path(directory))
        self.evidence_pin = directory_pin(self.directory)
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.clock = clock
        self.pin = self._policy()
        self.sequence = None
        self.admission_attempted = False
        self.pair_bootstrap_attempted = False
        self.closed = False
        self.closure_retained = False
        self.progressing = False
        self.index = 0
        self._save(
            "prepared",
            dict(
                node_uids=sorted(startups),
                same_original_parent_required=True,
                physical_authority=False,
            ),
        )

    def _policy(self):
        return (
            tuple((u, id(s), id(s.port), id(s.port.child)) for u, s in self.startups.items()),
            id(self.observer),
            canonical(self.boots),
            id(self.clock),
            str(self.directory),
            self.evidence_pin,
        )

    def _owner(self, *, allow_closed=False):
        check(
            (allow_closed or not self.closed)
            and self.pid == os.getpid()
            and self.tid == threading.get_native_id()
            and self.pin == self._policy()
        )
        current_directory(self.directory, self.evidence_pin)

    def _save(self, event, value, *, allow_closed=False):
        self._owner(allow_closed=allow_closed)
        self.index += 1
        _write_new(
            self.directory / (str(self.index).zfill(5) + "-" + event + ".json"),
            canonical(value),
            0o600,
        )
        fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def preflight(self):
        self._owner()
        check(not self.admission_attempted and self.sequence is None)
        for startup in self.startups.values():
            startup.port.reject_kubelet_dependent_route_control()
        self.observer.preflight()
        self._owner()

    def bootstrap_once(self, uid, inputs):
        self._owner()
        self._bootstrap_raw_once(uid, packet(inputs))

    def _bootstrap_raw_once(self, uid, raw):
        self._owner()
        check(not self.admission_attempted and uid in self.startups)
        startup = self.startups[uid]
        check(not startup.write_attempted)
        self._save(
            "bootstrap-intent",
            dict(
                node_uid=uid,
                private_wire_sha256=hashlib.sha256(raw).hexdigest(),
                raw_or_credentials_recorded=False,
                automatic_retry=False,
            ),
        )
        startup.send(raw)
        self._owner()

    def bootstrap_pair_once(self, inputs):
        """Validate both, recheck prerequisites, then send BOTH before any wait.

        Original image preparation can be slow; do not serialize one node's
        cache wait ahead of the other's original request. A pending reply keeps
        its same startup/pipe. Partial sends keep all original objects and may
        never replay this pair; observation/rollback/closure stay explicit.
        """
        self._owner()
        check(not self.pair_bootstrap_attempted and not self.admission_attempted)
        check(type(inputs) is dict and set(inputs) == set(self.startups))
        check(all(not s.write_attempted for s in self.startups.values()))
        packets = {uid: packet(inputs[uid]) for uid in self.startups}
        for uid, raw in packets.items():
            self.startups[uid].validate_packet(raw)
        self.preflight()  # SAME observer/capacity before any private wire write.
        self._owner()
        for uid, raw in packets.items():
            self.startups[uid].validate_packet(raw)  # Catch drift across prerequisite reads.
        self.pair_bootstrap_attempted = True  # BEFORE the first intent/send.
        self._save("pair-bootstrap-intent", dict(node_uids=sorted(packets), automatic_retry=False))
        for uid, raw in packets.items():
            self._bootstrap_raw_once(uid, raw)

    def observe_bootstrap(self, uid):
        self._owner()
        check(uid in self.startups and not self.admission_attempted)
        startup = self.startups[uid]
        check(startup.ready is None)
        port = startup.receive_ready()  # timeout retains SAME handle/buffer
        self._owner()
        check(port is startup.port)
        self._save(
            "bootstrap-observed",
            dict(
                node_uid=uid,
                ready_sha256=startup.ready["originals_sha256"],
                source_or_physical_authority=False,
            ),
        )
        return port

    def _current(self):
        self._owner()
        for startup in self.startups.values():
            check(startup.ready is not None)
            startup.current_bootstrap()
            self._owner()

    def request_admission(self, *args, check_frontend=None, **kwargs):
        self._owner()
        check(not self.admission_attempted and self.sequence is None)
        for startup in self.startups.values():
            startup.port.reject_kubelet_dependent_route_control()
        self._current()

        def ready(uid):
            startup = self.startups[uid]
            check(startup.ready is not None and check_frontend is not None)
            return check_frontend(uid, startup.ready["originals"]["listener_path"])

        self.admission_attempted = True  # before existing sequence/API mutation
        self.sequence = OriginalServingSequence(
            {u: s.port for u, s in self.startups.items()},
            self.observer,
            self.boots,
            self.directory / "sequence",
            clock=self.clock,
            frontend_ready=ready if check_frontend is not None else None,
        )
        return self.sequence.request_admission(*args, **kwargs)

    def observe_members_once(self, owner, read_pods):
        self._owner()
        check(self.sequence is not None)
        assert self.sequence is not None
        return self.sequence.observe_members_once(owner, read_pods)

    def advance_observer_once(self, uid):
        """Advance independent evidence under its own fresh authority checks.

        The observer rechecks the current Group/member graph, deadline, source
        and Kubernetes authority. Do not serialize both native pipe polls ahead
        of each metadata step. Admission and every native launch step retain
        their original-current barriers; observation grants no native authority.
        """
        self._owner()
        check(self.sequence is not None and self.sequence.phase == "awaiting-observer")
        result = self.observer.advance_once(uid)
        self._owner()
        return result

    def launch_once(self):
        self._owner()
        check(self.sequence is not None)
        assert self.sequence is not None
        return self.sequence.launch_once()

    def progress_prepared(self, owner, read_pods, *, max_rounds):
        """Bounded SAME-caller progress after the ONE existing admission.

        Remove command round trips, not authority/Ready/deadline checks. Each
        node advances one original journal operation per round. Only both
        PublisherObjectsCurrent results permit *asking* the existing launch
        path, which still independently checks both observers and originals
        before every native effect. Pending preserves these SAME objects.

        No admission/restart, cached permission, exception retry, background
        worker, automatic stop/close/refund or reconstruction from a receipt.
        A provider error propagates immediately with its partial journal kept.
        """
        self._owner()
        check(type(max_rounds) is int and 1 <= max_rounds <= 64)
        check(
            self.admission_attempted
            and self.sequence is not None
            and callable(read_pods)
            and not self.progressing
        )
        assert self.sequence is not None
        check(self.sequence.phase in {"awaiting-members", "awaiting-observer"})
        prepared = self.sequence
        self.progressing = True
        began = time.monotonic()

        def original():
            self._owner()
            check(self.sequence is prepared)
            prepared._owner()

        def receipt(rounds, *, launched=False):
            original()
            return dict(
                phase=prepared.phase,
                rounds=rounds,
                elapsed_ms=max(0, int((time.monotonic() - began) * 1000)),
                frontend_requested=launched,
                observation_pending=not launched,
                physical_or_accounting_authority=False,
                automatic_admission_restart_or_refund=False,
            )

        try:
            for step in range(1, max_rounds + 1):
                original()
                check(prepared.phase in {"awaiting-members", "awaiting-observer"})
                self._save("progress-round-intent", receipt(step))
                if prepared.phase == "awaiting-members":
                    if not self.observe_members_once(owner, read_pods):
                        self._save("progress-members-pending", receipt(step))
                        continue
                progress = {}
                for uid in self.startups:
                    result = self.advance_observer_once(uid)
                    original()
                    check(result in OBSERVER_PROGRESS)
                    progress[uid] = result
                self._save("progress-observer-round", dict(nodes=progress, **receipt(step)))
                if all(value == "PublisherObjectsCurrent" for value in progress.values()):
                    # Status labels are only a scheduling hint. No label,
                    # receipt, Pod state or elapsed time substitutes for Ready.
                    launched = self.launch_once()
                    original()
                    check(type(launched) is bool)
                    if launched:
                        answer = receipt(step, launched=True)
                        self._save("progress-frontend-returned", answer)
                        return answer
            answer = receipt(max_rounds)
            self._save("progress-budget-returned", answer)
            return answer
        finally:
            self.progressing = False

    def rollback(self):
        self._owner()
        check(self.sequence is not None)
        assert self.sequence is not None
        return self.sequence.rollback()

    def retire_unstarted_route(self, node):
        self._owner()
        check(self.sequence is not None)
        assert self.sequence is not None
        return self.sequence.retire_unstarted_route(node)

    def observe_originals_once(self):
        self._owner()
        check(self.sequence is not None)
        assert self.sequence is not None
        return self.sequence.observe_originals_once()

    def operate(self, node_uid, request):
        """Pass an explicit request to the same original node after frontend start."""
        self._owner()
        sequence = self.sequence
        check(sequence is not None)
        assert sequence is not None
        sequence._owner()
        check(
            sequence.phase
            in {"frontend-started", "central-stop-attempted", "central-stop-uncertain"}
            and sequence.started == set(self.startups)
            and node_uid in self.startups
        )
        port = self.startups[node_uid].port
        check(port is sequence.originals[node_uid] and port.pending is None)
        request = operating_request(request)
        self._save("operating-intent", dict(node_uid=node_uid, request=request))
        answer = port.operating(request)
        self._save("operating-returned", dict(node_uid=node_uid, answer=answer))
        return answer

    def observe_operating(self, node_uid):
        """Read the retained response only, including after an uncertain stop."""
        self._owner()
        check(node_uid in self.startups)
        port = self.startups[node_uid].port
        check(port.pending == "operating")
        answer = port.receive_pending()
        self._save("operating-returned", dict(node_uid=node_uid, answer=answer))
        return answer

    def stop_group_once(self, owner, revision, key):
        self._owner()
        check(self.sequence is not None)
        assert self.sequence is not None
        return self.sequence.stop_group_once(owner, revision, key)

    def observe_stop_once(self, owner):
        self._owner()
        check(self.sequence is not None)
        assert self.sequence is not None
        return self.sequence.observe_stop_once(owner)

    def close(self):
        """Close prepared originals; a later call only observes a pending close.

        Before admission, a timeout on the first node must not make the second
        node permanently unclosable. Keep the same port/partial reply, never
        resend its close, and proceed only after that original reply validates.
        Post-admission restoration remains the existing sequence's contract.
        """
        self._owner()
        if self.sequence is not None:
            self.sequence.close()  # existing actual native restore/child safety checks
        else:
            for startup in self.startups.values():
                check(startup.ready is not None)  # unknown startup cannot be adopted/closed
            for startup in self.startups.values():
                port = startup.port
                port._owner(allow_closed=True)
                if port.closed:
                    check(port.close_attempted)
                elif port.close_attempted:
                    check(port.pending == "close")
                    port.receive_pending()  # SAME original request; no transport write.
                else:
                    self._save(
                        "preparation-close-intent",
                        dict(node_uid=startup.expected["node_uid"], automatic_retry=False),
                    )
                    port.close()
                self._owner()
        self._save(
            "close-requested", dict(same_originals=True, physical_return_or_accounting=False)
        )
        self.closed = True

    def observe_closed(self):
        self._owner(allow_closed=True)
        check(self.closed)
        result = {uid: s.port.observe_closed() for uid, s in self.startups.items()}
        if not self.closure_retained and all(
            type(row["terminal_exit_code"]) is int and row["terminal_exit_code"] == 0
            for row in result.values()
        ):
            terminals = {}
            for uid, row in result.items():
                record = row["record"]
                flags = {name: record[name] for name in TERMINAL_FLAGS if name in record}
                check(all(type(value) is bool for value in flags.values()))
                terminals[uid] = dict(
                    record=dict(event=record["event"], **flags),
                    terminal_exit_code=0,
                    GPU_return_or_settlement=False,
                )
            self._save("original-terminals-observed", terminals, allow_closed=True)
            self.closure_retained = True
        return result
