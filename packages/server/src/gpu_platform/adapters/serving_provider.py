"""Explicit operational witness composition. Does not implement the remote model observer."""

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

from gpu_platform_evidence import digest

from gpu_platform.adapters.lws_runtime import SCOPE
from gpu_platform.adapters.object_provider import SSAR, SSR, private_read
from gpu_platform.adapters.serving_catalog import object_json
from gpu_platform.adapters.serving_graph import ServingGraphReader
from gpu_platform.adapters.serving_provider_https import PinnedWitnessHTTPS
from gpu_platform.adapters.serving_reader_policy import ACCOUNT, paths, permissions
from gpu_platform.adapters.serving_witness import FileWitnessAuthority, IndependentServingWitness
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_acceptance import EngineConfiguration
from gpu_platform.domain.serving_provider import ServingProviderConfiguration, WitnessChallenge

SSR_BODY = {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"}
OBSERVER_PATH = "/v1/serving-witness"


def review_body(attrs):
    return {
        "apiVersion": "authorization.k8s.io/v1",
        "kind": "SelfSubjectAccessReview",
        "spec": {"resourceAttributes": attrs},
    }


class ServingWitnessProvider:
    def __init__(self, config_file):
        self.path = Path(config_file)
        if not self.path.is_absolute():
            raise ValueError("absolute provider configuration required")
        self.raw = private_read(self.path, 32768)
        self.config = c = ServingProviderConfiguration.model_validate(object_json(self.raw))
        self.authority = FileWitnessAuthority(c.authority_file)
        self._lock = Lock()
        self._invalidated = False
        self._paths = paths(c)
        self._permissions = permissions(c)
        self.reader = PinnedWitnessHTTPS(c.reader, self.reader_permit, 2**20)
        self.observer = PinnedWitnessHTTPS(c.observer, self.observer_permit, 16384)
        self.witness = IndependentServingWitness(
            ServingGraphReader(self), self.attest, self.authority
        )
        self.current()

    def reader_permit(self, method, path, body):
        return (
            (method == "GET" and path in self._paths and body is None)
            or (method == "POST" and path == SSR and body == SSR_BODY)
            or (
                method == "POST"
                and path == SSAR
                and any(body == review_body(a) for a, _ in self._permissions)
            )
        )

    def observer_permit(self, method, path, body):
        if method != "POST" or path != OBSERVER_PATH:
            return False
        challenge = WitnessChallenge.model_validate(body)
        return challenge.configuration_sha256 == self.config.configuration_sha256

    def current(self):
        with self._lock:
            try:
                if self._invalidated or private_read(self.path, 32768) != self.raw:
                    raise ValueError("provider changed or closed")
                self.reader.current()
                self.observer.current()
                authority = self.authority()
                if (
                    authority["profile_id"] != str(self.config.profile_id)
                    or authority["configuration_sha256"] != self.config.configuration_sha256
                ):
                    raise ValueError("authority binding mismatch")
            except Exception:
                self._invalidated = True
                raise Problem(
                    "ServingProviderChanged", 503, "provider 설정·관측 권한의 재검토가 필요합니다."
                ) from None

    def close(self):
        with self._lock:
            self._invalidated = True

    def get(self, path):
        self.current()
        result = asyncio.run(self.reader.exchange("GET", path))
        self.current()
        return result

    def attest(self, challenge):
        self.current()
        result = asyncio.run(self.observer.exchange("POST", OBSERVER_PATH, challenge))
        self.current()
        return result

    async def verify_async(self):
        async with asyncio.timeout(10):
            c = self.config
            who = await self.reader.exchange("POST", SSR, SSR_BODY)
            user = who.get("status", {}).get("userInfo", {})
            if (
                user.get("username") != f"system:serviceaccount:{c.namespace}:{ACCOUNT}"
                or user.get("uid") != str(c.service_account_uid)
                or sorted(user.get("groups", []))
                != sorted(
                    [
                        "system:authenticated",
                        "system:serviceaccounts",
                        "system:serviceaccounts:" + c.namespace,
                    ]
                )
            ):
                raise ValueError("dedicated reader identity required")
            limit = asyncio.Semaphore(4)

            async def permission(attrs, allowed):
                async with limit:
                    status = (await self.reader.exchange("POST", SSAR, review_body(attrs))).get(
                        "status", {}
                    )
                    if (
                        status.get("allowed") is not allowed
                        or status.get("evaluationError")
                        or (allowed and status.get("denied", False) is not False)
                    ):
                        raise ValueError("reader permission mismatch")

            await asyncio.gather(
                *(permission(attrs, allowed) for attrs, allowed in self._permissions)
            )
            targets = [
                ("/api/v1/namespaces/kube-system", str(c.cluster_uid), "kube-system"),
                ("/api/v1/namespaces/" + c.namespace, str(c.namespace_uid), c.namespace),
                *[("/api/v1/nodes/" + n.name, str(n.uid), n.name) for n in c.nodes],
            ]
            for path, uid, name in targets:
                obj = await self.reader.exchange("GET", path)
                meta = obj.get("metadata", {})
                if (
                    meta.get("uid") != uid
                    or meta.get("name") != name
                    or meta.get("deletionTimestamp")
                ):
                    raise ValueError("reader scope changed")
                if path == "/api/v1/namespaces/" + c.namespace and meta.get("annotations", {}).get(
                    SCOPE
                ) != str(c.scope_id):
                    raise ValueError("reader namespace ownership changed")

    def verify(self):
        try:
            self.current()
            asyncio.run(self.verify_async())
            self.current()
            return {
                "status": "ReaderIdentityAndPermissionChecksMatched",
                "permission_checks": len(self._permissions),
                "actual_negative_requests": False,
                "runtime_measurement_verified": False,
                "launch_authority": False,
            }
        except Exception:
            raise Problem(
                "ServingReaderUnverified", 503, "전용 reader 신원·범위·권한을 확인할 수 없습니다."
            ) from None

    def __call__(self, configuration, group):
        try:
            c = EngineConfiguration.model_validate(configuration)
            p, b = self.config, group["binding"]
            if (
                c.profile_id != p.profile_id
                or digest(c.model_dump(mode="json")) != p.configuration_sha256
                or str(group["id"]) != str(p.group_id)
                or c.group_id != p.group_id
                or str(group["lws_uid"]) != str(p.lws_uid)
                or c.lws_uid != p.lws_uid
                or b["cluster_uid"] != str(p.cluster_uid)
                or c.cluster_uid != p.cluster_uid
                or b["namespace"] != p.namespace
                or b["namespace_uid"] != str(p.namespace_uid)
                or c.namespace_uid != p.namespace_uid
                or b["scope_id"] != str(p.scope_id)
                or [(r["node_name"], r["node_uid"]) for r in b["ranks"]]
                != [(n.name, str(n.uid)) for n in p.nodes]
                or set(c.node_uids) != {n.uid for n in p.nodes}
                or c.server in {p.reader.server, p.observer.server}
                or c.credential_sha256 in {p.reader.credential_sha256, p.observer.credential_sha256}
            ):
                raise ValueError("independent provider/engine scope mismatch")
            self.verify()
            result = self.witness(c, group)
            self.verify()
            observed = datetime.fromisoformat(result["observed_at"])
            if (
                not 0 <= (datetime.now(UTC) - observed).total_seconds() <= 5
                or datetime.now(UTC) >= group["deadline"]
            ):
                raise ValueError("observation expired during permission review")
            return result
        except Exception:
            raise Problem(
                "ServingEngineUnverified",
                503,
                "독립 provider와 현재 두 rank의 측정을 확인할 수 없습니다.",
            ) from None
