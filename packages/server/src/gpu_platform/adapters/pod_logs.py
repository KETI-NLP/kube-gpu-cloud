"""Quarantined bytes from one recorded Pod UID and fixed runtime container."""

import re

import httpx

from gpu_platform.adapters.restricted_objects import ObjectBinding, RestrictedObjectReader
from gpu_platform.application.log_access import LogAccess
from gpu_platform.domain.models import Problem

MAX_LOG_BYTES = 262144


async def log_chunks(provider, name, container, follow, tail):
    if (
        provider.config.contract != "restricted-log-v1"
        or not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", name)
        or container not in {"cpu", "gpu", "workload"}
        or type(follow) is not bool
        or type(tail) is not int
        or not 1 <= tail <= 1000
    ):
        raise Problem("InvalidLogTarget", 400, "고정 로그 대상이 필요합니다.")
    path = f"/api/v1/namespaces/{provider.config.binding.namespace}/pods/{name}/log"
    try:
        async with httpx.AsyncClient(
            verify=provider._context,
            trust_env=False,
            follow_redirects=False,
            timeout=httpx.Timeout(32, connect=2, write=2, pool=2),
        ) as client:
            async with client.stream(
                "GET",
                provider.config.server + path,
                params={
                    "container": container,
                    "follow": str(follow).lower(),
                    "tailLines": tail,
                    "limitBytes": MAX_LOG_BYTES + 1,
                    "previous": "false",
                    "insecureSkipTLSVerifyBackend": "false",
                },
                headers={
                    "Authorization": "Bearer " + provider._token.decode("ascii"),
                    # API machinery negotiates a serializer before the plaintext log stream.
                    "Accept": "*/*",
                    "Accept-Encoding": "identity",
                },
            ) as response:
                if (
                    response.status_code != 200
                    or response.headers.get("content-encoding", "identity").lower() != "identity"
                    or response.headers.get("content-type", "").split(";")[0].strip().lower()
                    != "text/plain"
                ):
                    raise ValueError("invalid log response")
                total = 0
                async for chunk in response.aiter_raw():
                    total += len(chunk)
                    if total > MAX_LOG_BYTES:
                        raise Problem("LogByteLimit", 413, "로그 byte 한도를 초과했습니다.")
                    # No aiter_raw(chunk_size=...) buffering: even short live lines reach the guard.
                    for offset in range(0, len(chunk), 2048):
                        yield chunk[offset : offset + 2048]
    except (httpx.HTTPError, TimeoutError, ValueError):
        raise Problem("LogUpstreamUnavailable", 503, "로그 응답을 확인하지 못했습니다.") from None


class PodLogs:
    def __init__(self, manager, provider, gateway, credential, lease_id, attempt_id, pod_uid):
        self.access = LogAccess(manager, provider, credential, lease_id, attempt_id, pod_uid)
        self.provider, self.gateway = provider, gateway
        self.pod_uid = str(pod_uid)
        self.baseline = self.access.authority()
        binding = provider.descriptor()
        self.reader = RestrictedObjectReader(
            ObjectBinding(
                **{
                    k: binding[k]
                    for k in ("source_id", "cluster_uid", "namespace", "namespace_uid")
                }
            ),
            provider,
            None,
        )
        self.name, self.container_id = self.target()

    def authority(self):
        self.gateway.current()
        if self.access.authority() != self.baseline:
            raise Problem("LogAuthorityChanged", 403, "로그 권한/대상이 변경되었습니다.")

    def target(self):
        self.authority()
        self.reader.scope()
        ns = self.reader.binding.namespace
        page = self.reader.get(f"/api/v1/namespaces/{ns}/pods?limit=1000")
        selected = self.reader.select(page, "pods", {self.pod_uid: self.baseline["pod"]})
        if len(selected) != 1:
            raise Problem("NotFound", 404, "기록된 Pod UID를 관측하지 못했습니다.")
        pod = next(p for p in page["items"] if p["metadata"]["uid"] == self.pod_uid)
        spec, status = pod.get("spec", {}), pod.get("status", {})
        if not isinstance(spec, dict):
            raise self.reader.invalid()
        container = self.baseline["container"]
        containers, states = spec.get("containers"), status.get("containerStatuses")
        if (
            spec.get("restartPolicy") != "Never"
            or not isinstance(containers, list)
            or len(containers) != 1
            or not isinstance(containers[0], dict)
            or containers[0].get("name") != container
            or not isinstance(states, list)
        ):
            raise Problem("LogContainerMismatch", 409, "고정 실행 container만 허용됩니다.")
        matches = [s for s in states if isinstance(s, dict) and s.get("name") == container]
        if (
            len(matches) != 1
            or type(matches[0].get("restartCount")) is not int
            or matches[0]["restartCount"] != 0
            or not isinstance(matches[0].get("containerID"), str)
            or not 1 <= len(matches[0]["containerID"]) <= 512
        ):
            raise Problem(
                "LogContainerUnavailable", 409, "재시작 없는 container 신원이 필요합니다."
            )
        self.reader.scope()
        self.authority()
        return selected[0]["metadata"]["name"], matches[0]["containerID"]

    def check(self):
        if self.target() != (self.name, self.container_id):
            raise Problem("LogContainerChanged", 409, "로그 container 신원이 변경되었습니다.")

    def audit(self, options):
        self.check()
        if self.access.authority(audit=options) != self.baseline:
            raise Problem("LogAuthorityChanged", 403, "로그 권한이 변경되었습니다.")

    def chunks(self, follow, tail):
        return log_chunks(self.provider, self.name, self.baseline["container"], follow, tail)
