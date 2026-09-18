"""Product-login diagnostics, not a cluster credential or gateway activation."""

from gpu_platform.application.access_leases import AccessLeaseService


class ExecutionObjectService:
    def __init__(self, uow):
        self.uow = uow

    def read(self, token, lease_id, attempt_id):
        with self.uow() as u:
            actor = AccessLeaseService.actor(u, token)
            u.access_leases.get(actor, lease_id)
            lease = u.access_credentials.lease(actor.tenant_id, lease_id, actor.id)
            result = u.execution_objects.read(lease, attempt_id)
            # The query itself may cross the DB-clock deadline.
            u.access_credentials.lease(actor.tenant_id, lease_id, actor.id)
            return result
