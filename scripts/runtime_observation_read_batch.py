"""One ORIGINAL NRI sandwich around helper/local/publisher reads, not cached Ready.

The paired barrier still runs two cross-node rounds before EVERY native effect.
Each batch rechecks current source/Pod/node/boot/subject/GET/log before and after
all IO; helper and publisher rights/UID/spec/current raw checks remain local to
their actual reads. No scope/permission/Ready token is reusable by another call.
"""

import copy
import os
import threading

from gpu_platform_evidence import canonical

from scripts import nri_s1_live_session_lifecycle as lifecycle
from scripts.runtime_live_publisher_link import LivePublisherLink
from scripts.runtime_observer_ready_files import RuntimeReadyFilesReader


def check(value):
    if not value:
        raise ValueError("OriginalObservationReadBatchRejected")


class OriginalObservationReadBatch:
    def __init__(self, files, link):
        check(type(files) is RuntimeReadyFilesReader and type(link) is LivePublisherLink)
        check(link.read_runtime_ready is files and link.reader.journal is files.journal)
        check(link.reader.api is files.api)
        check(canonical(link.reader.registered) == canonical(files.registered))
        self.files, self.link = files, link
        self.api, self.journal = files.api, files.journal
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.reading = False
        self.pin = self._pin()

    def _pin(self):
        return (
            id(self.files),
            id(self.link),
            id(self.api),
            id(self.journal),
            id(self.link.reader),
            id(self.link.read_runtime_ready),
            self.files.pin,
            self.link.pin,
            canonical(
                (
                    self.files.registered,
                    self.files.helper,
                    self.files.prefix,
                    self.files.manifest_sha256,
                )
            ),
            canonical(self.link.reader.registered),
            canonical(self.link.journal.plan),
        )

    def _owner(self):
        check(os.getpid() == self.pid and threading.get_native_id() == self.tid)
        check(self.pin == self._pin())
        check(self.files.api is self.link.reader.api is self.api)
        check(self.files.journal is self.link.reader.journal is self.journal)
        check(self.link.read_runtime_ready is self.files)

    def __call__(self):
        read = self.begin()
        try:
            result = read.read()
            read.finish()
            return result
        finally:
            read.close()

    def begin(self):
        self._owner()  # Before inherited journal locks, transport or private IO.
        check(not self.reading)
        self.reading = True
        try:
            head = self.journal.snapshot()["event_head"]
            before = lifecycle.observe_session_ready(
                self.api,
                self.journal,
                expected_subject=self.journal.header["expected_subject"],
                expected_event_head=head,
            )
            check(not before["terminal_observed"])
            return _OriginalObservationRead(self, head, before)
        except BaseException:
            self.reading = False
            raise


class _OriginalObservationRead:
    """Ephemeral read context only; never a reusable permission or Ready token.

    The paired caller may perform its two cross-node read rounds inside ONE
    original source pre/post sandwich. It must finish every source before
    returning Ready and close every context even on error. A later native
    effect always begins entirely fresh contexts and current checks.
    """

    def __init__(self, batch, head, report):
        self.batch, self.head, self.report = batch, head, copy.deepcopy(report)
        self.policy = canonical((head, report))
        self.helper = None
        self.closed = self.finished = self.failed = False
        self.reads = 0

    def _owner(self):
        self.batch._owner()
        check(not self.closed and not self.finished and not self.failed and self.batch.reading)
        check(canonical((self.head, self.report)) == self.policy)
        check(self.batch.journal.snapshot()["event_head"] == self.head)

    def read(self):
        self._owner()
        check(self.reads < 2)
        self.reads += 1
        try:
            if not self.report["observer_ready"]:
                # Pending is deny-only; do not exec helper/outbox on its behalf.
                return dict(report=copy.deepcopy(self.report), ready=None, plan=None, prefix=None)
            result, helper = self.batch.files._read_original(self.report)
            check(self.helper is None or self.helper == helper)
            self.helper = helper
            prefix = self.batch.link._read_original_prefix(self.report, result["ready"])
            self._owner()
            return copy.deepcopy(
                dict(report=self.report, ready=result["ready"], plan=result["plan"], prefix=prefix)
            )
        except BaseException:
            self.failed = True
            raise

    def finish(self):
        self._owner()
        check(1 <= self.reads <= 2)
        batch = self.batch
        try:
            after = lifecycle.observe_session_ready(
                batch.api,
                batch.journal,
                expected_subject=batch.journal.header["expected_subject"],
                expected_event_head=self.head,
            )
            if self.report["observer_ready"]:
                check(self.report == after)
                check(batch.files._current_helper() == self.helper)
            else:
                # A Pending→Ready transition cannot make this call Ready. Still
                # recheck all source/target/head/authority fields at the end.
                changing = {"observer_ready", "ready_receipt_sha256", "socket_plan_sha256"}
                check(
                    {k: v for k, v in self.report.items() if k not in changing}
                    == {k: v for k, v in after.items() if k not in changing}
                )
            self._owner()
            self.finished = True
        except BaseException:
            self.failed = True
            raise

    def close(self):
        self.batch._owner()  # Never touch an inherited context/descriptor.
        if not self.closed:
            self.closed = True
            self.batch.reading = False
