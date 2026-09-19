import hashlib
from datetime import timedelta
from uuid import uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_backends import INVOCATION_AUDIENCE


class ServingBackends:
    def __init__(self, conn):
        self.c = conn

    def latest(self, tenant, deployment):
        return self.c.execute(
            """SELECT * FROM control.serving_backends WHERE tenant_id=%s AND deployment_id=%s
            ORDER BY generation DESC LIMIT 1""",
            (tenant, deployment),
        ).fetchone()

    def get(self, tenant, backend_id):
        row = self.c.execute(
            "SELECT * FROM control.serving_backends WHERE tenant_id=%s AND id=%s",
            (tenant, backend_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "등록된 backend가 없습니다.")
        return row

    def active(self, row):
        if row is None or row["revoked_at"] is not None:
            raise Problem("ServingBackendInactive", 503, "현재 활성 backend 등록이 필요합니다.")
        valid = self.c.execute(
            "SELECT 1 FROM control.principals WHERE id=%s AND tenant_id=%s AND NOT disabled AND policy_admin AND revision=%s",
            (row["approved_by"], row["tenant_id"], row["approver_revision"]),
        ).fetchone()
        if not valid:
            raise Problem("ServingBackendInactive", 503, "backend 승인자의 권한이 변경되었습니다.")

    def register(self, actor, group, descriptor, witness, previous):
        if previous is not None and previous["revoked_at"] is None:
            self.revoke(previous)
        return self.c.execute(
            """INSERT INTO control.serving_backends
            (id,tenant_id,project_id,deployment_id,group_id,generation,descriptor,witness,approved_by,approver_revision)
            SELECT %s,%s,%s,%s,%s,%s,%s,%s,%s,p.revision FROM control.principals p WHERE p.id=%s RETURNING *""",
            (
                uuid4(),
                actor.tenant_id,
                group["project_id"],
                group["deployment_id"],
                group["id"],
                1 if previous is None else previous["generation"] + 1,
                Jsonb(descriptor),
                Jsonb(witness),
                actor.id,
                actor.id,
            ),
        ).fetchone()

    def revoke(self, row):
        result = self.c.execute(
            "UPDATE control.serving_backends SET revoked_at=clock_timestamp() WHERE id=%s AND revoked_at IS NULL RETURNING *",
            (row["id"],),
        ).fetchone()
        self.c.execute(
            "UPDATE control.serving_invocation_credentials SET revoked_at=clock_timestamp() WHERE backend_id=%s AND revoked_at IS NULL",
            (row["id"],),
        )
        return result or row

    def bind(self, invocation_id, backend_id):
        self.c.execute(
            "INSERT INTO control.serving_invocation_backend_bindings VALUES(%s,%s)",
            (invocation_id, backend_id),
        )

    def identity_revisions(self, actor, project):
        return self.c.execute(
            """SELECT p.revision AS principal_revision,m.revision AS membership_revision
            FROM control.principals p JOIN control.memberships m ON m.principal_id=p.id AND m.tenant_id=p.tenant_id
            WHERE p.id=%s AND p.tenant_id=%s AND m.project_id=%s AND NOT p.disabled AND m.active""",
            (actor.id, actor.tenant_id, project),
        ).fetchone()

    def issue_credential(self, actor, backend, group, secret, now):
        count = self.c.execute(
            "SELECT count(*) AS n FROM control.serving_invocation_credentials WHERE backend_id=%s AND caller_id=%s AND issued_at>%s-interval '60 seconds'",
            (backend["id"], actor.id, now),
        ).fetchone()["n"]
        if count >= 10:
            raise Problem(
                "InvocationCredentialRateLimited", 429, "잠시 후 호출 credential을 발급하세요."
            )
        self.c.execute(
            "UPDATE control.serving_invocation_credentials SET revoked_at=clock_timestamp() WHERE backend_id=%s AND caller_id=%s AND revoked_at IS NULL",
            (backend["id"], actor.id),
        )
        current = self.identity_revisions(actor, group["project_id"])
        return self.c.execute(
            """INSERT INTO control.serving_invocation_credentials
            (id,token_hash,backend_id,caller_id,principal_revision,membership_revision,audience,issued_at,expires_at)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (
                uuid4(),
                hashlib.sha256(secret.encode()).hexdigest(),
                backend["id"],
                actor.id,
                current["principal_revision"],
                current["membership_revision"],
                INVOCATION_AUDIENCE,
                now,
                min(now + timedelta(seconds=60), group["deadline"]),
            ),
        ).fetchone()

    def revoke_credential(self, actor, deployment, credential_id):
        row = self.c.execute(
            """SELECT c.* FROM control.serving_invocation_credentials c JOIN control.serving_backends b ON b.id=c.backend_id
            WHERE c.id=%s AND c.caller_id=%s AND b.tenant_id=%s AND b.deployment_id=%s""",
            (credential_id, actor.id, actor.tenant_id, deployment),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 호출 credential이 없습니다.")
        changed = row["revoked_at"] is None
        if changed:
            row = self.c.execute(
                "UPDATE control.serving_invocation_credentials SET revoked_at=clock_timestamp() WHERE id=%s RETURNING *",
                (row["id"],),
            ).fetchone()
        return row, changed

    def authenticate(self, secret, deployment, identity):
        hashed = hashlib.sha256(secret.encode()).hexdigest()
        candidate = self.c.execute(
            """SELECT c.*,b.tenant_id,b.project_id,b.deployment_id FROM control.serving_invocation_credentials c
            JOIN control.serving_backends b ON b.id=c.backend_id WHERE c.token_hash=%s""",
            (hashed,),
        ).fetchone()
        if not candidate or str(candidate["deployment_id"]) != str(deployment):
            raise Problem(
                "InvalidInvocationCredential", 401, "유효한 배포별 호출 credential이 필요합니다."
            )
        try:
            actor = identity.for_admission(candidate["tenant_id"], candidate["caller_id"])
            identity.authorize(actor, candidate["project_id"], "submit")
            current = self.c.execute(
                "SELECT * FROM control.serving_invocation_credentials WHERE id=%s AND revoked_at IS NULL AND issued_at<=clock_timestamp() AND expires_at>clock_timestamp()",
                (candidate["id"],),
            ).fetchone()
            backend = self.get(actor.tenant_id, candidate["backend_id"])
            self.active(backend)
            revisions = self.identity_revisions(actor, candidate["project_id"])
            if (
                not current
                or current["audience"] != INVOCATION_AUDIENCE
                or any(
                    current[k] != revisions[k]
                    for k in ("principal_revision", "membership_revision")
                )
            ):
                raise ValueError("invalid current credential")
        except (Problem, ValueError):
            raise Problem(
                "InvalidInvocationCredential", 401, "호출 credential이 만료되거나 철회되었습니다."
            ) from None
        return actor
