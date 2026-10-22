from gpu_platform.adapters.restricted_objects import ObjectBinding, RestrictedObjectReader
from gpu_platform.domain.models import Problem


def read_cluster_snapshot(service, credential, lease_id, attempt_id, resource):
    generation = service.authorize(credential, lease_id)

    def current():
        if service.authorize(credential, lease_id) != generation:
            raise Problem("ClusterSessionChanged", 403, "조회 도중 세션이 변경되었습니다.")

    class Authority:
        def read(self, token, lease, attempt):
            current()
            return service.objects(token, lease, attempt)

    class Upstream:
        def get(self, path):
            current()
            result = service.provider.get(path)
            current()
            return result

    _, binding = service.configured()
    if binding.get("contract") == "restricted-serving-reader-v1":
        from gpu_platform.adapters.serving_access_reader import TYPES, RestrictedServingReader

        if resource not in TYPES:
            raise Problem(
                "UnsupportedObjectResource", 400, "LWS/StatefulSet/Pod 요약만 지원합니다."
            )
        service.provider.verify()
        current()
        result = RestrictedServingReader(binding, Upstream(), Authority()).read(
            credential, lease_id, attempt_id, resource
        )
        service.provider.verify()
        current()
        return result
    result = RestrictedObjectReader(
        ObjectBinding(
            **{k: binding[k] for k in ("source_id", "cluster_uid", "namespace", "namespace_uid")}
        ),
        Upstream(),
        Authority(),
    ).read(credential, lease_id, attempt_id, resource)
    current()
    return result
