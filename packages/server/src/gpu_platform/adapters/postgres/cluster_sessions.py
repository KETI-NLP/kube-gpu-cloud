from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class ClusterSessions:
    def __init__(self, conn):
        self.c = conn

    def get(self, tenant_id, lease_id):
        return self.c.execute(
            "SELECT *,clock_timestamp() AS now FROM control.cluster_sessions WHERE tenant_id=%s AND lease_id=%s",
            (tenant_id, lease_id),
        ).fetchone()

    def start(self, actor, lease, provider, issuer, revision):
        old = self.get(actor.tenant_id, lease["id"])
        if (old["revision"] if old else 0) != revision:
            raise Problem("RevisionMismatch", 412, "session revision이 변경되었습니다.")
        count = self.c.execute(
            "SELECT count(*) AS n FROM control.cluster_session_events WHERE tenant_id=%s AND actor_id=%s "
            "AND state='Provisioning' AND created_at>clock_timestamp()-interval '60 seconds'",
            (actor.tenant_id, actor.id),
        ).fetchone()["n"]
        if count >= 5:
            raise Problem("ClusterProvisionRateLimited", 429, "잠시 후 다시 시도하세요.")
        expires = min(lease["expires_at"], provider["expires_at"])
        row = self.c.execute(
            "WITH stamp AS MATERIALIZED (SELECT clock_timestamp() AS now) "
            "INSERT INTO control.cluster_sessions(tenant_id,lease_id,revision,state,lease_revision,revocation_generation,"
            "provider_id,provider_epoch,provider_revision,provider_hash,issuer,started_at,expires_at) "
            "SELECT %s,%s,%s,'Provisioning',%s,%s,%s,%s,%s,%s,%s,now,%s FROM stamp WHERE now<%s "
            "ON CONFLICT(tenant_id,lease_id) DO UPDATE SET revision=EXCLUDED.revision,state=EXCLUDED.state,"
            "lease_revision=EXCLUDED.lease_revision,revocation_generation=EXCLUDED.revocation_generation,"
            "provider_id=EXCLUDED.provider_id,provider_epoch=EXCLUDED.provider_epoch,provider_revision=EXCLUDED.provider_revision,"
            "provider_hash=EXCLUDED.provider_hash,issuer=EXCLUDED.issuer,started_at=EXCLUDED.started_at,"
            "expires_at=EXCLUDED.expires_at,error_code=NULL RETURNING *",
            (
                actor.tenant_id,
                lease["id"],
                revision + 1,
                lease["revision"],
                lease["revocation_generation"],
                provider["id"],
                provider["epoch"],
                provider["revision"],
                provider["config_hash"],
                Jsonb(issuer),
                expires,
                expires,
            ),
        ).fetchone()
        if not row:
            raise Problem("ClusterSessionUnavailable", 409, "검증 기한이 지났습니다.")
        return row

    def finish(self, row, state, error):
        result = self.c.execute(
            "UPDATE control.cluster_sessions SET state=%s,error_code=%s,revision=revision+1 "
            "WHERE tenant_id=%s AND lease_id=%s AND revision=%s AND state='Provisioning' "
            "AND (%s<>'Active' OR expires_at>clock_timestamp()) RETURNING *",
            (state, error, row["tenant_id"], row["lease_id"], row["revision"], state),
        ).fetchone()
        if not result:
            raise Problem(
                "ClusterProvisionSuperseded", 409, "검증 세대 또는 기한이 변경되었습니다."
            )
        return result

    def event(self, actor, row, reason):
        self.c.execute(
            "INSERT INTO control.cluster_session_events(tenant_id,lease_id,revision,state,actor_id,body) VALUES (%s,%s,%s,%s,%s,%s)",
            (
                actor.tenant_id,
                row["lease_id"],
                row["revision"],
                row["state"],
                actor.id,
                Jsonb(
                    {
                        "reason": reason,
                        "lease_revision": row["lease_revision"],
                        "revocation_generation": row["revocation_generation"],
                        "provider_id": str(row["provider_id"]),
                        "provider_epoch": str(row["provider_epoch"]),
                        "provider_revision": row["provider_revision"],
                        "provider_hash": row["provider_hash"],
                        "issuer": row["issuer"],
                        "expires_at": row["expires_at"].isoformat(),
                        "error_code": row["error_code"],
                    }
                ),
            ),
        )

    def issue(self, row, token_hash):
        count = self.c.execute(
            "SELECT count(*) AS n FROM control.cluster_credentials WHERE lease_id=%s AND issued_at>clock_timestamp()-interval '60 seconds'",
            (row["lease_id"],),
        ).fetchone()["n"]
        if count >= 10:
            raise Problem("ClusterIssuanceRateLimited", 429, "잠시 후 다시 발급하세요.")
        result = self.c.execute(
            "WITH stamp AS MATERIALIZED (SELECT clock_timestamp() AS now) "
            "INSERT INTO control.cluster_credentials SELECT %s,%s,%s,%s,now,LEAST(now+interval '60 seconds',%s) "
            "FROM stamp WHERE now<%s RETURNING *",
            (
                token_hash,
                row["tenant_id"],
                row["lease_id"],
                row["revision"],
                row["expires_at"],
                row["expires_at"],
            ),
        ).fetchone()
        if not result:
            raise Problem("ClusterSessionUnavailable", 403, "세션 기한이 지났습니다.")
        return result

    def credential(self, token_hash):
        candidate = self.c.execute(
            "SELECT tenant_id FROM control.cluster_credentials WHERE token_hash=%s", (token_hash,)
        ).fetchone()
        if candidate:
            self.c.execute(
                "SELECT id FROM control.tenants WHERE id=%s FOR SHARE", (candidate["tenant_id"],)
            )
            row = self.c.execute(
                "SELECT * FROM control.cluster_credentials WHERE token_hash=%s AND issued_at<=clock_timestamp() AND expires_at>clock_timestamp()",
                (token_hash,),
            ).fetchone()
            if row:
                return row
        raise Problem("InvalidClusterCredential", 401, "유효한 cluster credential이 필요합니다.")
