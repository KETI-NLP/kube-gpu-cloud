"""A follow connection retains one authority generation, never a permission cache."""

from gpu_platform.domain.models import Problem


class SnapshotFollow:
    def __init__(self, manager, reader, gateway, credential, lease_id, attempt_id, resource):
        self.manager, self.reader, self.gateway = manager, reader, gateway
        self.credential, self.lease_id, self.attempt_id = credential, lease_id, attempt_id
        self.resource = resource
        self.baseline = self.authority()

    def authority(self):
        self.gateway.current()
        before = self.manager.authorize(self.credential, self.lease_id)
        proof = self.manager.objects(self.credential, self.lease_id, self.attempt_id)
        after = self.manager.authorize(self.credential, self.lease_id)
        self.gateway.current()
        if before != after:
            raise Problem("StreamAuthorityChanged", 403, "연결 권한이 변경되었습니다.")
        return after, proof

    def check(self):
        if self.authority() != self.baseline:
            raise Problem("StreamAuthorityChanged", 403, "연결 권한이 변경되었습니다.")

    def snapshot(self):
        self.check()
        value = self.reader(
            self.manager, self.credential, self.lease_id, self.attempt_id, self.resource
        )
        self.check()
        return value
