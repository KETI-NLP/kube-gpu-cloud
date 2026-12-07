"""Durable signed release-fact intake and current-head projection."""

import json
from datetime import UTC
from uuid import uuid4

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.release_authority import registration, verify
from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


def _problem(code, status=409):
    raise Problem(code, status, "release authority evidence가 현재 계약과 일치하지 않습니다.")


class ReleaseAuthority:
    def __init__(self, conn):
        self.c = conn

    def register(self, registered, token_hash, expected, actor=None, project_id=None):
        registration(registered)
        r = registered["registration"]
        capability = r["capabilities"][0]
        self.c.execute("SELECT pg_advisory_xact_lock(681954060)")
        old = self.c.execute(
            "SELECT * FROM control.release_authority_sources WHERE id=%s FOR UPDATE",
            (r["source_id"],),
        ).fetchone()
        if old:
            if actor is None:
                if old["tenant_id"] is not None:
                    _problem("SourceCustodyMismatch", 404)
            elif old["tenant_id"] != actor.tenant_id or old["project_id"] != project_id:
                _problem("SourceCustodyMismatch", 404)
        if (old["revision"] if old else 0) != expected or r["revision"] != expected + 1:
            _problem("RevisionMismatch", 412)
        if (
            old
            and "operational_release" in {old["capability"], capability}
            and old["capability"] != capability
        ):
            # A new epoch/key must not relabel the same source's old physical
            # history as operational return (or promote it in the other direction).
            _problem("ReleaseCapabilityChanged")
        if old and (
            str(old["epoch"]) == r["epoch"]
            or old["token_hash"] == token_hash
            or old["body"]["registration"]["public_key"] == r["public_key"]
        ):
            _problem("NewEpochRequired")
        if self.c.execute(
            "SELECT 1 FROM control.release_authority_sources WHERE token_hash=%s", (token_hash,)
        ).fetchone():
            _problem("SourceConflict")
        self.c.execute(
            """INSERT INTO control.release_authority_sources
            (id,epoch,revision,capability,token_hash,body,tenant_id,project_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT(id) DO UPDATE SET epoch=excluded.epoch,revision=excluded.revision,
            capability=excluded.capability,token_hash=excluded.token_hash,
            body=excluded.body,revoked=false""",
            (
                r["source_id"],
                r["epoch"],
                r["revision"],
                capability,
                token_hash,
                Jsonb(registered),
                actor.tenant_id if actor is not None else None,
                project_id,
            ),
        )
        self.c.execute(
            """INSERT INTO control.release_authority_registrations
            (source_id,epoch,revision,capability,body) VALUES (%s,%s,%s,%s,%s)""",
            (r["source_id"], r["epoch"], r["revision"], capability, Jsonb(registered)),
        )
        return {
            "source_id": r["source_id"],
            "epoch": r["epoch"],
            "revision": r["revision"],
            "capability": capability,
            "registration_digest": digest(registered),
            "revoked": False,
            "accounting_eligible": False,
            "release_verified": False,
            "settlement_authorized": False,
        }

    def managed_source(self, actor, project_id, source_id):
        row = self.c.execute(
            """SELECT * FROM control.release_authority_sources
            WHERE id=%s AND tenant_id=%s AND project_id=%s FOR UPDATE""",
            (source_id, actor.tenant_id, project_id),
        ).fetchone()
        if not row:
            _problem("NotFound", 404)
        return row

    def revoke(self, source_id, expected, actor=None, project_id=None):
        row = self.c.execute(
            "SELECT * FROM control.release_authority_sources WHERE id=%s FOR UPDATE", (source_id,)
        ).fetchone()
        if not row:
            _problem("NotFound", 404)
        if row["tenant_id"] is not None and (
            actor is None
            or project_id is None
            or row["tenant_id"] != actor.tenant_id
            or row["project_id"] != project_id
        ):
            _problem("SourceCustodyMismatch", 404)
        if row["revision"] != expected:
            _problem("RevisionMismatch", 412)
        self.c.execute(
            "UPDATE control.release_authority_sources SET revoked=true,revision=revision+1 WHERE id=%s",
            (source_id,),
        )
        return {"source_id": str(source_id), "revision": expected + 1, "revoked": True}

    def authenticate(self, token_hash):
        row = self.c.execute(
            "SELECT * FROM control.release_authority_sources WHERE token_hash=%s FOR UPDATE",
            (token_hash,),
        ).fetchone()
        if not row or row["revoked"]:
            _problem("SourceUnauthenticated", 401)
        return row

    def receipt(self, source, session_id, sequence):
        row = self.c.execute(
            """SELECT x.receipt FROM control.release_authority_facts x
            JOIN control.release_authority_sessions s ON s.id=x.session_id
            WHERE x.session_id=%s AND x.sequence=%s AND s.source_id=%s AND s.epoch=%s""",
            (session_id, sequence, source["id"], source["epoch"]),
        ).fetchone()
        return row["receipt"] if row else None

    def session(self, source, session_id):
        row = self.c.execute(
            "SELECT * FROM control.release_authority_sessions WHERE id=%s", (session_id,)
        ).fetchone()
        if not row or row["source_id"] != source["id"] or row["epoch"] != source["epoch"]:
            return None
        return {
            "session_id": str(row["id"]),
            "source_id": str(row["source_id"]),
            "epoch": str(row["epoch"]),
            "current_registration": not source["revoked"],
            "head_sequence": row["head_sequence"],
            "head_hash": row["head_hash"],
            "maximum_sequence": row["maximum_sequence"],
            "state": "RevokedOrSuperseded"
            if source["revoked"]
            else "Conflict"
            if row["conflict"]
            else "Gap"
            if row["maximum_sequence"] > row["head_sequence"]
            else "Current",
            "accounting_eligible": False,
            "release_verified": False,
            "settlement_authorized": False,
        }

    def sessions(self, source):
        rows = self.c.execute(
            """SELECT id,maximum_sequence FROM control.release_authority_sessions
            WHERE source_id=%s AND epoch=%s ORDER BY id""",
            (source["id"], source["epoch"]),
        ).fetchall()
        return {
            "items": [
                {"session_id": str(row["id"]), "maximum_sequence": row["maximum_sequence"]}
                for row in rows
            ]
        }

    def append(self, source, envelope):
        value = verify(envelope, source["body"])
        sid, seq = value["session_id"], value["sequence"]
        if not self.c.execute(
            "SELECT 1 FROM control.release_authority_sessions WHERE id=%s", (sid,)
        ).fetchone():
            count = self.c.execute(
                """SELECT count(*) n FROM control.release_authority_sessions
                WHERE source_id=%s AND epoch=%s""",
                (source["id"], source["epoch"]),
            ).fetchone()["n"]
            if count >= 256:
                _problem("ReleaseAuthorityCapacity")
            self.c.execute(
                """INSERT INTO control.release_authority_sessions(id,source_id,epoch)
                VALUES (%s,%s,%s) ON CONFLICT DO NOTHING""",
                (sid, source["id"], source["epoch"]),
            )
        session = self.c.execute(
            "SELECT * FROM control.release_authority_sessions WHERE id=%s FOR UPDATE", (sid,)
        ).fetchone()
        if session["source_id"] != source["id"] or session["epoch"] != source["epoch"]:
            _problem("SessionConflict")
        old = self.c.execute(
            "SELECT * FROM control.release_authority_facts WHERE session_id=%s AND sequence=%s",
            (sid, seq),
        ).fetchone()
        raw_envelope = canonical(envelope)
        if old and bytes(old["envelope"]) == raw_envelope:
            return old["receipt"]
        envelope_hash = digest(envelope)
        if old:
            prior = self.c.execute(
                """SELECT receipt FROM control.release_authority_conflicts
                WHERE session_id=%s AND sequence=%s AND envelope_hash=%s""",
                (sid, seq, envelope_hash),
            ).fetchone()
            if prior:
                return prior["receipt"]
        size = len(raw_envelope) + (0 if old else len(canonical(value)))
        retained = self.c.execute(
            """UPDATE control.release_authority_sources SET retained_bytes=retained_bytes+%s
            WHERE id=%s AND retained_bytes+%s<=67108864 RETURNING retained_bytes""",
            (size, source["id"], size),
        ).fetchone()
        if not retained:
            _problem("ReleaseAuthorityCapacity")
        receipt = {
            "id": str(uuid4()),
            "source_id": str(source["id"]),
            "epoch": str(source["epoch"]),
            "session_id": sid,
            "sequence": seq,
            "fact_hash": digest(value),
            "envelope_hash": envelope_hash,
            "registration_revision": source["body"]["registration"]["revision"],
            "registration_digest": digest(source["body"]),
            "decision": "Conflict" if old or session["conflict"] else "Gap",
            "head_sequence": session["head_sequence"],
            "head_hash": session["head_hash"],
            "accounting_eligible": False,
            "release_verified": False,
            "settlement_authorized": False,
            "execution_enabled": False,
        }
        if old:
            self.c.execute(
                "INSERT INTO control.release_authority_conflicts VALUES (%s,%s,%s,%s,%s)",
                (sid, seq, envelope_hash, raw_envelope, Jsonb(receipt)),
            )
            self.c.execute(
                "UPDATE control.release_authority_sessions SET conflict=true WHERE id=%s", (sid,)
            )
            return receipt
        head, head_hash, conflict = (
            session["head_sequence"],
            session["head_hash"],
            session["conflict"],
        )
        while not conflict:
            if head + 1 == seq:
                nxt = value
            else:
                row = self.c.execute(
                    """SELECT raw FROM control.release_authority_facts
                    WHERE session_id=%s AND sequence=%s""",
                    (sid, head + 1),
                ).fetchone()
                if not row:
                    break
                nxt = json.loads(bytes(row["raw"]))
            if nxt["previous_hash"] != head_hash:
                conflict = True
                break
            head += 1
            head_hash = digest(nxt)
        receipt.update(
            decision="Conflict" if conflict else "Accepted" if seq <= head else "Gap",
            head_sequence=head,
            head_hash=head_hash,
        )
        allocation = value["allocation"]
        self.c.execute(
            """INSERT INTO control.release_authority_facts
            (session_id,sequence,group_id,attempt_id,rank,capability,fact_hash,raw,envelope,receipt)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                sid,
                seq,
                allocation["group_id"],
                allocation["attempt_id"],
                allocation["rank"],
                value["capability"],
                digest(value),
                canonical(value),
                raw_envelope,
                Jsonb(receipt),
            ),
        )
        self.c.execute(
            """UPDATE control.release_authority_sessions
            SET head_sequence=%s,head_hash=%s,conflict=%s,
            maximum_sequence=greatest(maximum_sequence,%s),received_at=clock_timestamp()
            WHERE id=%s""",
            (head, head_hash, conflict, seq, sid),
        )
        return receipt

    def current(self, group, *, lock=False, project_only=False):
        params = [group["id"], group["attempt_id"]]
        custody = ""
        if project_only:
            custody = " AND a.tenant_id=%s AND a.project_id=%s"
            params.extend((group["tenant_id"], group["project_id"]))
        rows = self.c.execute(
            """SELECT x.*,s.head_sequence,s.head_hash,s.maximum_sequence,s.conflict,
            a.id source_id,a.epoch source_epoch,a.revision source_revision,a.revoked,
            a.body source_body,r.registered_at
            FROM control.release_authority_facts x
            JOIN control.release_authority_sessions s ON s.id=x.session_id
            JOIN control.release_authority_sources a ON a.id=s.source_id AND a.epoch=s.epoch
            JOIN control.release_authority_registrations r
              ON r.source_id=s.source_id AND r.epoch=s.epoch
            WHERE x.group_id=%s AND x.attempt_id=%s AND x.sequence=s.head_sequence
              AND s.maximum_sequence=s.head_sequence AND NOT s.conflict AND NOT a.revoked
              AND x.capability=a.capability AND x.receipt->>'decision'='Accepted'"""
            + custody
            + " ORDER BY x.rank,x.capability,x.session_id"
            + (" FOR SHARE OF s,a" if lock else ""),
            params,
        ).fetchall()
        result = []
        for row in rows:
            envelope = json.loads(bytes(row["envelope"]))
            value = verify(envelope, row["source_body"])
            receipt = row["receipt"]
            if (
                bytes(row["envelope"]) != canonical(envelope)
                or bytes(row["raw"]) != canonical(value)
                or row["fact_hash"] != digest(value)
                or receipt["decision"] != "Accepted"
                or receipt["head_sequence"] != row["head_sequence"]
                or receipt["head_hash"] != row["head_hash"]
                or receipt["fact_hash"] != row["fact_hash"]
                or receipt["envelope_hash"] != digest(envelope)
                or receipt["source_id"] != str(row["source_id"])
                or receipt["epoch"] != str(row["source_epoch"])
                or receipt["registration_revision"]
                != row["source_body"]["registration"]["revision"]
                or receipt["registration_digest"] != digest(row["source_body"])
                or receipt["accounting_eligible"] is not False
                or receipt["release_verified"] is not False
                or receipt["settlement_authorized"] is not False
                or receipt["execution_enabled"] is not False
            ):
                _problem("ReleaseAuthorityReceiptChanged")
            source = row["source_body"]["registration"]
            result.append(
                {
                    "capability": value["capability"],
                    "allocation": value["allocation"],
                    "evidence": value["evidence"],
                    "observed_at": value["observed_at"],
                    "source": {
                        "source_id": source["source_id"],
                        "epoch": source["epoch"],
                        "revision": source["revision"],
                        "profile": source["profile"],
                        "principal": source["principal"],
                        "public_key": source["public_key"],
                        "authority_binding": source["authority_binding"],
                        "capabilities": source["capabilities"],
                        "current": True,
                        "revoked": False,
                        "scope": source["scope"],
                        "created_at": row["registered_at"].astimezone(UTC).isoformat(),
                    },
                    "raw": {
                        "source_id": source["source_id"],
                        "source_epoch": source["epoch"],
                        "source_revision": source["revision"],
                        "registration_digest": digest(row["source_body"]),
                        "session_id": value["session_id"],
                        "sequence": value["sequence"],
                        "raw_hash": digest(value),
                        "envelope_hash": digest(envelope),
                        "head_hash": row["head_hash"],
                        "receipt_hash": digest(receipt),
                        "decision": receipt["decision"],
                        "signature_verified": True,
                        "current_head": True,
                    },
                }
            )
        return result


class PostgresReleaseFactProvider:
    def __init__(self, uow):
        self.uow = uow

    def current(self, group):
        with self.uow() as unit:
            return unit.release_authority.current(group)

    def current_in_uow(self, unit, group):
        return unit.release_authority.current(group, lock=True)


class PostgresReleaseAuthorityRemote:
    def __init__(self, uow, token_hash):
        self.uow = uow
        self.token_hash = token_hash

    def list_sessions(self):
        with self.uow() as unit:
            source = unit.release_authority.authenticate(self.token_hash)
            return unit.release_authority.sessions(source)

    def get_session(self, session_id):
        with self.uow() as unit:
            source = unit.release_authority.authenticate(self.token_hash)
            return unit.release_authority.session(source, session_id)

    def get_receipt(self, session_id, sequence):
        with self.uow() as unit:
            source = unit.release_authority.authenticate(self.token_hash)
            return unit.release_authority.receipt(source, session_id, sequence)

    def append_fact(self, envelope):
        with self.uow() as unit:
            source = unit.release_authority.authenticate(self.token_hash)
            receipt = unit.release_authority.append(source, envelope)
            unit.commit()
            return receipt
