"""Copy committed original S1 diagnostics to the EXISTING observation outbox.

No kernel read, enrollment/key creation, native effect, timestamp refresh or
accounting. Historical bytes may be copied after custody loss; they cannot
re-establish that custody. Delivery/recovery uses ObservationOutbox unchanged.
"""

import json
import os

from gpu_platform_evidence import canonical, digest, gsp_observation, runtime_dispatch
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from gpu_platform_evidence.node_observation import public_key

from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.runtime_gsp_raw import OriginalGSPRawJournal, check, closed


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
        body = dict(
            schema=gsp_observation.SCHEMA,
            session_id=sid,
            sequence=len(rows) + 1,
            previous_hash=digest(rows[-1]) if rows else "0" * 64,
            kind=gsp_observation.KIND,
            rpc_stream=None,
            projection=[
                dict(
                    pod_uid=pod_uid,
                    scope=bundle["scope"],
                    journal_key=bundle["journal_key"],
                    record=record,
                    **{name: False for name in gsp_observation.FALSE.split()},
                )
            ],
            origin="signed-native-journal",
            wire_preserved=False,
            accounting_eligible=False,
            release_verified=False,
            execution_enabled=False,
        )
        rows.append(body)
        gsp_observation.prefix(rows, registered)
    return json.loads(canonical(sessions))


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
            bundle = r.journal.bundle()  # Full signed native replay, not a cache.
            rows = projection_rows(bundle, self.pod_uid, self.outbox.registered)
        self.outbox.validate()
        # Validate ALL existing prefixes before writing any extension. A lost
        # response cannot replace old bytes, adopt another epoch or resample.
        for sid, items in rows.items():
            old = self.outbox.c.execute(
                "SELECT seq,raw FROM batches WHERE session=? ORDER BY seq", (sid,)
            ).fetchall()
            check(len(old) <= len(items))
            for seq, raw in old:
                check(seq > 0 and raw == canonical(items[seq - 1]).decode())
        count = 0
        for items in rows.values():
            for body in items:
                self.outbox.append({"body": body, "head": digest(body)})
                count += 1
        return {"sessions": len(rows), "retained": count, "physical_authority": False}
