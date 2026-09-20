import hashlib
from collections.abc import Callable

from gpu_platform.application.ports import UnitOfWork


class ReportService:
    def __init__(self, uow: Callable[[], UnitOfWork]):
        self.uow = uow

    def register(self, token, agent_id, values):
        with self.uow() as u:
            agent = u.agents.authenticate(
                agent_id, hashlib.sha256(token.encode()).hexdigest(), write=True
            )
            result = u.reports.register(agent, values)
            u.commit()
            return result

    def ingest(self, token, producer_id, body):
        with self.uow() as u:
            result = u.reports.ingest(hashlib.sha256(token.encode()).hexdigest(), producer_id, body)
            u.commit()
            return result

    def control(self, token, agent_id, producer_id, body):
        with self.uow() as u:
            agent = u.agents.authenticate(
                agent_id, hashlib.sha256(token.encode()).hexdigest(), write=True
            )
            result = u.reports.control(agent, producer_id, body)
            u.commit()
            return result

    def read(self, token, workload_id, page=None, *, user=False):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(token.encode()).hexdigest())
            if user:
                from gpu_platform.domain.models import Problem

                submission = u.user_workloads.get(actor, workload_id)
                u.identity.authorize(
                    actor, submission["project_id"], "view", submission["owner_id"]
                )
                if not submission.get("execution"):
                    raise Problem("ExecutionNotStarted", 409, "실행된 사용자 작업이 필요합니다.")
                workload_id = submission["execution"]["workload_id"]
            workload = u.workloads.get(actor, workload_id)
            u.identity.authorize(actor, workload["project_id"], "view")
            return u.reports.history(workload, *page) if page else u.reports.latest(workload)

    def retirement(self, token, agent_id, producer_id, body=None):
        with self.uow() as u:
            agent = u.agents.authenticate(
                agent_id, hashlib.sha256(token.encode()).hexdigest(), write=True
            )
            result = u.reports.retirement(agent, producer_id, body)
            u.commit()
            return result

    def retire_unregistered(self, token, agent_id, producer, body):
        with self.uow() as u:
            agent = u.agents.authenticate(
                agent_id, hashlib.sha256(token.encode()).hexdigest(), write=True
            )
            result = u.reports.retire_unregistered(agent, producer, body)
            u.commit()
            return result
