from gpu_platform.application.credits import CreditService, public
from gpu_platform.application.service import Service
from gpu_platform.domain.credits import utc_month
from gpu_platform.domain.models import Problem


class CreditCorrectionService(CreditService):
    def read_access(self, u, actor, project):
        self.project(u, actor, project)
        if not u.credit_management.manager(actor, project):
            raise Problem(
                "Forbidden", 403, "정정/기간 조회는 project manager 또는 정책 관리자만 가능합니다."
            )

    def change_correction(self, token, target, values, revision, key):
        with self.uow() as u:
            actor = self.actor(u, token, write=True)
            row = (
                u.credit_corrections.get(actor.tenant_id, target)
                if target
                else u.credit_corrections.group(actor.tenant_id, values["group_id"])
            )
            self.project(u, actor, row["project_id"])
            action = f"credit.correction.{'decide' if target else 'request'}:{target or values['group_id']}"
            digest = Service.digest({"values": values, "revision": revision})
            replay = u.identity.admin_replay(actor, action, key, digest)
            if replay is not None:
                return replay
            if target:
                result = u.credit_corrections.decide(actor, target, revision, values)
            else:
                if revision != 0:
                    raise Problem("RevisionMismatch", 412, "새 정정 요청의 revision은0입니다.")
                result = u.credit_corrections.request(actor, values)
            response = public(result)
            u.identity.admin_remember(actor, action, key, response)
            u.operations.audit(
                actor,
                row["project_id"],
                "credit.correction.decide" if target else "credit.correction.request",
                result["id"],
                {
                    "reason": values["reason"],
                    "state": result["state"],
                    "revision": result["revision"],
                    "request_hash": digest,
                },
            )
            u.commit()
            return response

    def correction(self, token, target):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, token)
            row = u.credit_corrections.get(actor.tenant_id, target)
            self.read_access(u, actor, row["project_id"])
            return public(row)

    def correction_page(self, token, project, limit, after):
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, token)
            self.read_access(u, actor, project)
            return u.credit_corrections.page(actor.tenant_id, project, limit, after)

    def period(self, token, project, start, *, limit=None, after=None):
        try:
            valid = utc_month(start)[0] == start and start.utcoffset().total_seconds() == 0
        except (ValueError, OverflowError):
            valid = False
        if not valid:
            raise Problem("InvalidPeriod", 422, "표현 가능한 UTC 월 시작/종료 시각이 필요합니다.")
        with self.uow() as u:
            u.credit_management.read_snapshot()
            actor = self.actor(u, token)
            self.read_access(u, actor, project)
            if limit is not None:
                return u.credit_periods.allocations(actor.tenant_id, project, start, limit, after)
            return public(u.credit_periods.summary(actor.tenant_id, project, start))
