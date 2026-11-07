"""One ORIGINAL NRI sandwich around helper/local/publisher reads, not cached Ready.

The paired barrier still runs two cross-node rounds before EVERY native effect.
Each batch rechecks current source AND publisher objects/rights before and after
all IO. Actual helper/exec rights/subject and private files/raw/head/ACK are read
on each round. No scope/permission/Ready token is reusable by another call.
"""

import copy
import os
import threading

from gpu_platform_evidence import canonical

from scripts import live_observation_publisher_lifecycle as publisher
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
            id(self.link.api),
            id(self.link.journal),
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
        bound = self.link.reader.publisher
        check(type(bound) is tuple and len(bound) == 2)
        check(bound[0] is self.link.api and bound[1] is self.link.journal)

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
        self.publisher_head = None
        self.publisher_ready = None
        self.publisher_pin = None
        self.closed = self.finished = self.failed = False
        self.reads = 0

    def _owner(self):
        # No inherited/thread-foreign journal access or mutation of the owner.
        check(os.getpid() == self.batch.pid and threading.get_native_id() == self.batch.tid)
        try:
            self.batch._owner()
            check(not self.closed and not self.finished and not self.failed and self.batch.reading)
            check(canonical((self.head, self.report)) == self.policy)
            check(self.batch.journal.snapshot()["event_head"] == self.head)
            if self.publisher_head is not None:
                check(canonical((self.publisher_head, self.publisher_ready)) == self.publisher_pin)
                check(self.batch.link.journal.snapshot()["event_head"] == self.publisher_head)
        except BaseException:
            self.failed = True
            raise

    def read(self):
        self._owner()
        check(self.reads < 2)
        self.reads += 1
        try:
            if not self.report["observer_ready"]:
                # Pending is deny-only; do not exec helper/outbox on its behalf.
                return dict(report=copy.deepcopy(self.report), ready=None, plan=None, prefix=None)
            link = self.batch.link
            if self.publisher_head is None:
                link.current()
                self.publisher_head = link.journal.snapshot()["event_head"]
                self.publisher_ready = publisher.running(
                    link.api, link.journal, self.publisher_head
                )
                check(type(self.publisher_ready) is bool)
                self.publisher_pin = canonical((self.publisher_head, self.publisher_ready))
            result, helper = self.batch.files._read_original(self.report)
            check(self.helper is None or self.helper == helper)
            self.helper = helper
            if self.publisher_ready:
                prefix = link._read_original_prefix_contents(self.report, result["ready"])
            else:
                receipt = result["ready"]
                prefix = link._pending_prefix(
                    receipt["session_id"], receipt["sequence"], receipt["head"]
                )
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
            if self.publisher_head is not None:
                link = batch.link
                link.current()
                after_publisher = publisher.running(link.api, link.journal, self.publisher_head)
                # Pending -> Running never upgrades this read's pending prefix.
                if self.publisher_ready:
                    check(after_publisher)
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
