"""Copy committed original S1 diagnostics to the EXISTING observation outbox.

No kernel read, enrollment/key creation, native effect, timestamp refresh or
accounting. Historical bytes may be copied after custody loss; they cannot
re-establish that custody. Delivery/recovery uses ObservationOutbox unchanged.
"""

import json
import os
import stat
from dataclasses import asdict

from gpu_platform_evidence import (
    canonical,
    digest,
    gsp_observation,
    native_process_observation,
    runtime_dispatch,
)
from gpu_platform_evidence import gsp_relay_binding as relay
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from gpu_platform_evidence.node_observation import public_key

from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.runtime_gsp_raw import OriginalGSPRawJournal, check, closed
from gpu_platform_agent.scoped_runc import DirectoryPin, directory_identity, opened


def outbox_binding(box):
    """Existing private directory/database inode, not an adoption or new box."""
    check(type(box) is ObservationOutbox and box.directory.is_absolute())
    directory = str(box.directory)
    pin = DirectoryPin.capture(directory)
    with opened(directory, directory=True) as fd:
        pin.matches(fd)
        info = os.stat("observation.sqlite", dir_fd=fd, follow_symlinks=False)
        check(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid())
        check(info.st_nlink == 1 and not info.st_mode & 0o077)
        check(
            [(r[1], r[2]) for r in box.c.execute("PRAGMA database_list")]
            == [("main", directory + "/observation.sqlite")]
        )
        return dict(
            directory=directory,
            directory_pin=asdict(pin),
            database_pin=dict(
                zip(("device", "inode", "owner", "mode"), directory_identity(info), strict=True)
            ),
        )


def bound_outbox(box, policy):
    check(box.registered == policy["registration"] and outbox_binding(box) == policy["outbox"])


def copy_rows(box, rows, *, before_append=lambda: None):
    """Same immutable prefix/append path for live-owner copy and raw recovery."""
    box.validate()
    for sid, items in rows.items():
        old = box.c.execute(
            "SELECT seq,raw FROM batches WHERE session=? ORDER BY seq", (sid,)
        ).fetchall()
        check(len(old) <= len(items))
        for seq, raw in old:
            check(seq > 0 and raw == canonical(items[seq - 1]).decode())
    count = 0
    for items in rows.values():
        for body in items:
            before_append()
            box.append({"body": body, "head": digest(body)})
            count += 1
    return {"sessions": len(rows), "retained": count, "physical_authority": False}


def projection_rows(bundle, pod_uid, registered):
    """Project supplied signed bytes, NOT independently attest their native key.

    The original-owner adapter below verifies the FULL S1 before calling this.
    Central receivers intentionally validate only this bounded diagnostic prefix.
    """
    sessions: dict[str, list[dict]] = {}
    for record in bundle["records"]:
        if record["body"]["kind"] not in gsp.KINDS:
            continue
        sid = record["body"]["payload"]["capture_epoch"]
        rows = sessions.setdefault(sid, [])
        projection = dict(
            pod_uid=pod_uid,
            scope=bundle["scope"],
            journal_key=bundle["journal_key"],
            record=record,
            **{name: False for name in gsp_observation.FALSE.split()},
        )
        history = record["body"]["payload"]["mode"] in gsp.CHUNK_MODES
        if history:
            from gpu_platform_evidence.gsp_observation_chunks import pieces

            parts = pieces(projection, registered)
        else:
            parts = [projection]
        for part in parts:
            body = dict(
                schema=(
                    gsp_observation.chunk_schema(record["body"]["payload"]["mode"])
                    if history
                    else gsp_observation.SCHEMA
                ),
                session_id=sid,
                sequence=len(rows) + 1,
                previous_hash=digest(rows[-1]) if rows else "0" * 64,
                kind=gsp_observation.KIND,
                rpc_stream=None,
                projection=[part],
                origin="signed-native-journal",
                wire_preserved=False,
                accounting_eligible=False,
                release_verified=False,
                execution_enabled=False,
            )
            rows.append(body)
            gsp_observation.prefix(rows, registered)
    # Same full original replay, policy and immutable-copy path in live owner
    # AND keyless native recovery. Do not retrofit an unbound old source.
    provenance = (
        native_process_observation.rows(bundle, pod_uid, registered)
        if any(r["body"]["kind"] == "GPUDriverProcess" for r in bundle["records"])
        else {}
    )
    check(not sessions.keys() & provenance.keys())
    return json.loads(canonical(sessions | provenance))


class OriginalGSPObservationPublisher:
    @closed
    def __init__(self, recorder, outbox):
        check(type(recorder) is OriginalGSPRawJournal and type(outbox) is ObservationOutbox)
        check(recorder.pid == os.getpid() == recorder.capture.pid == recorder.authority.owner_pid)
        check(
            type(recorder.journal) is SignedDispatchJournal
            and recorder.journal.contract is runtime_dispatch
        )
        check(outbox.private_key is not None)
        check(public_key(outbox.private_key) == outbox.registered["registration"]["public_key"])
        self.recorder, self.outbox, self.pid = recorder, outbox, os.getpid()
        self.registration = canonical(outbox.registered)
        self.pin = recorder._policy()
        self.pod_uid = recorder.target.pod_uid

    def __repr__(self):
        return "OriginalGSPObservationPublisher(<diagnostic delivery only>)"

    @closed
    def bind(self, destination, *, expected_head):
        """One prospective original delivery policy, BEFORE Read/native effects.

        Existing legacy diagnostic copies remain all-false/unattested; recovery
        NEVER retrofits this binding after loss or chooses a replacement source.
        """
        r = self.recorder
        check(self.pid == os.getpid() == r.pid)
        relay.destination(destination)
        with r.owner.metadata, r.authority.lease(r.target, "state"):
            r._current()
            check(
                self.pin == r._policy() and self.registration == canonical(self.outbox.registered)
            )
            state = r.journal.state()
            value = dict(
                profile=relay.PROFILE,
                scope_sha256=digest(r.journal.binding),
                open_sha256=digest(state["gpu_allocation_open"]),
                ready_sha256=digest(state["gpu_driver_capture_ready"]),
                pod_uid=self.pod_uid,
                registration=self.outbox.registered,
                outbox=outbox_binding(self.outbox),
                destination=destination,
                **{name: False for name in gsp.FALSE.split()},
            )
            old = state.get("gsp_relay_binding")
            if old is not None:
                check(canonical(old) == canonical(value))
                return old
            r._cas(expected_head)
            r.journal.append(relay.KIND, relay.record_id(r.journal.binding, value), value)
            r._current()
            return r.journal.state()["gsp_relay_binding"]

    @closed
    def copy(self):
        # BEFORE inherited locks. Never reacquire native sampling authority or
        # require a still-live sensor just to relay immutable historical raw.
        r = self.recorder
        check(self.pid == os.getpid() == r.pid == r.capture.pid == r.authority.owner_pid)
        check(self.pin == r._policy() and r.pin == self.pin)
        check(self.registration == canonical(self.outbox.registered))
        check(r.authority.journal is r.journal and r.capture.target is r.target)
        check(type(r.journal) is SignedDispatchJournal and r.journal.contract is runtime_dispatch)
        check(r.capture.authority is r.authority and r.capture.owner is r.owner)
        check(r.target.pod_uid == self.pod_uid)
        with r.owner.metadata, r.authority.mutex:
            bundle, state = r.journal._snapshot()  # One full signed replay, not a cache.
            if "gsp_relay_binding" in state:
                bound_outbox(self.outbox, state["gsp_relay_binding"])
            rows = projection_rows(bundle, self.pod_uid, self.outbox.registered)
        return copy_rows(self.outbox, rows)
