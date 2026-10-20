"""Original owner/current custody -> EXISTING S1 raw journal before interpretation.

Internal bounded sensor callbacks are not pluggable authority providers. No BPF
load/attach/rearm, new source/key/table/journal or accounting happens here. Whole
owner loss cannot reconstruct a sensor; an uncertain Begin is retained forever.
"""

import hashlib
import json
import os
from dataclasses import asdict
from functools import wraps
from uuid import UUID

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_gsp_diagnostic as contract

from gpu_platform_agent import runtime_target_driver as driver
from gpu_platform_agent.gsp_allocation_origin import Scope
from gpu_platform_agent.runtime_target_driver import OriginalTargetDriverLifecycle


class GSPRawRejected(ValueError):
    def __init__(self):
        super().__init__("OriginalGSPRawRejected")


class GSPRawStale(GSPRawRejected):
    pass


def check(value):
    if not value:
        raise GSPRawRejected()


def closed(method):
    @wraps(method)
    def call(*args, **kwargs):
        try:
            return method(*args, **kwargs)
        except GSPRawRejected:
            raise
        except Exception:
            raise GSPRawRejected() from None

    return call


class OriginalGSPRawJournal:
    @closed
    def __init__(self, capture):
        check(type(capture) is OriginalTargetDriverLifecycle)
        # A new wrapper in a fork must reject BEFORE an inherited owner RLock.
        check(capture.pid == os.getpid() == capture.authority.owner_pid)
        self.capture = capture
        self.authority, self.target, self.owner = capture.authority, capture.target, capture.owner
        self.journal, self.pid = self.authority.journal, os.getpid()
        self.pin = self._policy()
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            self._current()
            if not hasattr(capture, "gsp_diagnostic_lost_modes"):
                capture.gsp_diagnostic_lost_modes = frozenset()
            check(type(capture.gsp_diagnostic_lost_modes) is frozenset)

    def _scope_lost(self, mode):
        # Sticky in the SAME original owner object before uncertain persistence.
        # A fresh wrapper cannot launder an observed loss if End COMMIT failed.
        self.capture.gsp_diagnostic_lost_modes |= frozenset({mode})

    def __repr__(self):
        return "OriginalGSPRawJournal(<no allocation or physical authority>)"

    def _policy(self):
        return (self.capture, self.authority, self.target, self.owner, self.journal, self.pid)

    def _current(self):
        check(os.getpid() == self.pid and self.pin == self._policy())
        check(self.capture.authority is self.authority and self.capture.owner is self.owner)
        check(self.authority.journal is self.journal and self.capture.target is self.target)
        # Reuse essential creator/S1/cgroup/central Owned/module custody, NOT
        # the health of unrelated old RM/UVM probes. Those histories and their
        # GAPs remain unchanged and still cannot become physical authority.
        self.capture._binding()
        driver._loaded_profile(self.capture.original_current)
        check(self.journal.state().get("gpu_allocation_open") is not None)

    def _entry(self, mode):
        contract.frame_sizes(mode)
        return self.journal.state().get("gsp_diagnostics", {}).get(mode)

    def _cas(self, expected_head):
        if expected_head != self.journal.state()["head"]:
            raise GSPRawStale()

    def _base(self, begin):
        return {n: begin[n] for n in ("profile", "mode", "capture_epoch", *contract.FALSE.split())}

    def _append(self, kind, value):
        self.journal.append(kind, contract.record_id(self.journal.binding, kind, value), value)

    @closed
    def begin(self, mode, capture_epoch, *, expected_head):
        check(os.getpid() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            self._current()
            entry = self._entry(mode)
            if entry is not None:
                check(entry["begin"]["capture_epoch"] == capture_epoch)
                self._current()
                return entry["begin"]
            self._cas(expected_head)
            state = self.journal.state()
            value = dict(
                profile=contract.PROFILE,
                mode=mode,
                capture_epoch=capture_epoch,
                open_sha256=digest(state["gpu_allocation_open"]),
                ready_sha256=digest(state["gpu_driver_capture_ready"]),
                **{n: False for n in contract.FALSE.split()},
            )
            # Commit BEFORE a future loader opens/arms any observing FD.
            self._append("GSPDiagnosticBegin", value)
            self._current()
            return value

    @closed
    def ready(self, mode, links, *, expected_head):
        check(os.getpid() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            self._current()
            entry = self._entry(mode)
            check(entry is not None and "end" not in entry)
            value = self._base(entry["begin"]) | dict(
                begin_sha256=digest(entry["begin"]), links=links
            )
            if "ready" in entry:
                check(canonical(value) == canonical(entry["ready"]))
                self._current()
                return entry["ready"]
            self._cas(expected_head)
            self._append("GSPDiagnosticReady", value)
            self._current()
            return value

    @closed
    def retain(self, mode, read_frames, *, expected_head):
        """Read once under original custody; commit bounded RAW before any parser.

        A crash/response loss after COMMIT replays these exact bytes, not another
        read. A scope change after read prevents interpretation but does not erase
        already collected raw. Callback failures expose no exception/raw text.
        """
        check(os.getpid() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            self._current()
            entry = self._entry(mode)
            check(mode not in self.capture.gsp_diagnostic_lost_modes)
            check(entry is not None and "ready" in entry)
            if "raw" in entry:
                check(entry["raw"]["current_after_read"] is True)
                check(contract.complete_copy_metadata(mode, entry["raw"]["status"]))
                check(not contract.missed(entry["raw"]["links"]))
                check(entry.get("end", {}).get("reason") not in {"ScopeLost", "Gap", "OwnerLost"})
                self._current()
                return entry["raw"]
            check("end" not in entry and callable(read_frames))
            check("read" not in entry)  # Uncertain read intent never resamples after restart.
            self._cas(expected_head)
            self._append(
                "GSPDiagnosticRead",
                self._base(entry["begin"]) | dict(begin_sha256=digest(entry["begin"])),
            )
            self._current()  # Intent commit/response loss cannot grant a later read.
            try:
                projection, links = read_frames()
                check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
                check(projection["mode"] == mode)
                frames = projection["frames"]
                status = json.loads(canonical(projection["status"]))
                links = json.loads(canonical(links))
                contract.capture_status(mode, status)
                check(type(frames) is tuple and len(frames) == len(contract.frame_sizes(mode)))
                check(
                    all(
                        type(f) is bytes and len(f) == size
                        for f, size in zip(frames, contract.frame_sizes(mode), strict=True)
                    )
                )
                contract.links(links, entry["ready"]["links"], mode=mode)
            except Exception:
                self._append(
                    "GSPDiagnosticEnd",
                    self._base(entry["begin"])
                    | dict(
                        begin_sha256=digest(entry["begin"]),
                        links=entry["ready"]["links"],
                        reason="ReadFailed",
                        resources_closed=False,
                    ),
                )
                raise GSPRawRejected() from None
            current = True
            try:
                self._current()
            except Exception:
                current = False
                self._scope_lost(mode)
            value = self._base(entry["begin"]) | dict(
                begin_sha256=digest(entry["begin"]),
                links=links,
                frames=contract.encode_frames(mode, frames),
                raw_sha256=hashlib.sha256(b"".join(frames)).hexdigest(),
                current_after_read=current,
                status=status,
            )
            self._append("GSPDiagnosticRaw", value)
            # No semantic parser/checksum/derived handle is invoked before COMMIT.
            if not current:
                self._append(
                    "GSPDiagnosticEnd",
                    self._base(entry["begin"])
                    | dict(
                        begin_sha256=digest(entry["begin"]),
                        links=links,
                        reason="ScopeLost",
                        resources_closed=False,
                    ),
                )
                raise GSPRawRejected()
            if not contract.complete_copy_metadata(mode, status) or contract.missed(links):
                self._append(
                    "GSPDiagnosticEnd",
                    self._base(entry["begin"])
                    | dict(
                        begin_sha256=digest(entry["begin"]),
                        links=links,
                        reason="Gap",
                        resources_closed=False,
                    ),
                )
                raise GSPRawRejected()
            try:
                self._current()
            except Exception:
                self._scope_lost(mode)
                self._append(
                    "GSPDiagnosticEnd",
                    self._base(entry["begin"])
                    | dict(
                        begin_sha256=digest(entry["begin"]),
                        links=links,
                        reason="ScopeLost",
                        resources_closed=False,
                    ),
                )
                raise GSPRawRejected() from None
            return value

    @closed
    def end(self, mode, *, reason, resources_closed, links, expected_head):
        check(os.getpid() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            # End records only local reported cleanup. No permission to read or
            # rearm a sensor is granted, including on explicit scope-loss cleanup.
            check(self.pin == self._policy() and self.authority.journal is self.journal)
            entry = self._entry(mode)
            check(entry is not None)
            value = self._base(entry["begin"]) | dict(
                begin_sha256=digest(entry["begin"]),
                reason=reason,
                resources_closed=resources_closed,
                links=links,
            )
            if "end" in entry:
                check(canonical(value) == canonical(entry["end"]))
                return entry["end"]
            self._cas(expected_head)
            if reason == "Planned":
                self._current()
            if reason == "ScopeLost":
                self._scope_lost(mode)
            self._append("GSPDiagnosticEnd", value)
            return value

    @closed
    def cleanup(self, mode, *, resources_closed, expected_head):
        """Append reported local cleanup AFTER End, never overwrite a GAP.

        No fresh observation/admission rights, rearm, physical or continuity
        grant. Failed/uncertain cleanup remains immutable and cannot retry FDs.
        """
        check(os.getpid() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            check(self.pin == self._policy() and self.authority.journal is self.journal)
            entry = self._entry(mode)
            check(entry is not None and "end" in entry)
            value = self._base(entry["begin"]) | dict(
                begin_sha256=digest(entry["begin"]), resources_closed=resources_closed
            )
            if "cleanup" in entry:
                check(canonical(value) == canonical(entry["cleanup"]))
                return entry["cleanup"]
            self._cas(expected_head)
            self._append("GSPDiagnosticCleanup", value)
            return value

    @closed
    def origin_scope(self, send_function):
        """Derive source/execution/cgroup labels from original signed S1, not JSON.

        Function base remains an unqualified loader input; returned Scope is not
        an authentication token, source key, generation or authority grant.
        """
        check(os.getpid() == self.pid)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            self._current()
            entry = self._entry("allocation-request")
            check(entry is not None and "end" not in entry)
            state = self.journal.state()
            opened = state["gpu_allocation_open"]
            registered = opened["registered"]["registration"]
            capture = state["gpu_driver_capture_ready"]["capture"]
            epoch = entry["begin"]["capture_epoch"]
            scope = Scope(
                **{n: self.journal.binding[n] for n in ("cluster_uid", "node_uid", "boot_id")},
                source_uid=registered["source_id"],
                source_revision=registered["revision"],
                execution_uid=opened["snapshot"]["allocation"]["attempt_id"],
                capture_epoch=epoch,
                epoch=(UUID(epoch).int & (2**64 - 1)) or 1,
                group_id=capture["cgroup"]["inode"],
                level=capture["ancestor_level"],
                send_function=send_function,
            )
            check(asdict(scope)["group_id"] == opened["cgroup"]["inode"])
            self._current()
            return scope

    @closed
    def dispatch_scope(self, *, mode=contract.HISTORY_MODE):
        """Prospective labels from SAME original S1/current, never supplied JSON.

        These labels bind a future native capture to its owner/execution. They
        are not key attestation, whole inventory or permission to recover a
        previous capture after owner loss.
        """
        from gpu_platform_agent.rm_dispatch_completion import Scope as DispatchScope

        check(os.getpid() == self.pid)
        check(type(mode) is str and mode in contract.CHUNK_MODES)
        with self.owner.metadata, self.authority.lease(self.target, "state"):
            self._current()
            entry = self._entry(mode)
            check(entry is not None and "end" not in entry)
            state = self.journal.state()
            opened = state["gpu_allocation_open"]
            registered = opened["registered"]["registration"]
            capture = state["gpu_driver_capture_ready"]["capture"]
            epoch = entry["begin"]["capture_epoch"]
            scope = DispatchScope(
                **{n: self.journal.binding[n] for n in ("cluster_uid", "node_uid", "boot_id")},
                source_uid=registered["source_id"],
                source_revision=registered["revision"],
                execution_uid=opened["snapshot"]["allocation"]["attempt_id"],
                capture_epoch=epoch,
                epoch=(UUID(epoch).int & (2**64 - 1)) or 1,
                group_id=capture["cgroup"]["inode"],
                level=capture["ancestor_level"],
            )
            check(scope.group_id == opened["cgroup"]["inode"])
            self._current()
            return scope
