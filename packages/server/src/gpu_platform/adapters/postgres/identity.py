from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Actor, Problem


class Identity:
    def __init__(self, conn, verifier=None):
        self.c = conn
        self.verifier = verifier
        self.auth_mode = "oidc-access-token" if verifier is not None else "local-development"

    def authenticate(self, token_hash: str, exclusive: bool = False) -> Actor:
        if self.verifier is not None:
            issuer, subject = self.verifier.resolve(token_hash)
            row = self.c.execute(
                "SELECT principal_id AS id,tenant_id FROM control.external_identities "
                "WHERE issuer=%s AND subject=%s",
                (issuer, subject),
            ).fetchone()
        else:
            row = self.c.execute(
                "SELECT id,tenant_id,subject FROM control.principals WHERE token_hash=%s",
                (token_hash,),
            ).fetchone()
        if not row:
            raise Problem("Unauthenticated", 401, "등록된 유효한 credential이 필요합니다.")
        self.c.execute(
            "SELECT id FROM control.tenants WHERE id=%s "
            + ("FOR UPDATE" if exclusive else "FOR SHARE"),
            (row["tenant_id"],),
        ).fetchone()
        current = self.c.execute(
            "SELECT * FROM control.principals WHERE id=%s FOR SHARE", (row["id"],)
        ).fetchone()
        if current["disabled"] or (self.verifier is None and current["token_hash"] != token_hash):
            raise Problem("Unauthenticated", 401, "비활성 또는 만료 credential입니다.")
        return Actor(
            current["tenant_id"], current["id"], current["subject"], current["policy_admin"]
        )

    def for_admission(self, tenant_id, principal_id):
        self.c.execute("SELECT id FROM control.tenants WHERE id=%s FOR SHARE", (tenant_id,))
        row = self.c.execute(
            "SELECT * FROM control.principals WHERE tenant_id=%s AND id=%s FOR SHARE",
            (tenant_id, principal_id),
        ).fetchone()
        if row is None or row["disabled"]:
            raise Problem("PermissionRevoked", 403, "실행 권한이 철회되었습니다.")
        return Actor(row["tenant_id"], row["id"], row["subject"], row["policy_admin"])

    def authorize(self, actor: Actor, project_id: UUID, action: str, owner: UUID | None = None):
        team = self.c.execute(
            "SELECT billing_team_id FROM control.projects WHERE tenant_id=%s AND id=%s",
            (actor.tenant_id, project_id),
        ).fetchone()
        if team:
            self.c.execute(
                "SELECT id FROM control.teams WHERE id=%s FOR SHARE", (team["billing_team_id"],)
            )
        project = self.c.execute(
            "SELECT id FROM control.projects WHERE tenant_id=%s AND id=%s FOR SHARE",
            (actor.tenant_id, project_id),
        ).fetchone()
        member = self.c.execute(
            "SELECT role FROM control.memberships WHERE tenant_id=%s AND project_id=%s AND principal_id=%s AND active",
            (actor.tenant_id, project_id, actor.id),
        ).fetchone()
        if not project or not member:
            raise Problem("NotFound", 404, "접근 가능한 자원이 없습니다.")
        if action == "cancel" and owner != actor.id and member["role"] != "manager":
            raise Problem("Forbidden", 403, "타 사용자 작업의 취소 권한이 없습니다.")

    def projects(self, actor: Actor):
        return self.c.execute(
            "SELECT p.id,p.name FROM control.projects p JOIN control.memberships m ON (p.tenant_id,p.id)=(m.tenant_id,m.project_id) WHERE p.tenant_id=%s AND m.principal_id=%s AND m.active ORDER BY p.id",
            (actor.tenant_id, actor.id),
        ).fetchall()

    @staticmethod
    def require_admin(actor):
        if not actor.policy_admin:
            raise Problem("Forbidden", 403, "정책 관리 권한이 필요합니다.")

    def project_exists(self, actor, project_id, lock=False):
        row = self.c.execute(
            "SELECT * FROM control.projects WHERE tenant_id=%s AND id=%s",
            (actor.tenant_id, project_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 프로젝트가 없습니다.")
        if lock:
            self.c.execute(
                "SELECT id FROM control.teams WHERE id=%s FOR UPDATE", (row["billing_team_id"],)
            )
            self.c.execute("SELECT id FROM control.projects WHERE id=%s FOR UPDATE", (project_id,))
        return row

    def principal(self, actor, principal_id, lock=False):
        row = self.c.execute(
            "SELECT id,tenant_id,subject,disabled,policy_admin,revision FROM control.principals WHERE tenant_id=%s AND id=%s"
            + (" FOR UPDATE" if lock else ""),
            (actor.tenant_id, principal_id),
        ).fetchone()
        if row is None:
            raise Problem("NotFound", 404, "접근 가능한 신원이 없습니다.")
        return row

    def principals(self, actor, limit, after):
        return self.c.execute(
            "SELECT id,tenant_id,subject,disabled,policy_admin,revision FROM control.principals WHERE tenant_id=%s"
            + (" AND id>%s" if after else "")
            + " ORDER BY id LIMIT %s",
            (actor.tenant_id, *([after] if after else []), limit),
        ).fetchall()

    def create_principal(self, actor, subject):
        principal = uuid4()
        # authenticate always compares a SHA256 hexadecimal digest. This
        # non-digest marker can never authenticate, even when its value/UUID is
        # known. Registration does not mint a local credential or OIDC binding.
        row = self.c.execute(
            "INSERT INTO control.principals(id,tenant_id,subject,token_hash,disabled,policy_admin) "
            "VALUES (%s,%s,%s,%s,false,false) ON CONFLICT (tenant_id,subject) DO NOTHING "
            "RETURNING id,tenant_id,subject,disabled,policy_admin,revision",
            (principal, actor.tenant_id, subject, "unbound:" + str(principal)),
        ).fetchone()
        if row is None:
            raise Problem("PrincipalExists", 409, "같은 tenant의 신원이 이미 등록되었습니다.")
        return row

    def memberships(self, actor, project, limit, after):
        self.project_exists(actor, project)
        return self.c.execute(
            "SELECT project_id,principal_id,role,active,revision FROM control.memberships WHERE tenant_id=%s AND project_id=%s"
            + (" AND principal_id>%s" if after else "")
            + " ORDER BY principal_id LIMIT %s",
            (actor.tenant_id, project, *([after] if after else []), limit),
        ).fetchall()

    def update_principal(self, actor, target, revision, values):
        if target == actor.id:
            raise Problem("SelfChangeForbidden", 409, "자기 신원의 관리 상태는 변경할 수 없습니다.")
        row = self.principal(actor, target, lock=True)
        if row["revision"] != revision:
            raise Problem("RevisionMismatch", 412, "신원 revision이 변경되었습니다.")
        if row["policy_admin"] and (values["disabled"] or not values["policy_admin"]):
            count = self.c.execute(
                "SELECT count(*) AS n FROM control.principals WHERE tenant_id=%s AND policy_admin AND NOT disabled",
                (actor.tenant_id,),
            ).fetchone()["n"]
            if not row["disabled"] and count <= 1:
                raise Problem("LastAdministrator", 409, "마지막 활성 관리자를 제거할 수 없습니다.")
        result = self.c.execute(
            "UPDATE control.principals SET disabled=%s,policy_admin=%s,revision=revision+1 WHERE id=%s RETURNING id,tenant_id,subject,disabled,policy_admin,revision",
            (values["disabled"], values["policy_admin"], target),
        ).fetchone()
        if values["disabled"] and not row["disabled"]:
            self.revoke(actor, target, None, result["revision"])
        return result

    def update_membership(self, actor, project, target, revision, values):
        self.principal(actor, target, lock=True)
        self.project_exists(actor, project, lock=True)
        row = self.c.execute(
            "SELECT * FROM control.memberships WHERE tenant_id=%s AND project_id=%s AND principal_id=%s FOR UPDATE",
            (actor.tenant_id, project, target),
        ).fetchone()
        if (row["revision"] if row else 0) != revision:
            raise Problem("RevisionMismatch", 412, "membership revision이 변경되었습니다.")
        result = self.c.execute(
            "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role,active) VALUES (%s,%s,%s,%s,%s) ON CONFLICT(tenant_id,project_id,principal_id) DO UPDATE SET role=excluded.role,active=excluded.active,revision=control.memberships.revision+1 RETURNING project_id,principal_id,role,active,revision",
            (actor.tenant_id, project, target, values["role"], values["active"]),
        ).fetchone()
        if row and row["active"] and not values["active"]:
            self.revoke(actor, target, project, result["revision"])
        return result

    def revoke(self, actor, target, project, revision):
        self.c.execute(
            "INSERT INTO control.revocations(id,tenant_id,principal_id,project_id,cutoff_revision) VALUES (%s,%s,%s,%s,%s)",
            (uuid4(), actor.tenant_id, target, project, revision),
        )

    def workload_revoked(self, workload):
        return (
            self.c.execute(
                "SELECT 1 FROM control.revocations r WHERE r.tenant_id=%s AND r.principal_id=%s AND ((r.project_id IS NULL AND r.cutoff_revision>%s) OR (r.project_id=%s AND r.cutoff_revision>%s)) LIMIT 1",
                (
                    workload["tenant_id"],
                    workload["submitter_id"],
                    workload["principal_revision"],
                    workload["project_id"],
                    workload["membership_revision"],
                ),
            ).fetchone()
            is not None
        )

    def revoked_workloads(self, limit=50):
        return self.c.execute(
            "SELECT w.id,w.tenant_id,w.submitter_id FROM control.workloads w WHERE w.coordinator IN ('batch','user-cpu','user-training') AND w.desired='Run' AND EXISTS(SELECT 1 FROM control.attempts a WHERE a.workload_id=w.id AND a.phase<>'Finished') AND EXISTS(SELECT 1 FROM control.revocations r WHERE r.tenant_id=w.tenant_id AND r.principal_id=w.submitter_id AND ((r.project_id IS NULL AND r.cutoff_revision>w.principal_revision) OR (r.project_id=w.project_id AND r.cutoff_revision>w.membership_revision))) ORDER BY w.created_at,w.id LIMIT %s",
            (limit,),
        ).fetchall()

    def admin_replay(self, actor, action, key, digest):
        row = self.c.execute(
            "INSERT INTO control.admin_commands(tenant_id,actor_id,action,key,request_hash) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING key",
            (actor.tenant_id, actor.id, action, key, digest),
        ).fetchone()
        if row:
            return None
        old = self.c.execute(
            "SELECT request_hash,response FROM control.admin_commands WHERE tenant_id=%s AND actor_id=%s AND action=%s AND key=%s",
            (actor.tenant_id, actor.id, action, key),
        ).fetchone()
        if old["request_hash"] != digest:
            raise Problem("IdempotencyConflict", 409, "같은 key의 입력이 다릅니다.")
        return old["response"]

    def admin_remember(self, actor, action, key, response):
        self.c.execute(
            "UPDATE control.admin_commands SET response=%s WHERE tenant_id=%s AND actor_id=%s AND action=%s AND key=%s",
            (Jsonb(response), actor.tenant_id, actor.id, action, key),
        )

    def audit_access(self, actor, project):
        if actor.policy_admin:
            if project:
                self.project_exists(actor, project)
            return
        if project is None:
            raise Problem("Forbidden", 403, "tenant 감사는 관리자 전용입니다.")
        self.authorize(actor, project, "view")
        member = self.c.execute(
            "SELECT role FROM control.memberships WHERE tenant_id=%s AND project_id=%s AND principal_id=%s",
            (actor.tenant_id, project, actor.id),
        ).fetchone()
        if member["role"] != "manager":
            raise Problem("Forbidden", 403, "프로젝트 관리자 권한이 필요합니다.")
