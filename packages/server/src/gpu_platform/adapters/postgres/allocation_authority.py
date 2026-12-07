"""Durable signed allocation intake and current-head snapshot projection."""

import json
from datetime import UTC
from typing import Any
from uuid import uuid4

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import registration, verify
from gpu_platform_evidence.dra_claim import same_opening, verified_proof
from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


def _problem(code, status=409):
    raise Problem(code, status, "allocation authority evidence가 현재 계약과 일치하지 않습니다.")


class AllocationAuthority:
    def __init__(self, conn):
        self.c = conn

    def register(self, registered, token_hash, expected, actor=None, project_id=None):
        registration(registered)
        r = registered["registration"]
        binding = registered.get("serving_scope")
        if binding and (
            actor is None
            or not self.c.execute(
                """SELECT 1 FROM control.serving_deployments d JOIN control.user_serving_scopes s
                   ON s.tenant_id=d.tenant_id AND s.project_id=d.project_id
                   WHERE d.id=%s AND s.id=%s AND d.tenant_id=%s AND d.project_id=%s
                   AND d.state='Draft' AND d.profile='user-lws-v1' AND s.state='Ready'
                   AND s.plan->>'contract'='user-serving-scope-plan-dra-v1' AND s.expires_at>clock_timestamp()
                   AND s.cluster_uid=%s FOR SHARE OF d,s""",
                (
                    binding["deployment_id"],
                    binding["scope_id"],
                    actor.tenant_id,
                    project_id,
                    r["scope"]["cluster_uid"],
                ),
            ).fetchone()
        ):
            _problem("DRARegistrationScopeChanged")
        self.c.execute("SELECT pg_advisory_xact_lock(681954059)")
        old = self.c.execute(
            "SELECT * FROM control.allocation_authority_sources WHERE id=%s FOR UPDATE",
            (r["source_id"],),
        ).fetchone()
        if old:
            if actor is None:
                if old["tenant_id"] is not None:
                    _problem("SourceCustodyMismatch", 404)
            elif old["tenant_id"] != actor.tenant_id or old["project_id"] != project_id:
                _problem("SourceCustodyMismatch", 404)
        if old and old["body"].get("serving_scope") != binding:
            _problem("DRARegistrationScopeChanged")
        if (old["revision"] if old else 0) != expected or r["revision"] != expected + 1:
            _problem("RevisionMismatch", 412)
        if old and (
            str(old["epoch"]) == r["epoch"]
            or old["token_hash"] == token_hash
            or old["body"]["registration"]["public_key"] == r["public_key"]
        ):
            _problem("NewEpochRequired")
        if self.c.execute(
            "SELECT 1 FROM control.allocation_authority_sources WHERE token_hash=%s",
            (token_hash,),
        ).fetchone():
            _problem("SourceConflict")
        self.c.execute(
            """INSERT INTO control.allocation_authority_sources
            (id,epoch,revision,token_hash,body,tenant_id,project_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT(id) DO UPDATE SET epoch=excluded.epoch,revision=excluded.revision,
            token_hash=excluded.token_hash,body=excluded.body,revoked=false""",
            (
                r["source_id"],
                r["epoch"],
                r["revision"],
                token_hash,
                Jsonb(registered),
                actor.tenant_id if actor is not None else None,
                project_id,
            ),
        )
        self.c.execute(
            "INSERT INTO control.allocation_authority_registrations(source_id,epoch,revision,body) VALUES (%s,%s,%s,%s)",
            (r["source_id"], r["epoch"], r["revision"], Jsonb(registered)),
        )
        return {
            "source_id": r["source_id"],
            "epoch": r["epoch"],
            "revision": r["revision"],
            "registration_digest": digest(registered),
            "revoked": False,
            "accounting_eligible": False,
            "release_verified": False,
        }

    def managed_source(self, actor, project_id, source_id):
        row = self.c.execute(
            """SELECT * FROM control.allocation_authority_sources
            WHERE id=%s AND tenant_id=%s AND project_id=%s FOR UPDATE""",
            (source_id, actor.tenant_id, project_id),
        ).fetchone()
        if not row:
            _problem("NotFound", 404)
        return row

    def revoke(self, source_id, expected, actor=None, project_id=None):
        row = self.c.execute(
            "SELECT * FROM control.allocation_authority_sources WHERE id=%s FOR UPDATE",
            (source_id,),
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
            "UPDATE control.allocation_authority_sources SET revoked=true,revision=revision+1 WHERE id=%s",
            (source_id,),
        )
        return {"source_id": str(source_id), "revision": expected + 1, "revoked": True}

    def authenticate(self, token_hash):
        row = self.c.execute(
            "SELECT * FROM control.allocation_authority_sources WHERE token_hash=%s FOR UPDATE",
            (token_hash,),
        ).fetchone()
        if not row or row["revoked"]:
            _problem("SourceUnauthenticated", 401)
        return row

    def receipt(self, source, session_id, sequence):
        row = self.c.execute(
            """SELECT x.receipt FROM control.allocation_authority_snapshots x
            JOIN control.allocation_authority_sessions s ON s.id=x.session_id
            WHERE x.session_id=%s AND x.sequence=%s AND s.source_id=%s AND s.epoch=%s""",
            (session_id, sequence, source["id"], source["epoch"]),
        ).fetchone()
        return row["receipt"] if row else None

    def session(self, source, session_id):
        row = self.c.execute(
            "SELECT * FROM control.allocation_authority_sessions WHERE id=%s",
            (session_id,),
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
        }

    def sessions(self, source):
        rows = self.c.execute(
            "SELECT id,maximum_sequence FROM control.allocation_authority_sessions WHERE source_id=%s AND epoch=%s ORDER BY id",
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
        binding = source["body"].get("serving_scope")
        if binding:
            allocation = value["allocation"]
            if not self.c.execute(
                """SELECT 1 FROM control.serving_groups WHERE id=%s AND attempt_id=%s
                   AND tenant_id=%s AND project_id=%s AND deployment_id=%s
                   AND binding->'user_runtime'->>'scope_id'=%s
                   AND binding->'user_runtime'->'scope_resource_budget'->'claim_template'->>'uid' IS NOT NULL
                   AND binding->'user_runtime'->>'cluster_uid'=%s
                   AND binding->'user_runtime'->'nodes' @> %s""",
                (
                    allocation["group_id"],
                    allocation["attempt_id"],
                    source["tenant_id"],
                    source["project_id"],
                    binding["deployment_id"],
                    binding["scope_id"],
                    source["body"]["registration"]["scope"]["cluster_uid"],
                    Jsonb([dict(rank=allocation["rank"], uid=allocation["node_uid"])]),
                ),
            ).fetchone():
                _problem("DRARegistrationScopeChanged")
        if not self.c.execute(
            "SELECT 1 FROM control.allocation_authority_sessions WHERE id=%s", (sid,)
        ).fetchone():
            count = self.c.execute(
                "SELECT count(*) n FROM control.allocation_authority_sessions WHERE source_id=%s AND epoch=%s",
                (source["id"], source["epoch"]),
            ).fetchone()["n"]
            if count >= 256:
                _problem("AllocationAuthorityCapacity")
            self.c.execute(
                "INSERT INTO control.allocation_authority_sessions(id,source_id,epoch) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                (sid, source["id"], source["epoch"]),
            )
        session = self.c.execute(
            "SELECT * FROM control.allocation_authority_sessions WHERE id=%s FOR UPDATE",
            (sid,),
        ).fetchone()
        if session["source_id"] != source["id"] or session["epoch"] != source["epoch"]:
            _problem("SessionConflict")
        old = self.c.execute(
            "SELECT * FROM control.allocation_authority_snapshots WHERE session_id=%s AND sequence=%s",
            (sid, seq),
        ).fetchone()
        raw_envelope = canonical(envelope)
        if old and bytes(old["envelope"]) == raw_envelope:
            return old["receipt"]
        envelope_hash = digest(envelope)
        if old:
            prior = self.c.execute(
                "SELECT receipt FROM control.allocation_authority_conflicts WHERE session_id=%s AND sequence=%s AND envelope_hash=%s",
                (sid, seq, envelope_hash),
            ).fetchone()
            if prior:
                return prior["receipt"]
        size = len(raw_envelope) + (0 if old else len(canonical(value)))
        retained = self.c.execute(
            """UPDATE control.allocation_authority_sources
            SET retained_bytes=retained_bytes+%s
            WHERE id=%s AND retained_bytes+%s<=67108864 RETURNING retained_bytes""",
            (size, source["id"], size),
        ).fetchone()
        if not retained:
            _problem("AllocationAuthorityCapacity")
        receipt = {
            "id": str(uuid4()),
            "source_id": str(source["id"]),
            "epoch": str(source["epoch"]),
            "session_id": sid,
            "sequence": seq,
            "snapshot_hash": digest(value),
            "envelope_hash": envelope_hash,
            "registration_revision": source["body"]["registration"]["revision"],
            "registration_digest": digest(source["body"]),
            "decision": "Conflict" if old or session["conflict"] else "Gap",
            "head_sequence": session["head_sequence"],
            "head_hash": session["head_hash"],
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }
        if old:
            self.c.execute(
                "INSERT INTO control.allocation_authority_conflicts VALUES (%s,%s,%s,%s,%s)",
                (sid, seq, envelope_hash, raw_envelope, Jsonb(receipt)),
            )
            self.c.execute(
                "UPDATE control.allocation_authority_sessions SET conflict=true WHERE id=%s",
                (sid,),
            )
            return receipt
        if "dra" in value and seq == 2:
            prior = self.c.execute(
                "SELECT raw FROM control.allocation_authority_snapshots WHERE session_id=%s AND sequence=1",
                (sid,),
            ).fetchone()
            if not prior or session["head_sequence"] != 1 or session["conflict"]:
                _problem("DRAOriginalOpeningRequired")
            opening = json.loads(bytes(prior["raw"]))
            if not same_opening(opening, value):
                _problem("DRAOriginalOpeningChanged")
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
                    "SELECT raw FROM control.allocation_authority_snapshots WHERE session_id=%s AND sequence=%s",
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
            """INSERT INTO control.allocation_authority_snapshots
            (session_id,sequence,group_id,attempt_id,rank,snapshot_hash,raw,envelope,receipt)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                sid,
                seq,
                allocation["group_id"],
                allocation["attempt_id"],
                allocation["rank"],
                digest(value),
                canonical(value),
                raw_envelope,
                Jsonb(receipt),
            ),
        )
        self.c.execute(
            """UPDATE control.allocation_authority_sessions
            SET head_sequence=%s,head_hash=%s,conflict=%s,
            maximum_sequence=greatest(maximum_sequence,%s),received_at=clock_timestamp()
            WHERE id=%s""",
            (head, head_hash, conflict, seq, sid),
        )
        return receipt

    def current(self, group, *, lock=False):
        return [allocation for allocation, _ in self._verified_heads(group, lock=lock)]

    def project_heads(self, group, *, lock=False):
        """Verified allocations and signed observation times in the project's custody."""
        return self._verified_heads(group, project_only=True, lock=lock)

    def _verified_heads(self, group, *, lock=False, project_only=False):
        params = [group["id"], group["attempt_id"]]
        custody = ""
        if project_only:
            custody = " AND a.tenant_id=%s AND a.project_id=%s"
            params.extend((group["tenant_id"], group["project_id"]))
        rows = self.c.execute(
            """SELECT x.*,s.head_sequence,s.head_hash,s.maximum_sequence,s.conflict,
            a.id source_id,a.epoch source_epoch,a.revision source_revision,a.revoked,
            a.body source_body,r.registered_at
            FROM control.allocation_authority_snapshots x
            JOIN control.allocation_authority_sessions s ON s.id=x.session_id
            JOIN control.allocation_authority_sources a ON a.id=s.source_id AND a.epoch=s.epoch
            JOIN control.allocation_authority_registrations r
              ON r.source_id=s.source_id AND r.epoch=s.epoch
            WHERE x.group_id=%s AND x.attempt_id=%s AND x.sequence=s.head_sequence
              AND s.maximum_sequence=s.head_sequence AND NOT s.conflict AND NOT a.revoked
              AND x.receipt->>'decision'='Accepted'"""
            + custody
            + " ORDER BY x.rank,x.session_id"
            + (" FOR SHARE OF s,a" if lock else ""),
            params,
        ).fetchall()
        result = []
        runtime = (group.get("binding") or {}).get("user_runtime") or {}
        dra_required = bool((runtime.get("scope_resource_budget") or {}).get("claim_template"))
        for row in rows:
            envelope = json.loads(bytes(row["envelope"]))
            value = verify(envelope, row["source_body"])
            receipt = row["receipt"]
            if (
                bytes(row["envelope"]) != canonical(envelope)
                or bytes(row["raw"]) != canonical(value)
                or row["snapshot_hash"] != digest(value)
                or receipt["decision"] != "Accepted"
                or receipt["head_sequence"] != row["head_sequence"]
                or receipt["head_hash"] != row["head_hash"]
                or receipt["snapshot_hash"] != row["snapshot_hash"]
                or receipt["envelope_hash"] != digest(envelope)
                or receipt["source_id"] != str(row["source_id"])
                or receipt["epoch"] != str(row["source_epoch"])
                or receipt["registration_revision"]
                != row["source_body"]["registration"]["revision"]
                or receipt["registration_digest"] != digest(row["source_body"])
                or receipt["accounting_eligible"] is not False
                or receipt["release_verified"] is not False
                or receipt["execution_enabled"] is not False
            ):
                _problem("AllocationAuthorityReceiptChanged")
            if dra_required != ("dra" in value):
                continue
            source = row["source_body"]["registration"]
            allocation = value["allocation"]
            result.append(
                (
                    {
                        **allocation,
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
                    },
                    value["observed_at"],
                )
            )
        return result

    def has_group_snapshots(self, group_id) -> bool:
        row = self.c.execute(
            """SELECT 1 FROM control.allocation_authority_snapshots
               WHERE group_id=%s LIMIT 1""",
            (group_id,),
        ).fetchone()
        return row is not None

    def dra_closed_returns(self, group, *, lock=False):
        """Re-verify DRA opening (seq=1) and signed Unprepare terminal (seq=2) snapshots."""
        runtime = (group.get("binding") or {}).get("user_runtime") or {}
        scope_id = runtime.get("scope_id")
        if not scope_id or not (runtime.get("scope_resource_budget") or {}).get("claim_template"):
            return []
        rows = self.c.execute(
            """SELECT x.*,s.head_sequence,s.head_hash,s.maximum_sequence,s.conflict,
            a.id source_id,a.epoch source_epoch,a.revision source_revision,a.revoked,
            a.body source_body,r.registered_at
            FROM control.allocation_authority_snapshots x
            JOIN control.allocation_authority_sessions s ON s.id=x.session_id
            JOIN control.allocation_authority_sources a ON a.id=s.source_id AND a.epoch=s.epoch
            JOIN control.allocation_authority_registrations r
              ON r.source_id=s.source_id AND r.epoch=s.epoch
            WHERE x.group_id=%s AND x.attempt_id=%s AND a.tenant_id=%s AND a.project_id=%s
              AND s.head_sequence=2 AND s.maximum_sequence=2 AND NOT s.conflict AND NOT a.revoked
              AND x.sequence IN (1, 2) AND x.receipt->>'decision'='Accepted'
            ORDER BY x.rank,x.session_id,x.sequence"""
            + (" FOR SHARE OF s,a" if lock else ""),
            (group["id"], group["attempt_id"], group["tenant_id"], group["project_id"]),
        ).fetchall()
        by_session: dict[Any, list[dict[str, Any]]] = {}
        for row in rows:
            by_session.setdefault(row["session_id"], []).append(row)
        expected_scope = {"scope_id": str(scope_id), "deployment_id": str(group["deployment_id"])}
        result = []
        for session_rows in by_session.values():
            if [r["sequence"] for r in session_rows] != [1, 2]:
                continue
            verified: list[Any] = []
            for row in session_rows:
                source_body = row["source_body"]
                if source_body.get("serving_scope") != expected_scope:
                    verified = []
                    break
                envelope = json.loads(bytes(row["envelope"]))
                value = verify(envelope, source_body)
                receipt = row["receipt"]
                if (
                    bytes(row["envelope"]) != canonical(envelope)
                    or bytes(row["raw"]) != canonical(value)
                    or row["snapshot_hash"] != digest(value)
                    or receipt["decision"] != "Accepted"
                    or receipt["snapshot_hash"] != row["snapshot_hash"]
                    or receipt["envelope_hash"] != digest(envelope)
                    or receipt["source_id"] != str(row["source_id"])
                    or receipt["epoch"] != str(row["source_epoch"])
                    or receipt["registration_revision"] != source_body["registration"]["revision"]
                    or receipt["registration_digest"] != digest(source_body)
                    or "dra" not in value
                ):
                    _problem("AllocationAuthorityReceiptChanged")
                verified.append((row, envelope, value, receipt))
            if len(verified) != 2:
                continue
            (_, _, opening, _), (term_row, term_env, terminal, term_receipt) = verified
            if (
                not same_opening(opening, terminal)
                or terminal["session_id"] != opening["session_id"]
                or term_row["head_hash"] != term_row["snapshot_hash"]
            ):
                _problem("DRAOriginalOpeningChanged")
            source_body = term_row["source_body"]
            source = source_body["registration"]
            dra_key = source_body.get("dra_public_key")
            identity = terminal["dra"]["identity"]
            verified_proof(terminal["dra"], identity, dra_key, closed=True)
            allocation = terminal["allocation"]
            if allocation.get("ended_at") is None:
                continue
            result.append(
                {
                    "rank": allocation["rank"],
                    "node_uid": allocation["node_uid"],
                    "boot_id": allocation["boot_id"],
                    "pod_uid": allocation["pod_uid"],
                    "container_id": allocation["container_id"],
                    "claim_uid": identity["claimUID"],
                    "device_uuid": identity["deviceUUID"],
                    "started_at": allocation["started_at"],
                    "ended_at": allocation["ended_at"],
                    "observed_at": terminal["observed_at"],
                    "session_id": terminal["session_id"],
                    "sequence": terminal["sequence"],
                    "opening_hash": digest(opening),
                    "terminal_hash": digest(terminal),
                    "dra_public_key": dra_key,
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
                        "created_at": term_row["registered_at"].astimezone(UTC).isoformat(),
                    },
                    "raw": {
                        "source_id": source["source_id"],
                        "source_epoch": source["epoch"],
                        "source_revision": source["revision"],
                        "registration_digest": digest(source_body),
                        "session_id": terminal["session_id"],
                        "sequence": terminal["sequence"],
                        "raw_hash": digest(terminal),
                        "envelope_hash": digest(term_env),
                        "head_hash": term_row["head_hash"],
                        "receipt_hash": digest(term_receipt),
                        "decision": term_receipt["decision"],
                        "signature_verified": True,
                        "current_head": True,
                    },
                }
            )
        return result


class PostgresAllocationSnapshotProvider:
    """Open a read-only UoW view; the caller still performs candidate CAS/accounting."""

    def __init__(self, uow):
        self.uow = uow

    def current(self, group):
        with self.uow() as unit:
            return unit.allocation_authority.current(group)

    def current_in_uow(self, unit, group):
        return unit.allocation_authority.current(group, lock=True)


class PostgresAllocationAuthorityRemote:
    """Local agent-port adapter; deployment transport and credentials remain unconfigured."""

    def __init__(self, uow, token_hash):
        self.uow = uow
        self.token_hash = token_hash

    def list_sessions(self):
        with self.uow() as unit:
            source = unit.allocation_authority.authenticate(self.token_hash)
            return unit.allocation_authority.sessions(source)

    def get_session(self, session_id):
        with self.uow() as unit:
            source = unit.allocation_authority.authenticate(self.token_hash)
            return unit.allocation_authority.session(source, session_id)

    def get_receipt(self, session_id, sequence):
        with self.uow() as unit:
            source = unit.allocation_authority.authenticate(self.token_hash)
            return unit.allocation_authority.receipt(source, session_id, sequence)

    def append_snapshot(self, envelope):
        with self.uow() as unit:
            source = unit.allocation_authority.authenticate(self.token_hash)
            receipt = unit.allocation_authority.append(source, envelope)
            unit.commit()
            return receipt
