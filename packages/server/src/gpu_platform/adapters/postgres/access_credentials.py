"""Authorization reads are independent of the public lease display projection."""

from gpu_platform.domain.models import Problem


class AccessCredentials:
    def __init__(self, conn):
        self.c = conn

    def issuer(self, tenant_id, issuer_id):
        return self.c.execute(
            "SELECT * FROM control.access_issuers WHERE tenant_id=%s AND id=%s",
            (tenant_id, issuer_id),
        ).fetchone()

    def activate(self, actor, binding, revision):
        current = self.issuer(actor.tenant_id, binding["issuer_id"])
        if current and current["audience"] != binding["audience"]:
            raise Problem(
                "AccessIssuerDomainConflict", 409, "audience별 별도 issuer ID가 필요합니다."
            )
        shared = self.c.execute(
            "SELECT 1 FROM control.access_issuer_epochs e JOIN control.access_issuers i "
            "ON i.tenant_id=e.tenant_id AND i.id=e.issuer_id WHERE i.tenant_id=%s AND i.audience<>%s "
            "AND (e.key_id=%s OR e.epoch=%s) LIMIT 1",
            (actor.tenant_id, binding["audience"], binding["key_id"], binding["epoch"]),
        ).fetchone()
        if shared:
            raise Problem(
                "AccessIssuerDomainConflict", 409, "audience별 별도 키와 epoch가 필요합니다."
            )
        if (current["revision"] if current else 0) != revision:
            raise Problem("RevisionMismatch", 412, "issuer revision이 변경되었습니다.")
        used = self.c.execute(
            "SELECT 1 FROM control.access_issuer_epochs WHERE tenant_id=%s AND issuer_id=%s AND epoch=%s",
            (actor.tenant_id, binding["issuer_id"], binding["epoch"]),
        ).fetchone()
        if used:
            raise Problem("AccessEpochReused", 409, "새로운 외부 epoch가 필요합니다.")
        row = self.c.execute(
            "INSERT INTO control.access_issuers(tenant_id,id,audience,epoch,key_id,revision) VALUES (%s,%s,%s,%s,%s,1) ON CONFLICT(tenant_id,id) DO UPDATE SET audience=EXCLUDED.audience,epoch=EXCLUDED.epoch,key_id=EXCLUDED.key_id,revision=access_issuers.revision+1 RETURNING *",
            (
                actor.tenant_id,
                binding["issuer_id"],
                binding["audience"],
                binding["epoch"],
                binding["key_id"],
            ),
        ).fetchone()
        self.c.execute(
            "INSERT INTO control.access_issuer_epochs(tenant_id,issuer_id,epoch,key_id,actor_id) VALUES (%s,%s,%s,%s,%s)",
            (actor.tenant_id, binding["issuer_id"], binding["epoch"], binding["key_id"], actor.id),
        )
        return row

    def require_issuer(self, tenant_id, binding):
        row = self.issuer(tenant_id, binding["issuer_id"])
        if not row or any(str(row[k]) != binding[k] for k in ("audience", "epoch", "key_id")):
            raise Problem(
                "AccessIssuerInactive", 503, "현재 외부 issuer 세대의 활성화가 필요합니다."
            )
        return row

    def lease(self, tenant_id, lease_id, principal_id=None):
        row = self.c.execute(
            "SELECT l.* FROM control.access_leases l "
            "JOIN control.principals p ON p.id=l.principal_id "
            "JOIN control.memberships m ON m.tenant_id=l.tenant_id AND m.project_id=l.project_id AND m.principal_id=p.id "
            "LEFT JOIN control.agents a ON a.id=l.agent_id "
            "LEFT JOIN control.inventory_scopes s ON s.agent_id=a.id "
            "JOIN control.principals ap ON ap.id=l.approved_by "
            "WHERE l.tenant_id=%s AND l.id=%s AND l.state='Approved' "
            "AND l.expires_at>clock_timestamp() AND l.policy_version=1 AND l.profile_version=1 "
            "AND NOT p.disabled AND p.revision=l.principal_revision "
            "AND m.active AND m.revision=l.membership_revision "
            "AND (l.serving_group_id IS NOT NULL OR (NOT a.disabled AND a.revision=l.agent_revision "
            "AND a.project_id=l.project_id AND a.tenant_id=l.tenant_id "
            "AND a.source_id=l.source_id AND a.cluster_uid=l.cluster_uid AND a.namespace=l.namespace "
            "AND s.namespace_uid=l.namespace_uid)) AND NOT ap.disabled AND ap.policy_admin "
            "AND ap.revision=l.approver_revision",
            (tenant_id, lease_id),
        ).fetchone()
        if not row or (principal_id is not None and row["principal_id"] != principal_id):
            raise Problem("AccessLeaseUnavailable", 403, "현재 접근 승인이 필요합니다.")
        if row["serving_group_id"] is not None:
            from gpu_platform.adapters.postgres.serving_access_targets import current

            try:
                current(self.c, row)
            except Problem:
                raise Problem(
                    "AccessLeaseUnavailable", 403, "현재 LWS 접근 승인이 필요합니다."
                ) from None
        return row

    def issue(self, row, binding, token_hash):
        count = self.c.execute(
            "SELECT count(*) AS n FROM control.access_credentials WHERE lease_id=%s AND issued_at>clock_timestamp()-interval '60 seconds'",
            (row["id"],),
        ).fetchone()["n"]
        if count >= 10:
            raise Problem("AccessIssuanceRateLimited", 429, "잠시 후 발급을 다시 시도하세요.")
        issued = self.c.execute(
            "WITH stamp AS MATERIALIZED (SELECT clock_timestamp() AS now) "
            "INSERT INTO control.access_credentials(token_hash,lease_id,tenant_id,issuer_id,epoch,key_id,audience,lease_revision,revocation_generation,issued_at,expires_at) "
            "SELECT %s,%s,%s,%s,%s,%s,%s,%s,%s,now,LEAST(now+interval '60 seconds',%s) FROM stamp WHERE now<%s RETURNING issued_at,expires_at",
            (
                token_hash,
                row["id"],
                row["tenant_id"],
                binding["issuer_id"],
                binding["epoch"],
                binding["key_id"],
                binding["audience"],
                row["revision"],
                row["revocation_generation"],
                row["expires_at"],
                row["expires_at"],
            ),
        ).fetchone()
        if not issued:
            raise Problem("AccessLeaseUnavailable", 403, "접근 승인 기한이 지났습니다.")
        return issued

    def credential(self, token_hash, binding):
        candidate = self.c.execute(
            "SELECT tenant_id FROM control.access_credentials WHERE token_hash=%s", (token_hash,)
        ).fetchone()
        if not candidate:
            raise Problem("InvalidAccessCredential", 401, "유효한 접근 credential이 필요합니다.")
        self.c.execute(
            "SELECT id FROM control.tenants WHERE id=%s FOR SHARE", (candidate["tenant_id"],)
        )
        self.require_issuer(candidate["tenant_id"], binding)
        row = self.c.execute(
            "SELECT * FROM control.access_credentials WHERE token_hash=%s AND expires_at>clock_timestamp() AND issued_at<=clock_timestamp()",
            (token_hash,),
        ).fetchone()
        if not row or any(
            str(row[k]) != binding[k] for k in ("issuer_id", "epoch", "audience", "key_id")
        ):
            raise Problem("InvalidAccessCredential", 401, "유효한 접근 credential이 필요합니다.")
        lease = self.lease(row["tenant_id"], row["lease_id"])
        if (
            lease["revision"] != row["lease_revision"]
            or lease["revocation_generation"] != row["revocation_generation"]
        ):
            raise Problem("InvalidAccessCredential", 401, "접근 승인 세대가 변경되었습니다.")
        return {"credential": row, "lease": lease}
