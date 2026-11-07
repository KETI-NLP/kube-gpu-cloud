"""Trusted original observer read + publisher lifecycle, not new authority.

Attach after actual NRI observer ready. The same paired serving barrier still
checks the actual user graph, NRI ready/plan and current published prefix.
No automatic reservation, observer/native close, retries or refund.
"""

import os

from gpu_platform_evidence import canonical, digest

from scripts import live_observation_publisher_lifecycle as lifecycle


def check(value):
    if not value:
        raise ValueError("LivePublisherLinkRejected")


class LivePublisherLink:
    def __init__(self, api, journal, reader, read_runtime_ready):
        check(callable(read_runtime_ready))
        check(canonical(journal.plan["registered"]) == canonical(reader.registered))
        target = journal.plan["target"]
        original = reader.journal.target
        check(
            all(
                target[key] == original[key]
                for key in ("cluster_uid", "node_uid", "boot_id", "node")
            )
        )
        check(
            target["relay_namespace"] == original["system_namespace"]
            and target["relay_namespace_uid"] == original["system_namespace_uid"]
        )
        self.api, self.journal, self.reader, self.read_runtime_ready = (
            api,
            journal,
            reader,
            read_runtime_ready,
        )
        self.pin = canonical(journal.plan)
        self.pid = os.getpid()
        reader.bind_publisher(api, journal)

    def _owner(self):
        check(self.pid == os.getpid())  # Before any inherited journal/client lock.

    def current(self):
        self._owner()
        lifecycle.relay.current_plan(self.journal)
        check(canonical(self.journal.plan) == self.pin)
        check(canonical(self.journal.plan["registered"]) == canonical(self.reader.registered))

    def initialized(self, registered):
        self.current()
        check(canonical(registered) == canonical(self.reader.registered))
        receipt, plan = self.read_runtime_ready()
        check(
            plan["source_id"] == registered["registration"]["source_id"]
            and plan["registration_digest"] == digest(registered)
        )
        result = self.reader.initialized(
            receipt["session_id"], receipt["sequence"], receipt["head"]
        )
        self.current()
        return result["initialized_prefix_current"] is True

    def dry_run(self):
        self.current()
        return lifecycle.dry_run(self.api, self.journal, self.journal.snapshot()["event_head"])

    def create_next(self):
        self.current()
        return lifecycle.create_next(
            self.api,
            self.journal,
            self.journal.snapshot()["event_head"],
            initialized_outbox_current=self.initialized,
        )

    def recover_creation(self):
        self.current()
        return lifecycle.recover_creation(
            self.api, self.journal, self.journal.snapshot()["event_head"]
        )

    def read_published_prefix(self, session, sequence, head_hash):
        self.current()
        if not lifecycle.running(self.api, self.journal, self.journal.snapshot()["event_head"]):
            return self._pending_prefix(session, sequence, head_hash)
        result = self.reader.published(session, sequence, head_hash)
        self.current()
        return result

    def _pending_prefix(self, session, sequence, head_hash):
        return dict(
            synchronized_prefix_current=False,
            source_id=self.reader.registered["registration"]["source_id"],
            epoch=self.reader.registered["registration"]["epoch"],
            session_id=session,
            sequence=sequence,
            head_hash=head_hash,
            uploaded=0,
            local_ACK_writes=0,
            accounting_eligible=False,
            execution_enabled=False,
        )

    def _read_original_prefix(self, report, receipt):
        """Same local AND central prefix inside the batch's NRI sandwich."""
        self.current()
        session, sequence, head = (receipt[k] for k in ("session_id", "sequence", "head"))
        if not lifecycle.running(self.api, self.journal, self.journal.snapshot()["event_head"]):
            return self._pending_prefix(session, sequence, head)
        local = self.reader._read_original(report, session, sequence, head, published=False)
        check(local["initialized_prefix_current"] is True)
        result = self.reader._read_original(report, session, sequence, head, published=True)
        self.current()
        return result

    def _read_original_prefix_contents(self, report, receipt):
        """Actual local AND remote reads inside the batch's publisher sandwich.

        This is not a standalone Ready check. The original bounded read context
        checks the SAME publisher API/journal/head before and after both rounds.
        It cannot supply a cached permission or skip either actual prefix read.
        """
        self.current()
        session, sequence, head = (receipt[k] for k in ("session_id", "sequence", "head"))
        local = self.reader._read_original_contents(
            report, session, sequence, head, published=False
        )
        check(local["initialized_prefix_current"] is True)
        result = self.reader._read_original_contents(
            report, session, sequence, head, published=True
        )
        self.current()
        return result

    def delete_next(self):
        # Known UID cleanup deliberately does not depend on live observer/source.
        self._owner()
        return lifecycle.delete_next(self.api, self.journal, self.journal.snapshot()["event_head"])
