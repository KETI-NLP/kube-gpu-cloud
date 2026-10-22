from gpu_platform.application.execution_objects import ExecutionObjectService
from gpu_platform.domain.models import Problem


def read_with_provider(service, token, lease_id, attempt_id, resource, object_uid=None):
    # Private composition only. A public gateway still needs its own audience/Active lease gate.
    from gpu_platform.adapters.restricted_objects import ObjectBinding, RestrictedObjectReader

    generation = service.require(token, lease_id)

    class Authority:
        def read(self, token, lease_id, attempt_id):
            if service.require(token, lease_id) != generation:
                raise Problem("ReaderProviderChanged", 403, "조회 중 provider가 변경되었습니다.")
            return ExecutionObjectService(service.uow).read(token, lease_id, attempt_id)

    class Upstream:
        def get(self, path):
            if service.require(token, lease_id) != generation:
                raise Problem("ReaderProviderChanged", 403, "조회 중 provider가 변경되었습니다.")
            result = service.provider.get(path)
            if service.require(token, lease_id) != generation:
                raise Problem("ReaderProviderChanged", 403, "조회 중 provider가 변경되었습니다.")
            return result

    binding = service.configured(True)
    if binding.get("contract") == "restricted-serving-reader-v1":
        from gpu_platform.adapters.serving_access_reader import RestrictedServingReader

        if object_uid is not None:
            raise Problem(
                "UnsupportedObjectRequest", 400, "중앙 LWS는 제한 목록 조회만 지원합니다."
            )
        service.provider.verify()
        if service.require(token, lease_id) != generation:
            raise Problem("ReaderProviderChanged", 403, "조회 중 provider가 변경되었습니다.")
        result = RestrictedServingReader(binding, Upstream(), Authority()).read(
            token, lease_id, attempt_id, resource
        )
        service.provider.verify()
        if service.require(token, lease_id) != generation:
            raise Problem("ReaderProviderChanged", 403, "조회 중 provider가 변경되었습니다.")
        return result
    return RestrictedObjectReader(
        ObjectBinding(
            **{k: binding[k] for k in ("source_id", "cluster_uid", "namespace", "namespace_uid")}
        ),
        Upstream(),
        Authority(),
    ).read(token, lease_id, attempt_id, resource, object_uid)
