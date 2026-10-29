"""Deliver ONLY already retained signed source rows through the existing relay.

No native journal/FD/creator dependency, new raw/signing/session/authority or
accountant. Missing original source fails; delivery is not physical return.
"""

import os

from gpu_platform_evidence import canonical
from gpu_platform_evidence.allocation_authority import verify as allocation_verify
from gpu_platform_evidence.release_authority import verify as release_verify


def check(value):
    if not value:
        raise ValueError("RuntimeOriginalSourceReplayRejected")


class _RetainedRemote:
    """Deny-only guards around fixed RPCs; never synthesize/copy a native fact."""

    def __init__(self, source):
        from gpu_platform_agent.runtime_allocation_source import RuntimeAllocationSource
        from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource

        check(type(source) in {RuntimeAllocationSource, RuntimeReleaseSource})
        source.current()
        self.source, self.box, self.remote = source, source.box, source.remote
        self.allocation = type(source) is RuntimeAllocationSource
        self.table = "snapshots" if self.allocation else "facts"
        self.box.validate()
        self.rows = self._rows()
        check(len(self.rows) <= 10000)
        self.envelopes = {(r[0], r[1]): r[3] for r in self.rows}
        self._guard()

    def _rows(self):
        return tuple(
            self.box.c.execute(
                "SELECT session,seq,raw,envelope FROM " + self.table + " ORDER BY session,seq"
            ).fetchall()
        )

    def _guard(self):
        self.source.current()
        check(self.source.box is self.box and self.source.remote is self.remote)
        self.box.validate()  # Includes signed raw/hash chain and immutable ACK validation.
        check(self._rows() == self.rows)
        self.source.current()

    def _call(self, method, *args):
        check(
            method
            in {
                "get_registration",
                "list_sessions",
                "get_session",
                "get_receipt",
                "append_snapshot" if self.allocation else "append_fact",
            }
        )
        self._guard()
        if method.startswith("append_"):
            verify = allocation_verify if self.allocation else release_verify
            raw = verify(args[0], self.box.registered)
            check(
                self.envelopes.get((raw["session_id"], raw["sequence"]))
                == canonical(args[0]).decode()
            )
        result = getattr(self.remote, method)(*args)
        self._guard()  # Especially AFTER remote acceptance, BEFORE local ACK.
        return result

    def get_registration(self):
        return self._call("get_registration")

    def list_sessions(self):
        return self._call("list_sessions")

    def get_session(self, session):
        return self._call("get_session", session)

    def get_receipt(self, session, sequence):
        return self._call("get_receipt", session, sequence)

    def append_snapshot(self, envelope):
        return self._call("append_snapshot", envelope)

    def append_fact(self, envelope):
        return self._call("append_fact", envelope)


def flush_retained(source):
    """Same existing outbox, lookup-before-retry, current registration and ACK.

    Serialize this source connection, not the native execution or a SQLite
    transaction across network IO. Other-process races retain existing CAS/
    receipt checks; no extra owner adoption or global lease is manufactured.
    """
    from gpu_platform_agent.runtime_allocation_source import RuntimeAllocationSource
    from gpu_platform_agent.runtime_allocation_source_install import _registered
    from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource

    check(type(source) in {RuntimeAllocationSource, RuntimeReleaseSource})
    check(source.pid == os.getpid())  # Before any inherited mutex can block.
    with source._replay_mutex:
        remote = _RetainedRemote(source)
        _registered(remote, source._registered)
        result = source.box.flush(remote)
        _registered(remote, source._registered)
        remote._guard()
        return result | dict(
            source_outbox_replay=True,
            physical_release_verified=False,
            settlement_authorized=False,
        )
