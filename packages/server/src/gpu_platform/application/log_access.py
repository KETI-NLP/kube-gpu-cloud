"""Explicit log authorization, independently activated provider, and metadata-only audit."""

from gpu_platform.domain.models import Actor, Problem

LOG_PROFILES = {"workload-log-reader", "project-log-reader"}


class LogAccess:
    def __init__(self, manager, provider, credential, lease_id, attempt_id, pod_uid):
        self.manager, self.provider = manager, provider
        self.credential, self.lease_id, self.attempt_id, self.pod_uid = (
            credential,
            lease_id,
            attempt_id,
            pod_uid,
        )

    def authority(self, audit=None):
        with self.manager.uow() as u:
            session, lease = self.manager.checked(u, self.credential, self.lease_id)
            if lease["profile"] not in LOG_PROFILES or lease["profile_version"] != 1:
                raise Problem("LogPermissionRequired", 403, "명시적인 로그 읽기 승인이 필요합니다.")
            if self.provider is None:
                raise Problem("LogProviderUnavailable", 503, "별도 로그 provider가 필요합니다.")
            self.provider.current()
            binding = self.provider.descriptor()
            reader = self.manager.provider.descriptor()
            if binding["contract"] != "restricted-log-v1" or any(
                binding[k] == reader[k] for k in ("id", "service_account_uid", "token_sha256")
            ):
                raise Problem("LogProviderUnavailable", 503, "독립 로그 신원이 필요합니다.")
            row = u.reader_providers.get(lease["tenant_id"], binding["id"])
            if (
                not row
                or row["state"] != "Active"
                or not u.reader_providers.valid(row, binding)
                or row["proof"]
                != {
                    "identity": "Matched",
                    "scope": "Matched",
                    "permission_checks": 23,
                    "permission_contract": "restricted-log-v1",
                    "actual_negative_requests": False,
                }
                or any(
                    str(lease[k]) != binding[k]
                    for k in ("agent_id", "source_id", "cluster_uid", "namespace", "namespace_uid")
                )
            ):
                raise Problem(
                    "LogProviderInactive", 503, "현재 범위의 활성 로그 provider가 필요합니다."
                )
            proof = u.execution_objects.read(lease, self.attempt_id)
            pods = [
                item
                for item in proof["items"]
                if item["resource"] == "pods" and item["object_uid"] == self.pod_uid
            ]
            if len(pods) != 1:
                raise Problem("NotFound", 404, "허용된 Pod UID 증거가 없습니다.")
            container = u.execution_objects.log_container(lease)
            self.manager.checked(u, self.credential, self.lease_id)
            if audit is not None:
                u.operations.audit(
                    Actor(lease["tenant_id"], lease["principal_id"], "cluster-credential"),
                    lease["project_id"],
                    "cluster.logs.open",
                    lease["id"],
                    {
                        **audit,
                        "attempt_id": str(self.attempt_id),
                        "pod_uid": str(self.pod_uid),
                        "container": container,
                        "profile": lease["profile"],
                        "profile_version": 1,
                        "lease_revision": lease["revision"],
                        "session_revision": session["revision"],
                        "log_provider_id": binding["id"],
                        "log_provider_revision": row["revision"],
                    },
                )
                u.commit()
            return {
                "proof": proof,
                "pod": pods[0],
                "container": container,
                "session_revision": session["revision"],
                "reader_revision": session["provider_revision"],
                "log_provider_revision": row["revision"],
                "log_provider_hash": row["config_hash"],
            }
