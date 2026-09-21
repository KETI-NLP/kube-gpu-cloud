"""Private fixed-origin Kubernetes transport for the provisioning worker only."""

from uuid import UUID

from gpu_platform.adapters.lws_runtime import LwsHTTPS
from gpu_platform.domain.models import Problem


class KubernetesServingScopeProvisioner:
    def __init__(self, api, cluster_uid):
        self.api, self.cluster_uid = api, UUID(str(cluster_uid))

    @classmethod
    def load(cls, values):
        if (
            set(values)
            != {
                "contract",
                "server",
                "ca_file",
                "ca_sha256",
                "token_file",
                "cluster_uid",
            }
            or values["contract"] != "serving-scope-provisioner-v1"
        ):
            raise ValueError("invalid serving scope provisioner configuration")
        return cls(
            LwsHTTPS(
                values["server"],
                values["ca_file"],
                values["ca_sha256"],
                values["token_file"],
            ),
            values["cluster_uid"],
        )

    def close(self):
        self.api.close()

    def assert_cluster(self, scope):
        if str(scope["cluster_uid"]) != str(self.cluster_uid):
            raise Problem(
                "ServingScopeClusterMismatch", 409, "provisioner cluster 범위가 다릅니다."
            )
        status, value = self.api.request("GET", "/api/v1/namespaces/kube-system")
        if (
            status != 200
            or value.get("metadata", {}).get("uid") != str(self.cluster_uid)
            or value.get("metadata", {}).get("deletionTimestamp")
        ):
            raise Problem(
                "ServingScopeClusterUnavailable",
                503,
                "provisioner cluster 신원을 확인할 수 없습니다.",
            )

    def get(self, path):
        return self.api.request("GET", path)

    def post(self, path, body):
        return self.api.request("POST", path, body)

    def delete(self, path, uid):
        return self.api.request(
            "DELETE",
            path,
            {
                "apiVersion": "v1",
                "kind": "DeleteOptions",
                "preconditions": {"uid": str(uid)},
            },
        )
