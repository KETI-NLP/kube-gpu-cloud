from psycopg.types.json import Jsonb

from gpu_platform.domain.models import Problem


class ReaderProviders:
    def __init__(self, conn):
        self.c = conn

    def get(self, tenant_id, provider_id):
        return self.c.execute(
            "SELECT *, clock_timestamp() AS now FROM control.reader_providers WHERE tenant_id=%s AND id=%s",
            (tenant_id, provider_id),
        ).fetchone()

    def target(self, tenant_id, binding):
        if binding.get("contract") == "restricted-serving-reader-v1":
            from gpu_platform.adapters.postgres.serving_access_targets import target

            group = target(
                self.c,
                tenant_id,
                binding["project_id"],
                binding["serving_group_id"],
                binding["serving_lws_uid"],
            )
            if any(
                str(group["binding"][k]) != binding[k]
                for k in ("cluster_uid", "namespace", "namespace_uid")
            ):
                raise Problem("ProviderTargetMismatch", 409, "중앙 LWS provider 대상이 다릅니다.")
            return {
                k: binding[k]
                for k in (
                    "project_id",
                    "serving_group_id",
                    "serving_lws_uid",
                    "cluster_uid",
                    "namespace",
                    "namespace_uid",
                )
            }
        row = self.c.execute(
            "SELECT a.project_id,a.revision AS agent_revision,a.source_id,a.cluster_uid,a.namespace,s.namespace_uid "
            "FROM control.agents a JOIN control.inventory_scopes s ON s.agent_id=a.id "
            "WHERE a.id=%s AND a.tenant_id=%s AND NOT a.disabled",
            (binding["agent_id"], tenant_id),
        ).fetchone()
        if not row or any(
            str(row[k]) != binding[k]
            for k in ("source_id", "cluster_uid", "namespace", "namespace_uid")
        ):
            raise Problem("ProviderTargetMismatch", 409, "등록된 실행 범위와 provider가 다릅니다.")
        return {
            k: str(v) if k in ("project_id", "source_id", "namespace_uid") else v
            for k, v in row.items()
        }

    def valid(self, row, binding):
        if (
            not row
            or row["config_hash"] != binding["config_hash"]
            or row["expires_at"] <= row["now"]
        ):
            return False
        actor = self.c.execute(
            "SELECT revision FROM control.principals WHERE id=%s AND tenant_id=%s AND NOT disabled AND policy_admin",
            (row["actor_id"], row["tenant_id"]),
        ).fetchone()
        if not actor or actor["revision"] != row["actor_revision"]:
            return False
        try:
            return self.target(row["tenant_id"], binding) == row["target"]
        except Problem:
            return False

    def start(self, actor, binding, revision):
        old = self.get(actor.tenant_id, binding["id"])
        if (old["revision"] if old else 0) != revision:
            raise Problem("RevisionMismatch", 412, "provider revision이 변경되었습니다.")
        used = self.c.execute(
            "SELECT config_hash FROM control.reader_provider_epochs WHERE tenant_id=%s AND provider_id=%s AND epoch=%s",
            (actor.tenant_id, binding["id"], binding["epoch"]),
        ).fetchone()
        if used and (
            not old
            or str(old["epoch"]) != binding["epoch"]
            or old["state"] == "Revoked"
            or used["config_hash"] != binding["config_hash"]
        ):
            raise Problem("ProviderEpochReused", 409, "새로운 provider epoch가 필요합니다.")
        current = self.c.execute(
            "SELECT revision FROM control.principals WHERE id=%s", (actor.id,)
        ).fetchone()
        row = self.c.execute(
            "INSERT INTO control.reader_providers(tenant_id,id,agent_id,serving_group_id,epoch,config_hash,binding,target,state,revision,actor_id,actor_revision,started_at,expires_at) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'Checking',%s,%s,%s,statement_timestamp(),statement_timestamp()+interval '300 seconds') "
            "ON CONFLICT(tenant_id,id) DO UPDATE SET agent_id=EXCLUDED.agent_id,serving_group_id=EXCLUDED.serving_group_id,epoch=EXCLUDED.epoch,config_hash=EXCLUDED.config_hash,"
            "binding=EXCLUDED.binding,target=EXCLUDED.target,state='Checking',revision=EXCLUDED.revision,actor_id=EXCLUDED.actor_id,"
            "actor_revision=EXCLUDED.actor_revision,started_at=EXCLUDED.started_at,expires_at=EXCLUDED.expires_at,proof=NULL,error_code=NULL RETURNING *",
            (
                actor.tenant_id,
                binding["id"],
                binding["agent_id"],
                binding.get("serving_group_id"),
                binding["epoch"],
                binding["config_hash"],
                Jsonb(binding),
                Jsonb(self.target(actor.tenant_id, binding)),
                revision + 1,
                actor.id,
                current["revision"],
            ),
        ).fetchone()
        self.c.execute(
            "INSERT INTO control.reader_provider_epochs VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            (actor.tenant_id, binding["id"], binding["epoch"], binding["config_hash"]),
        )
        return row

    def finish(self, row, state, proof=None, error=None):
        result = self.c.execute(
            "UPDATE control.reader_providers SET state=%s,revision=revision+1,proof=%s,error_code=%s "
            "WHERE tenant_id=%s AND id=%s AND (%s<>'Active' OR expires_at>clock_timestamp()) RETURNING *",
            (
                state,
                Jsonb(proof) if proof is not None else None,
                error,
                row["tenant_id"],
                row["id"],
                state,
            ),
        ).fetchone()
        if not result:
            raise Problem("ProviderNotVerified", 409, "검증 기한이 지났습니다.")
        return result

    def change(self, actor, row, state):
        result = self.finish(row, state, row["proof"])
        current = self.c.execute(
            "SELECT revision FROM control.principals WHERE id=%s", (actor.id,)
        ).fetchone()
        self.c.execute(
            "UPDATE control.reader_providers SET actor_id=%s,actor_revision=%s WHERE tenant_id=%s AND id=%s",
            (actor.id, current["revision"], actor.tenant_id, row["id"]),
        )
        return result

    def event(self, actor, row, reason):
        self.c.execute(
            "INSERT INTO control.reader_provider_events(tenant_id,provider_id,revision,state,actor_id,body) VALUES (%s,%s,%s,%s,%s,%s)",
            (
                actor.tenant_id,
                row["id"],
                row["revision"],
                row["state"],
                actor.id,
                Jsonb(
                    {
                        "reason": reason,
                        "config_hash": row["config_hash"],
                        "error_code": row["error_code"],
                        "proof": row["proof"],
                    }
                ),
            ),
        )
