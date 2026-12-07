"""Deliver one original session to its registered authority using existing receipt checks."""

import json
import os
import tempfile
from pathlib import Path

from gpu_platform_agent.allocation_outbox import AllocationOutbox, check, decode
from gpu_platform_agent.authority_relay import AuthorityRemote, read_token
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_evidence import digest


class SessionRemote:
    """An attempt-scoped copy has no custody of other sessions in the source catalog."""

    def __init__(self, remote, session):
        self.remote = remote
        self.session = session

    def list_sessions(self):
        head = self.get_session(self.session)
        return {"items": [head] if head else []}

    def get_session(self, session):
        check(session == self.session, "SessionChanged")
        return self.remote.get_session(session)

    def get_receipt(self, session, sequence):
        check(session == self.session, "SessionChanged")
        return self.remote.get_receipt(session, sequence)

    def append_snapshot(self, envelope):
        check(envelope["body"]["snapshot"]["session_id"] == self.session, "SessionChanged")
        return self.remote.append_snapshot(envelope)

    def append_fact(self, envelope):
        check(envelope["body"]["fact"]["session_id"] == self.session, "SessionChanged")
        return self.remote.append_fact(envelope)


def central_remote(scope):
    return AuthorityRemote(
        scope["kind"],
        os.environ["CENTRAL_API"],
        read_token("/auth/token"),
        ca_file="/auth/ca.crt",
        ca_sha256=os.environ["CENTRAL_CA_SHA"],
    )


def relay_originals(scope, registered, records, *, remote_factory=central_remote):
    check(digest(registered) == scope["registrationSHA"], "RegistrationChanged")
    registration = registered["registration"]
    check(
        registration["source_id"] == scope["sourceID"]
        and registration["epoch"] == scope["epoch"]
        and registration["scope"]["node_uid"] == scope["nodeUID"]
        and registration["scope"]["boot_id"] == scope["boot"],
        "SourceIdentityChanged",
    )
    if not records:
        return {"relayState": "AwaitingSignedSource", "centralReceiptsVerified": 0}
    kind = scope["kind"]
    table, box_type = (
        ("snapshots", AllocationOutbox) if kind == "allocation" else ("facts", ReleaseOutbox)
    )
    expected = {
        "group_id": scope["group"],
        "attempt_id": scope["attempt"],
        "node_uid": scope["nodeUID"],
        "boot_id": scope["boot"],
        "rank": scope["rank"],
        "container_id": scope["containerID"],
        "pod_uid": scope["podUID"],
        "device_uuids": [scope["deviceUUID"]],
    }
    sid = records[0][0]
    with tempfile.TemporaryDirectory() as scratch:
        box = box_type(Path(scratch), registered)
        try:
            with box.c:
                for session, seq, raw, envelope, receipt in records:
                    allocation = decode(raw)["allocation"]
                    check(
                        session == sid and all(allocation[k] == v for k, v in expected.items()),
                        "WorkloadIdentityChanged",
                    )
                    box.c.execute(
                        f"INSERT INTO {table} VALUES (?,?,?,?)", (sid, seq, raw, envelope)
                    )
                    if receipt is not None:
                        box.c.execute("INSERT INTO acks VALUES (?,?,?)", (sid, seq, receipt))
            box.validate()
            if os.environ["RELAY_MODE"] in {"verify", "stage"}:
                return {"relayState": "SignedSourceVerified", "centralReceiptsVerified": 0}
            check(os.environ["RELAY_MODE"] == "deliver", "UnknownRelayMode")
            remote = remote_factory(scope)
            current = remote.get_registration()
            check(
                current
                and current["current_registration"] is True
                and current["registration"] == registered
                and current["registration_digest"] == digest(registered),
                "RegistrationChanged",
            )
            scoped = SessionRemote(remote, sid)
            box.flush(scoped)
            for _, seq, _, _, _ in records:
                accepted = scoped.get_receipt(sid, seq)
                check(accepted and accepted["decision"] == "Accepted", "AcceptedReceiptRequired")
                box.validate_receipt(sid, seq, accepted)
                retained = box.c.execute(
                    "SELECT receipt FROM acks WHERE session=? AND seq=?", (sid, seq)
                ).fetchone()
                check(decode(retained[0]) == accepted, "CentralReceiptChanged")
            head = scoped.get_session(sid)
            check(
                head
                and head["session_id"] == sid
                and head["current_registration"] is True
                and head["source_id"] == scope["sourceID"]
                and head["epoch"] == scope["epoch"]
                and head["state"] == "Current"
                and head["maximum_sequence"] == head["head_sequence"] == records[-1][1]
                and head["head_hash"] == digest(decode(records[-1][2])),
                "CentralHeadChanged",
            )
            return {
                "relayState": "CentralReceiptsVerified",
                "centralReceiptsVerified": len(records),
            }
        finally:
            box.close()


def stage_originals(scope, registered, records):
    result = relay_originals(scope, registered, records)
    with Path("/transfer/records.json").open("x") as staged:
        json.dump([registered, records], staged)
    return result


def deliver_staged():
    registered, records = json.loads(Path("/transfer/records.json").read_bytes())
    scope = json.loads(os.environ["REVIEW"])
    result = relay_originals(scope, registered, records)
    Path("/dev/termination-log").write_text(json.dumps(result, sort_keys=True))
