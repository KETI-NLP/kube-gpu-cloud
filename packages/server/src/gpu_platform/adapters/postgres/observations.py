"""Serialized source authority and immutable signed projections/receipts; no accounting writes."""

import json
from uuid import uuid4

from gpu_platform_evidence import canonical, digest, gsp_observation, native_process_observation
from gpu_platform_evidence.observation import verify
from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class Observations:
    def __init__(self, conn, archive_store=None):
        self.c = conn
        self.archive_store = archive_store

    def _retained_body(self, sid, sequence):
        row = self.c.execute(
            "SELECT raw FROM control.observation_batches WHERE session_id=%s AND sequence=%s",
            (sid, sequence),
        ).fetchone()
        if row is None:
            return None
        if row["raw"] is not None:
            return json.loads(bytes(row["raw"]))
        from gpu_platform.adapters.postgres.observation_archive import ObservationArchive

        return ObservationArchive(self.c, self.archive_store).material(sid, sequence)["envelope"][
            "body"
        ]["batch"]

    def source(self, actor, source_id):
        row = self.c.execute(
            "SELECT * FROM control.observation_sources WHERE id=%s AND tenant_id=%s FOR UPDATE",
            (source_id, actor.tenant_id),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "접근 가능한 source가 없습니다.")
        return row

    def register(self, actor, project, values, token_hash, expected):
        r = values["registration"]
        # Serialize absent names and credential uniqueness across tenants as well.
        self.c.execute("SELECT pg_advisory_xact_lock(681954031)")
        if self.c.execute(
            "SELECT 1 FROM control.principals WHERE token_hash=%s UNION ALL SELECT 1 FROM control.agents WHERE token_hash=%s",
            (token_hash, token_hash),
        ).fetchone():
            raise Problem("SourceConflict", 409, "독립 source credential이 필요합니다.")
        old = self.c.execute(
            "SELECT * FROM control.observation_sources WHERE id=%s FOR UPDATE", (r["source_id"],)
        ).fetchone()
        if old and (old["tenant_id"] != actor.tenant_id or str(old["project_id"]) != str(project)):
            raise Problem("NotFound", 404, "접근 가능한 source가 없습니다.")
        if (old["revision"] if old else 0) != expected or r["revision"] != expected + 1:
            raise Problem("RevisionMismatch", 412, "source revision이 변경되었습니다.")
        if old and (
            str(old["epoch"]) == r["epoch"]
            or old["token_hash"] == token_hash
            or old["body"]["registration"]["public_key"] == r["public_key"]
        ):
            raise Problem("NewEpochRequired", 409, "새 epoch·key·credential이 필요합니다.")
        if (
            self.c.execute(
                "SELECT 1 FROM control.observation_registrations WHERE source_id=%s AND epoch=%s",
                (r["source_id"], r["epoch"]),
            ).fetchone()
            or self.c.execute(
                "SELECT 1 FROM control.observation_sources WHERE token_hash=%s", (token_hash,)
            ).fetchone()
        ):
            raise Problem("SourceConflict", 409, "이미 사용한 epoch/credential입니다.")
        self.c.execute(
            "INSERT INTO control.observation_sources(id,tenant_id,project_id,epoch,revision,token_hash,body) VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET epoch=excluded.epoch,revision=excluded.revision,token_hash=excluded.token_hash,body=excluded.body,revoked=false",
            (
                r["source_id"],
                actor.tenant_id,
                project,
                r["epoch"],
                r["revision"],
                token_hash,
                Jsonb(values),
            ),
        )
        self.c.execute(
            "INSERT INTO control.observation_registrations VALUES (%s,%s,%s,%s)",
            (r["source_id"], r["epoch"], r["revision"], Jsonb(values)),
        )
        # Historical upgrade tests intentionally exercise the schema035 API before
        # migration058 exists. Only post-058 registrations receive a durable time;
        # legacy rows are deliberately never backfilled.
        if (
            self.c.execute(
                "SELECT to_regclass('control.observation_source_registration_times') AS name"
            ).fetchone()["name"]
            is not None
        ):
            self.c.execute(
                "INSERT INTO control.observation_source_registration_times(source_id,epoch) "
                "VALUES (%s,%s)",
                (r["source_id"], r["epoch"]),
            )
        return {
            "source_id": r["source_id"],
            "epoch": r["epoch"],
            "revision": r["revision"],
            "registration_digest": digest(values),
            "revoked": False,
        }

    def revoke(self, row, expected):
        if row["revision"] != expected:
            raise Problem("RevisionMismatch", 412, "source revision이 변경되었습니다.")
        self.c.execute(
            "UPDATE control.observation_sources SET revoked=true,revision=revision+1 WHERE id=%s",
            (row["id"],),
        )
        return {"source_id": str(row["id"]), "revision": expected + 1, "revoked": True}

    def authenticate(self, token_hash):
        row = self.c.execute(
            "SELECT * FROM control.observation_sources WHERE token_hash=%s FOR UPDATE",
            (token_hash,),
        ).fetchone()
        if not row or row["revoked"]:
            raise Problem("SourceUnauthenticated", 401, "현재 source credential이 필요합니다.")
        return row

    def session(self, session_id):
        row = self.c.execute(
            "SELECT * FROM control.observation_sessions WHERE id=%s", (session_id,)
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "접근 가능한 session이 없습니다.")
        return row

    def source_session(self, source, session_id):
        row = self.session(session_id)
        if row["source_id"] != source["id"] or row["epoch"] != source["epoch"]:
            raise Problem("NotFound", 404, "접근 가능한 session이 없습니다.")
        return row

    def sessions(self, source):
        rows = self.c.execute(
            "SELECT id,maximum_sequence FROM control.observation_sessions WHERE source_id=%s AND epoch=%s ORDER BY id",
            (source["id"], source["epoch"]),
        ).fetchall()
        return {
            "items": [
                {"session_id": str(r["id"]), "maximum_sequence": r["maximum_sequence"]}
                for r in rows
            ]
        }

    def receipt(self, session_id, seq):
        row = self.c.execute(
            "SELECT receipt FROM control.observation_batches WHERE session_id=%s AND sequence=%s",
            (session_id, seq),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "receipt가 없습니다.")
        return row["receipt"]

    def append(self, source, envelope):
        b = verify(envelope, source["body"])
        sid, seq, hashed = b["session_id"], b["sequence"], digest(b)
        session = self.c.execute(
            "SELECT * FROM control.observation_sessions WHERE id=%s", (sid,)
        ).fetchone()
        if not session:
            count = self.c.execute(
                "SELECT count(*) AS n FROM control.observation_sessions WHERE source_id=%s",
                (source["id"],),
            ).fetchone()["n"]
            if count >= 256:
                raise Problem("ObservationCapacity", 409, "source session 보존 한도입니다.")
            self.c.execute(
                "INSERT INTO control.observation_sessions(id,source_id,epoch) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                (sid, source["id"], source["epoch"]),
            )
        s = self.source_session(source, sid)
        old = self.c.execute(
            "SELECT * FROM control.observation_batches WHERE session_id=%s AND sequence=%s",
            (sid, seq),
        ).fetchone()
        raw = canonical(envelope)
        old_envelope = None
        if old:
            if old["envelope"] is not None:
                old_envelope = bytes(old["envelope"])
            else:
                from gpu_platform.adapters.postgres.observation_archive import ObservationArchive

                old_envelope = canonical(
                    ObservationArchive(self.c, self.archive_store).material(sid, seq)["envelope"]
                )
        if old and old_envelope == raw:
            return old["receipt"]
        eh = digest(envelope)
        if old:
            prior = self.c.execute(
                "SELECT receipt FROM control.observation_conflicts WHERE session_id=%s AND sequence=%s AND envelope_hash=%s",
                (sid, seq, eh),
            ).fetchone()
            if prior:
                return prior["receipt"]
        size = len(raw) + (0 if old else len(canonical(b)))
        used = self.c.execute(
            "UPDATE control.observation_sources SET retained_bytes=retained_bytes+%s WHERE id=%s AND retained_bytes+%s<=67108864 RETURNING retained_bytes",
            (size, source["id"], size),
        ).fetchone()
        if not used:
            raise Problem("ObservationCapacity", 409, "source 원본 보존 한도입니다.")
        receipt = {
            "id": str(uuid4()),
            "source_id": str(source["id"]),
            "epoch": str(source["epoch"]),
            "session_id": sid,
            "sequence": seq,
            "batch_hash": hashed,
            "envelope_hash": eh,
            "registration_revision": source["revision"],
            "registration_digest": digest(source["body"]),
            "decision": "Conflict" if old or s["conflict"] else "Gap",
            "head_sequence": s["head_sequence"],
            "head_hash": s["head_hash"],
            "accounting_eligible": False,
            "execution_enabled": False,
        }
        if old:
            self.c.execute(
                "INSERT INTO control.observation_conflicts VALUES (%s,%s,%s,%s,%s)",
                (sid, seq, eh, raw, Jsonb(receipt)),
            )
            self.c.execute(
                "UPDATE control.observation_sessions SET conflict=true WHERE id=%s", (sid,)
            )
            return receipt
        # Project consecutive retained bodies, never invent missing callbacks or generations.
        head, head_hash, phase, conflict = (
            s["head_sequence"],
            s["head_hash"],
            s["phase"],
            s["conflict"],
        )
        first = self.c.execute(
            "SELECT sequence FROM control.observation_batches WHERE session_id=%s ORDER BY sequence LIMIT 1",
            (sid,),
        ).fetchone()
        if first is not None:
            # One transport session cannot change protocol, even before seq1
            # arrives or after hot evidence has moved to the existing archive.
            conflict |= self._retained_body(sid, first["sequence"])["schema"] != b["schema"]
        while not conflict:
            if head + 1 == seq:
                nxt = b
            else:
                nxt = self._retained_body(sid, head + 1)
                if nxt is None:
                    break
            if nxt["schema"] in {
                gsp_observation.SCHEMA,
                gsp_observation.CHUNK_SCHEMA,
                gsp_observation.LARGE_CHUNK_SCHEMA,
                gsp_observation.LINK_CHUNK_SCHEMA,
                native_process_observation.SCHEMA,
            }:
                prefix = [
                    b if position == seq else self._retained_body(sid, position)
                    for position in range(1, head + 2)
                ]
                try:
                    contract = (
                        native_process_observation
                        if nxt["schema"] == native_process_observation.SCHEMA
                        else gsp_observation
                    )
                    entry = contract.prefix(prefix, source["body"])
                except (ValueError, TypeError, KeyError):
                    conflict = True
                    break
                if phase == "Closed":
                    conflict = True
                    break
                head += 1
                head_hash = digest(nxt)
                # Local diagnostic closure is NOT a physical end or NRI Gap.
                # The signed reference package completes its TRANSPORT only; neither
                # the process/capture nor any allocation is declared ended.
                phase = (
                    "Closed" if "cleanup" in entry or "process_provenance" in entry else "Observing"
                )
                continue
            allowed = nxt["kind"] == "Gap" or (
                nxt["kind"] == "Configure"
                if phase == "New"
                else nxt["kind"] == "Synchronize"
                if phase == "Configured"
                else nxt["kind"] not in {"Configure", "Synchronize"}
            )
            if nxt["previous_hash"] != head_hash or phase == "Closed" or not allowed:
                conflict = True
                break
            head += 1
            head_hash = digest(nxt)
            phase = (
                "Closed"
                if nxt["kind"] == "Gap"
                else "Configured"
                if nxt["kind"] == "Configure"
                else "Observing"
            )
        receipt.update(
            decision="Conflict" if conflict else "Accepted" if seq <= head else "Gap",
            head_sequence=head,
            head_hash=head_hash,
        )
        self.c.execute(
            "INSERT INTO control.observation_batches VALUES (%s,%s,%s,%s,%s,%s)",
            (sid, seq, hashed, canonical(b), raw, Jsonb(receipt)),
        )
        self.c.execute(
            "UPDATE control.observation_sessions SET head_sequence=%s,head_hash=%s,phase=%s,conflict=%s,maximum_sequence=greatest(maximum_sequence,%s),received_at=clock_timestamp() WHERE id=%s",
            (head, head_hash, phase, conflict, seq, sid),
        )
        return receipt

    def view(self, session_id, source):
        s = self.session(session_id)
        current = not source["revoked"] and s["epoch"] == source["epoch"]
        return {
            "session_id": str(s["id"]),
            "source_id": str(s["source_id"]),
            "epoch": str(s["epoch"]),
            "current_registration": current,
            "head_sequence": s["head_sequence"],
            "head_hash": s["head_hash"],
            "maximum_sequence": s["maximum_sequence"],
            "state": "RevokedOrSuperseded"
            if not current
            else "Conflict"
            if s["conflict"]
            else "Gap"
            if s["maximum_sequence"] > s["head_sequence"] or s["phase"] == "Closed"
            else s["phase"],
            "received_at": s["received_at"],
            "accounting_eligible": False,
            "execution_enabled": False,
        }
