"""Immutable archive intent, read-back verification and narrow hot-byte removal."""

import hashlib
import json
from uuid import uuid4

from gpu_platform_evidence import canonical
from gpu_platform_evidence.observation import verify

from gpu_platform.domain.models import Problem


class ObservationArchive:
    def __init__(self, conn, store=None):
        self.c, self.store = conn, store

    def row(self, sid, seq):
        row = self.c.execute(
            "SELECT * FROM control.observation_batches WHERE session_id=%s AND sequence=%s",
            (sid, seq),
        ).fetchone()
        if not row:
            raise Problem("NotFound", 404, "보존 배치가 없습니다.")
        return row

    def descriptor(self, sid, seq):
        row = self.c.execute(
            "SELECT a.*,v.verified_at,t.purged_at,t.source_revision,t.policy_revision FROM control.observation_archives a LEFT JOIN control.observation_archive_verifications v ON v.archive_id=a.id LEFT JOIN control.observation_archive_tombstones t ON t.archive_id=a.id WHERE a.session_id=%s AND a.sequence=%s",
            (sid, seq),
        ).fetchone()
        return row

    def status(self, sid, seq):
        batch = self.row(sid, seq)
        d = self.descriptor(sid, seq)
        return {
            "protocol": "observation-archive-v1",
            "session_id": str(sid),
            "sequence": seq,
            "state": "RawPurged"
            if d and d["purged_at"]
            else "ArchiveVerified"
            if d and d["verified_at"]
            else "ArchiveIntent"
            if d
            else "Hot",
            "archive_id": str(d["id"]) if d else None,
            "object_hash": d["object_hash"] if d else None,
            "store_id": str(d["store_id"]) if d else None,
            "object_bytes": d["object_bytes"] if d else None,
            "verified_at": d["verified_at"].isoformat() if d and d["verified_at"] else None,
            "purged_at": d["purged_at"].isoformat() if d and d["purged_at"] else None,
            "receipt": batch["receipt"],
            "hot_present": batch["raw"] is not None,
            "accounting_eligible": False,
            "execution_enabled": False,
        }

    def require_store(self, descriptor=None):
        if self.store is None or descriptor and self.store.store_id != str(descriptor["store_id"]):
            raise Problem(
                "ArchiveUnavailable", 503, "동일한 관측 archive 저장소가 필요합니다.", True
            )
        return self.store

    def registration(self, sid):
        return self.c.execute(
            "SELECT r.body FROM control.observation_registrations r JOIN control.observation_sessions s ON (s.source_id,s.epoch)=(r.source_id,r.epoch) WHERE s.id=%s",
            (sid,),
        ).fetchone()["body"]

    def bundle(self, sid, row):
        return {
            "schema": "observation-archive-v1",
            "registration": self.registration(sid),
            "raw": json.loads(bytes(row["raw"])),
            "envelope": json.loads(bytes(row["envelope"])),
            "receipt": row["receipt"],
        }

    def validate(self, data, descriptor, row):
        try:
            value = json.loads(data)
            if (
                hashlib.sha256(data).hexdigest() != descriptor["object_hash"]
                or len(data) != descriptor["object_bytes"]
                or canonical(value) != data
                or set(value) != {"schema", "registration", "raw", "envelope", "receipt"}
                or value["schema"] != "observation-archive-v1"
            ):
                raise ValueError("ArchiveShape")
            if (
                value["registration"] != self.registration(row["session_id"])
                or value["receipt"] != row["receipt"]
            ):
                raise ValueError("ArchiveBinding")
            b = verify(value["envelope"], value["registration"])
            if (
                b != value["raw"]
                or b["session_id"] != str(row["session_id"])
                or b["sequence"] != row["sequence"]
                or value["envelope"]["body"]["batch_hash"] != row["batch_hash"]
            ):
                raise ValueError("ArchiveContent")
            return value
        except (ValueError, TypeError, KeyError) as error:
            raise Problem(
                "ArchiveIntegrity", 503, "archive 원본·등록·receipt 검증에 실패했습니다.", True
            ) from error

    def stored(self, descriptor, row):
        store = self.require_store(descriptor)
        try:
            data = store.get(descriptor["object_hash"])
        except (OSError, ValueError) as error:
            raise Problem(
                "ArchiveUnavailable", 503, "archive 보관본을 검증하여 읽을 수 없습니다.", True
            ) from error
        return self.validate(data, descriptor, row)

    def material(self, sid, seq):
        row = self.row(sid, seq)
        if row["raw"] is not None:
            return self.bundle(sid, row)
        descriptor = self.descriptor(sid, seq)
        if not descriptor or not descriptor["purged_at"]:
            raise Problem("ArchiveIntegrity", 503, "원문 삭제 기록이 없습니다.", True)
        return self.stored(descriptor, row)

    def intent(self, sid, seq):
        store = self.require_store()
        old = self.descriptor(sid, seq)
        if old:
            self.require_store(old)
            return self.status(sid, seq)
        row = self.row(sid, seq)
        bundle = self.material(sid, seq)
        data = canonical(bundle)
        # Verify signatures and immutable registration before committing an intent.
        descriptor = {"object_hash": hashlib.sha256(data).hexdigest(), "object_bytes": len(data)}
        self.validate(data, descriptor, row)
        self.c.execute(
            "INSERT INTO control.observation_archives(id,session_id,sequence,object_hash,object_bytes,hot_bytes,store_id) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (
                uuid4(),
                sid,
                seq,
                descriptor["object_hash"],
                len(data),
                len(bytes(row["raw"])) + len(bytes(row["envelope"])),
                store.store_id,
            ),
        )
        return self.status(sid, seq)

    def verify_archive(self, sid, seq):
        d = self.descriptor(sid, seq)
        if not d:
            raise Problem("ArchiveIntentRequired", 409, "먼저 archive intent를 기록하세요.")
        row = self.row(sid, seq)
        store = self.require_store(d)
        if not d["verified_at"]:
            data = canonical(self.bundle(sid, row))
            self.validate(data, d, row)
            try:
                if store.put(data) != d["object_hash"]:
                    raise ValueError("ArchiveWriteMismatch")
            except (ValueError, OSError) as error:
                raise Problem(
                    "ArchiveUnavailable", 503, "archive 쓰기 결과를 확인할 수 없습니다.", True
                ) from error
        self.stored(d, row)
        self.c.execute(
            "INSERT INTO control.observation_archive_verifications(archive_id) VALUES (%s) ON CONFLICT DO NOTHING",
            (d["id"],),
        )
        return self.status(sid, seq)

    def purge(self, source, actor, sid, seq, expected_policy):
        from gpu_platform.adapters.postgres.observation_review import ObservationReview

        review = ObservationReview(self.c, self.store)
        policy = review.policy(source)
        if policy["revision"] != expected_policy:
            raise Problem("RevisionMismatch", 412, "보존 정책 revision이 변경되었습니다.")
        plan = review.plan(source)
        if not plan["policy_candidate"]:
            raise Problem(
                "ArchivePurgeBlocked", 409, "현재 source·hold·보존기간·미완결 구간을 확인하세요."
            )
        d = self.descriptor(sid, seq)
        if not d or not d["verified_at"]:
            raise Problem("ArchiveVerificationRequired", 409, "검증한 archive가 필요합니다.")
        row = self.row(sid, seq)
        self.stored(d, row)  # Re-read now: a historical verification cannot authorize deletion.
        if not d["purged_at"]:
            self.c.execute(
                "INSERT INTO control.observation_archive_tombstones(archive_id,actor_id,source_revision,policy_revision) VALUES (%s,%s,%s,%s)",
                (d["id"], actor.id, source["revision"], policy["revision"]),
            )
            self.c.execute(
                "UPDATE control.observation_batches SET raw=NULL,envelope=NULL WHERE session_id=%s AND sequence=%s",
                (sid, seq),
            )
        return self.status(sid, seq)

    def protocol(self):
        return {
            "protocol": "observation-archive-v1",
            "enabled": self.store is not None,
            "receipt_contract": "unchanged-v1",
            "local_gc": False,
            "accounting_eligible": False,
            "execution_enabled": False,
        }

    def export(self, sid, seq):
        d = self.descriptor(sid, seq)
        bundle = self.stored(d, self.row(sid, seq)) if d and d["verified_at"] else None
        return {"descriptor": self.status(sid, seq), "bundle": bundle}

    def purge_plan(self, source, sid, seq):
        from gpu_platform.adapters.postgres.observation_review import ObservationReview

        policy = ObservationReview(self.c, self.store).plan(source)
        blockers = [b for b in policy["blockers"] if b != "ArchiveProtocolUnavailable"]
        status = self.status(sid, seq)
        d = self.descriptor(sid, seq)
        if status["state"] == "RawPurged":
            blockers.append("AlreadyPurged")
        if not d or not d["verified_at"]:
            blockers.append("ArchiveVerificationRequired")
        else:
            try:
                self.stored(d, self.row(sid, seq))
            except Problem as error:
                blockers.append(error.code)
        if self.store is None and "ArchiveUnavailable" not in blockers:
            blockers.append("ArchiveUnavailable")
        return {
            "archive": status,
            "policy_revision": policy["policy"]["revision"],
            "blockers": blockers,
            "purge_allowed": not blockers,
            "retained_bytes": source["retained_bytes"],
            "accounting_eligible": False,
            "execution_enabled": False,
        }
