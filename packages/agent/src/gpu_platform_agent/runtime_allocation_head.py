"""Fresh allocation source/head linkage, never an allocation or fence producer.

Use under existing RuntimeDispatchAuthority custody with cooperating writers.
Pins come from retained installation/outbox custody, not a user request. Remote
reads are observations, not a distributed lock or independently granted devices.
"""

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import verify
from gpu_platform_evidence.node_observation import uuid
from gpu_platform_evidence.runtime_allocation import INTENT

from gpu_platform_agent.allocation_outbox import AllocationOutbox, decode
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget, aware


class AllocationHeadError(ValueError):
    def __init__(self):
        super().__init__("RuntimeAllocationHeadRejected")


def check(value):
    if not value:
        raise AllocationHeadError()


@dataclass(frozen=True)
class AllocationHead:
    target_sha256: str
    registration_sha256: str
    source_id: str
    epoch: str
    revision: int
    session_id: str
    sequence: int
    snapshot_sha256: str
    envelope_sha256: str
    receipt_sha256: str


@dataclass(frozen=True, repr=False)
class RuntimeAllocationHeadInputs:
    """Original borrowed source/session policy declared before CID/spec exist.

    No source/key/outbox creation or close, append/ACK repair or positive state.
    The creator serializes readers and cooperating writers with existing custody;
    cross-thread use requires its original outbox's threadsafe opt-in. Credential
    rotation at the same pinned origin is allowed, transport substitution is not.
    """

    box: AllocationOutbox
    remote: AuthorityRemote
    registration_sha256: str
    session_id: str
    max_age: timedelta
    clock: Callable[[], datetime] = lambda: datetime.now(UTC)
    _pid: int = field(init=False, repr=False)
    _connection: object = field(init=False, repr=False)
    _http: object = field(init=False, repr=False)
    _server: str = field(init=False, repr=False)

    def __post_init__(self):
        check(type(self.box) is AllocationOutbox and type(self.remote) is AuthorityRemote)
        check(self.remote.kind == "allocation")
        uuid(self.session_id)
        check(type(self.max_age) is timedelta and timedelta(0) < self.max_age)
        check(self.max_age // timedelta(microseconds=1) < 2**63 and callable(self.clock))
        object.__setattr__(self, "_pid", os.getpid())
        object.__setattr__(self, "_connection", self.box.c)
        object.__setattr__(self, "_http", self.remote.http)
        object.__setattr__(self, "_server", self.remote.server)
        self.current()

    def current(self):
        check(os.getpid() == self._pid and self.box.c is self._connection)
        self.box.current()  # Existing-mode history must retain its original pathname identity.
        check(self.remote.kind == "allocation" and self.remote.server == self._server)
        check(self.remote.http is self._http)
        check(digest(self.box.registered) == self.registration_sha256)

    def for_target(self, target):
        """Existing reader for the SAME final handoff; not a head observation."""
        self.current()
        check(type(target) is RuntimeTarget and target.spec_sha256 != "0" * 64)
        check(target.allocation_binding_profile == INTENT)
        check(
            self.box.registered["registration"]["scope"]
            == {
                "cluster_uid": target.scope.cluster_uid,
                "node_uid": target.scope.node_uid,
                "boot_id": target.scope.boot_id,
            }
        )
        reader = RuntimeAllocationHeadReader(
            self.box,
            self.remote,
            target,
            registration_sha256=self.registration_sha256,
            session_id=self.session_id,
            max_age=self.max_age,
            clock=self.clock,
            pending=True,
        )
        self.matches(reader, target.sha256)
        return reader

    def matches(self, reader, target_sha256):
        self.current()
        check(type(reader) is RuntimeAllocationHeadReader)
        check(
            reader.box is self.box and reader.remote is self.remote and reader.clock is self.clock
        )
        check(
            reader.target_sha256 == target_sha256
            and reader.registration_sha256 == self.registration_sha256
            and reader.session_id == self.session_id
            and reader.max_age == self.max_age
        )


class RuntimeAllocationHeadReader:
    """No append, flush, ACK repair, cache, source rotation or automatic provider.

    The exact open allocation row is pinned separately from heartbeat snapshots.
    intent-v2 pins the first signed session row as well as the stable identity;
    pending=True permits constructing its reader before the first row ONLY,
    and inspect still rejects until original durable raw/ACK/current head exist.
    A fresh matching head can establish source-currentness ONLY; permission,
    actual allocation custody, OS deadline and independent fence remain separate.
    max_age is trusted deployment policy and must be retained across restarts.
    """

    def __init__(
        self,
        box,
        remote,
        target,
        *,
        registration_sha256,
        session_id,
        max_age,
        clock=lambda: datetime.now(UTC),
        pending=False,
    ):
        try:
            check(type(box) is AllocationOutbox and type(target) is RuntimeTarget)
            check(type(max_age) is timedelta and max_age > timedelta(0) and callable(clock))
            check(
                type(pending) is bool
                and (not pending or target.allocation_binding_profile == INTENT)
            )
            uuid(session_id)
            check(digest(box.registered) == registration_sha256)
            self.box, self.remote, self.clock = box, remote, clock
            self.owner_pid, self.target_sha256 = os.getpid(), target.sha256
            self.registration_sha256, self.session_id, self.max_age = (
                registration_sha256,
                session_id,
                max_age,
            )
            # A trusted creator may pin original source/session policy before
            # its FIRST allocation. This is not a launch/source-current grant.
            # Existing or lost history must never be bypassed with this option.
            if pending and box.status()["retained"] == 0:
                box.validate()
                check(not box.status()["quarantined"])
            else:
                self._local(target)
        except Exception:
            raise AllocationHeadError() from None

    def _local(self, target):
        check(os.getpid() == self.owner_pid and type(target) is RuntimeTarget)
        check(target.sha256 == self.target_sha256)
        check(digest(self.box.registered) == self.registration_sha256)
        check(not self.box.status()["quarantined"])
        self.box.validate()  # Existing canonical/signature/chain/immutable ACK checks.
        catalogs = self.box.accepted_sessions()
        heads = {x["session_id"]: x["head_sequence"] for x in catalogs}
        selected = [x for x in catalogs if x["session_id"] == self.session_id]
        check(len(selected) == 1 and selected[0]["fully_acknowledged"])
        head = selected[0]
        row = self.box.c.execute(
            "SELECT envelope FROM snapshots WHERE session=? AND seq=?",
            (self.session_id, head["head_sequence"]),
        ).fetchone()
        ack = self.box.c.execute(
            "SELECT receipt FROM acks WHERE session=? AND seq=?",
            (self.session_id, head["head_sequence"]),
        ).fetchone()
        check(row is not None and ack is not None)
        envelope, receipt = decode(row[0]), decode(ack[0])
        snapshot = verify(envelope, self.box.registered)
        allocation, source = snapshot["allocation"], self.box.registered["registration"]
        check(
            source["scope"]
            == {
                "cluster_uid": target.scope.cluster_uid,
                "node_uid": target.scope.node_uid,
                "boot_id": target.scope.boot_id,
            }
        )
        check(
            all(
                allocation[k] == v
                for k, v in {
                    "rank": target.rank,
                    "allocation_id": target.allocation_id,
                    "generation": target.generation,
                    "group_id": target.group_id,
                    "attempt_id": str(target.binding.attempt_id),
                    "node_uid": target.scope.node_uid,
                    "boot_id": target.boot_id,
                    "pod_uid": target.pod_uid,
                    "container_id": target.container_id,
                }.items()
            )
        )
        check(allocation["ended_at"] is None and target.matches_allocation(allocation))
        if target.allocation_binding_profile == INTENT:
            # The stable intent excludes time, NOT timestamp immutability. Pin
            # every heartbeat to the original sequence-1 open in the SAME
            # retained signed session. Neither restart nor a fresh head may
            # silently change the real open time/resources/identity.
            for (raw,) in self.box.c.execute(
                "SELECT envelope FROM snapshots WHERE session=? ORDER BY seq", (self.session_id,)
            ):
                check(verify(decode(raw), self.box.registered)["allocation"] == allocation)
        check(snapshot["session_id"] == self.session_id and digest(snapshot) == head["head_hash"])
        check(
            set(receipt)
            == {
                "id",
                "source_id",
                "epoch",
                "session_id",
                "sequence",
                "snapshot_hash",
                "envelope_hash",
                "registration_revision",
                "registration_digest",
                "decision",
                "head_sequence",
                "head_hash",
                "accounting_eligible",
                "release_verified",
                "execution_enabled",
            }
        )
        uuid(receipt["id"])
        for name in ("sequence", "head_sequence", "registration_revision"):
            check(type(receipt[name]) is int)
        check(receipt["decision"] == "Accepted")
        check(receipt["head_sequence"] == snapshot["sequence"] == head["head_sequence"])
        check(receipt["head_hash"] == head["head_hash"])
        check(
            all(
                receipt[k] is False
                for k in (
                    "accounting_eligible",
                    "release_verified",
                    "execution_enabled",
                )
            )
        )
        return heads, snapshot, envelope, receipt

    def _catalog(self, local):
        response = self.remote.list_sessions()
        check(type(response) is dict and set(response) == {"items"})
        items = response["items"]
        check(type(items) is list and len(items) <= 256)
        result = {}
        for item in items:
            check(type(item) is dict and set(item) == {"session_id", "maximum_sequence"})
            sid, maximum = item["session_id"], item["maximum_sequence"]
            uuid(sid)
            check(sid not in result and type(maximum) is int and 0 <= maximum <= 10000)
            check(maximum == 0 or sid in local and maximum <= local[sid])
            result[sid] = maximum
        check(self.session_id in result)
        return result

    def _session(self, snapshot):
        result = self.remote.get_session(self.session_id)
        source = self.box.registered["registration"]
        check(
            type(result) is dict
            and set(result)
            == {
                "session_id",
                "source_id",
                "epoch",
                "current_registration",
                "head_sequence",
                "head_hash",
                "maximum_sequence",
                "state",
                "accounting_eligible",
                "release_verified",
            }
        )
        check(
            result["session_id"] == self.session_id and result["source_id"] == source["source_id"]
        )
        check(result["epoch"] == source["epoch"] and result["current_registration"] is True)
        check(result["state"] == "Current" and type(result["head_sequence"]) is int)
        check(type(result["maximum_sequence"]) is int)
        check(result["maximum_sequence"] == result["head_sequence"] == snapshot["sequence"])
        check(result["head_hash"] == digest(snapshot))
        check(result["accounting_eligible"] is False and result["release_verified"] is False)
        return result

    @staticmethod
    def retained_matches(head, rows):
        """Pure original prefix match; each caller preserves its error contract."""
        if not rows:
            return True
        last = rows[-1]
        return (
            head.registration_sha256 == digest(last["registered"])
            and head.session_id == last["snapshot"]["session_id"]
            and head.sequence == last["snapshot"]["sequence"]
            and head.snapshot_sha256 == digest(last["snapshot"])
        )

    def inspect_retained(self, target, rows):
        """Same original signed snapshot/ACK linkage, never an allocation grant."""
        head = self.inspect(target)
        check(self.retained_matches(head, rows))
        return head

    def inspect(self, target):
        try:
            started = aware(self.clock())
            local, snapshot, envelope, receipt = self._local(target)
            catalog = self._catalog(local)
            session = self._session(snapshot)
            central_receipt = self.remote.get_receipt(self.session_id, snapshot["sequence"])
            check(canonical(central_receipt) == canonical(receipt))
            check(self._session(snapshot) == session and self._catalog(local) == catalog)
            check(catalog[self.session_id] == snapshot["sequence"])
            check(self._local(target) == (local, snapshot, envelope, receipt))
            finished = aware(self.clock())
            observed = aware(datetime.fromisoformat(snapshot["observed_at"]))
            allocation_start = aware(datetime.fromisoformat(snapshot["allocation"]["started_at"]))
            check(finished >= started and observed <= started <= finished)
            check(finished - observed <= self.max_age)
            check(
                target.binding.issued_at <= allocation_start <= observed < target.binding.deadline
            )
            source = self.box.registered["registration"]
            return AllocationHead(
                target.sha256,
                self.registration_sha256,
                source["source_id"],
                source["epoch"],
                source["revision"],
                self.session_id,
                snapshot["sequence"],
                digest(snapshot),
                digest(envelope),
                digest(receipt),
            )
        except Exception:
            raise AllocationHeadError() from None
