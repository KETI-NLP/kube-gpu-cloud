"""Explicit development reader transport; no kubeconfig, ambient proxy, or user URL."""

import asyncio
import hashlib
import ipaddress
import json
import os
import re
import ssl
import stat
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

import httpx

from gpu_platform.adapters.restricted_objects import ObjectBinding
from gpu_platform.domain.models import Problem

MAX_BYTES = 2 * 1024 * 1024
REQUEST_SECONDS = 5
VERIFY_SECONDS = 30
SSR = "/apis/authentication.k8s.io/v1/selfsubjectreviews"
SSAR = "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews"


def fixed_server(value):
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username
        or url.password
        or url.path
        or url.query
        or url.fragment
        or "%" in url.hostname
    ):
        raise ValueError("fixed HTTPS origin required")
    address = ipaddress.ip_address(url.hostname)
    host = f"[{address}]" if address.version == 6 else str(address)
    if url.port == 0:
        raise ValueError("invalid HTTPS port")
    return f"https://{host}:{url.port or 443}"


def private_read(path, limit, private=True, *, pinned_public=False):
    fd = os.open(Path(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid
            not in ({0, os.getuid()} if pinned_public and not private else {os.getuid()})
            or (private and info.st_mode & 0o077)
            or (pinned_public and info.st_mode & 0o022)
            or info.st_size > limit
        ):
            raise ValueError("invalid provider file")
        raw = os.read(fd, limit + 1)
        if len(raw) > limit:
            raise ValueError("provider file too large")
        return raw
    finally:
        os.close(fd)


@dataclass(frozen=True)
class ProviderConfig:
    id: UUID
    epoch: UUID
    agent_id: UUID
    binding: ObjectBinding
    server: str
    ca_sha256: str
    service_account_uid: UUID
    ca_file: str = field(repr=False)
    token_file: str = field(repr=False)
    contract: str = "restricted-reader-v1"

    @classmethod
    def load(cls, data):
        if set(data) - {"contract"} != {
            "id",
            "epoch",
            "agent_id",
            "source_id",
            "cluster_uid",
            "namespace",
            "namespace_uid",
            "server",
            "ca_sha256",
            "service_account_uid",
            "ca_file",
            "token_file",
        }:
            raise ValueError("invalid reader provider configuration")
        contract = data.get("contract", "restricted-reader-v1")
        if contract not in {"restricted-reader-v1", "restricted-watch-v2", "restricted-log-v1"}:
            raise ValueError("invalid reader contract")
        server = fixed_server(data["server"])
        binding = ObjectBinding(
            **{k: data[k] for k in ("source_id", "cluster_uid", "namespace", "namespace_uid")}
        )
        for key in ("source_id", "cluster_uid", "namespace_uid"):
            if str(UUID(getattr(binding, key))) != getattr(binding, key):
                raise ValueError("canonical UID required")
        if not binding.namespace.startswith("gpu-platform-dev-p-"):
            raise ValueError("dedicated development namespace required")
        if not re.fullmatch(r"[a-f0-9]{64}", data["ca_sha256"]):
            raise ValueError("invalid CA fingerprint")
        return cls(
            UUID(data["id"]),
            UUID(data["epoch"]),
            UUID(data["agent_id"]),
            binding,
            server,
            data["ca_sha256"],
            UUID(data["service_account_uid"]),
            data["ca_file"],
            data["token_file"],
            contract,
        )


def permissions(namespace, contract="restricted-reader-v1"):
    checks = []
    for name in ("kube-system", namespace):
        checks.append(({"group": "", "resource": "namespaces", "verb": "get", "name": name}, True))
    for resource, group in (("pods", ""), ("jobs", "batch")):
        for verb in ("get", "list"):
            checks.append(
                ({"group": group, "resource": resource, "verb": verb, "namespace": namespace}, True)
            )
    for group, resource, verb, subresource in (
        ("", "secrets", "get", None),
        ("", "secrets", "list", None),
        ("", "configmaps", "get", None),
        ("", "pods", "create", None),
        ("", "pods", "create", "exec"),
        ("batch", "jobs", "create", None),
        ("batch", "jobs", "delete", None),
        ("rbac.authorization.k8s.io", "rolebindings", "create", None),
        ("rbac.authorization.k8s.io", "roles", "create", None),
        ("", "serviceaccounts", "create", "token"),
    ):
        attrs = {"group": group, "resource": resource, "verb": verb, "namespace": namespace}
        if subresource:
            attrs["subresource"] = subresource
        checks.append((attrs, False))
    checks += [
        ({"group": "", "resource": "namespaces", "verb": "list"}, False),
        ({"group": "", "resource": "nodes", "verb": "list"}, False),
        ({"group": "", "resource": "pods", "verb": "list", "namespace": "default"}, False),
    ]
    if contract == "restricted-watch-v2":
        checks += [
            ({"group": group, "resource": resource, "verb": "watch", "namespace": namespace}, True)
            for resource, group in (("pods", ""), ("jobs", "batch"))
        ]
        checks += [
            ({"group": "", "resource": "pods", "verb": "watch", "namespace": "default"}, False),
            (
                {
                    "group": "",
                    "resource": "pods",
                    "subresource": "log",
                    "verb": "get",
                    "namespace": namespace,
                },
                False,
            ),
        ]
    if contract == "restricted-log-v1":
        checks = [
            (attrs, False if attrs.get("resource") == "jobs" else allowed)
            for attrs, allowed in checks
        ]
        checks += [
            (
                {
                    "group": "",
                    "resource": "pods",
                    "subresource": "log",
                    "verb": "get",
                    "namespace": namespace,
                },
                True,
            ),
            (
                {
                    "group": "",
                    "resource": "pods",
                    "subresource": "log",
                    "verb": "get",
                    "namespace": "default",
                },
                False,
            ),
            *[
                (
                    {"group": group, "resource": resource, "verb": "watch", "namespace": namespace},
                    False,
                )
                for resource, group in (("pods", ""), ("jobs", "batch"))
            ],
        ]
    return checks


class KubernetesObjectProvider:
    def __init__(self, config: ProviderConfig):
        self.config = config
        self._ca, self._token = self.files()
        self._token_hash = hashlib.sha256(self._token).hexdigest()
        self._context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        self._context.minimum_version = ssl.TLSVersion.TLSv1_2
        self._context.load_verify_locations(cadata=self._ca.decode("ascii"))
        self._context.set_alpn_protocols(["http/1.1"])
        ns = config.binding.namespace
        self.paths = frozenset(
            (
                "/api/v1/namespaces/kube-system",
                f"/api/v1/namespaces/{ns}",
                f"/api/v1/namespaces/{ns}/pods?limit=1000",
                f"/apis/batch/v1/namespaces/{ns}/jobs?limit=1000",
            )
        )

    def files(self):
        ca = private_read(self.config.ca_file, 65536, False)
        token = private_read(self.config.token_file, 16384).strip()
        if hashlib.sha256(ca).hexdigest() != self.config.ca_sha256 or not re.fullmatch(
            rb"[A-Za-z0-9._~\-]+", token
        ):
            raise ValueError("provider CA/credential mismatch")
        return ca, token

    def current(self):
        try:
            ca, token = self.files()
            if ca != self._ca or token != self._token:
                raise ValueError("provider files changed")
        except (OSError, ValueError):
            raise Problem(
                "ProviderConfigurationChanged", 503, "provider 설정을 다시 검증해야 합니다."
            ) from None

    def descriptor(self):
        body = {
            **asdict(self.config.binding),
            "id": str(self.config.id),
            "epoch": str(self.config.epoch),
            "agent_id": str(self.config.agent_id),
            "server": self.config.server,
            "ca_sha256": self.config.ca_sha256,
            "service_account_uid": str(self.config.service_account_uid),
            "service_account_name": self.account_name,
            "token_sha256": self._token_hash,
            "contract": self.config.contract,
        }
        body["config_hash"] = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return body

    async def exchange(self, method, path, body=None):
        allowed = method == "GET" and path in self.paths and body is None
        if method == "POST" and path == SSR:
            allowed = body == {
                "apiVersion": "authentication.k8s.io/v1",
                "kind": "SelfSubjectReview",
            }
        elif method == "POST" and path == SSAR:
            allowed = any(
                body
                == {
                    "apiVersion": "authorization.k8s.io/v1",
                    "kind": "SelfSubjectAccessReview",
                    "spec": {"resourceAttributes": attrs},
                }
                for attrs, _ in self.permission_checks()
            )
        if not allowed:
            raise Problem(
                "UnsupportedProviderPath", 400, "고정된 조회/자기 권한 검증만 허용됩니다."
            )
        try:
            async with asyncio.timeout(REQUEST_SECONDS):
                async with httpx.AsyncClient(
                    verify=self._context,
                    trust_env=False,
                    follow_redirects=False,
                    timeout=REQUEST_SECONDS,
                ) as client:
                    async with client.stream(
                        method,
                        self.config.server + path,
                        json=body,
                        headers={
                            "Authorization": "Bearer " + self._token.decode("ascii"),
                            "Accept": "application/json",
                            "Accept-Encoding": "identity",
                        },
                    ) as r:
                        if r.status_code not in (200, 201):
                            raise ValueError("unexpected upstream status")
                        if (
                            r.headers.get("content-type", "").split(";")[0].strip().lower()
                            != "application/json"
                            or r.headers.get("content-encoding", "identity").lower() != "identity"
                        ):
                            raise ValueError("unexpected upstream representation")
                        length = r.headers.get("content-length")
                        if length is not None and (
                            not length.isdecimal() or int(length) > MAX_BYTES
                        ):
                            raise ValueError("upstream response too large")
                        raw = bytearray()
                        async for chunk in r.aiter_raw():
                            raw.extend(chunk)
                            if len(raw) > MAX_BYTES:
                                raise ValueError("upstream response too large")
                        result = json.loads(raw)
                        if not isinstance(result, dict):
                            raise ValueError("object required")
                        return result
        except (httpx.HTTPError, TimeoutError, ValueError, RecursionError):
            raise Problem(
                "ProviderUpstreamUnavailable", 503, "provider 응답을 검증하지 못했습니다."
            ) from None

    def get(self, path):
        if path not in self.paths:
            raise Problem("UnsupportedProviderPath", 400, "허용된 고정 조회 경로가 아닙니다.")
        self.current()
        result = asyncio.run(self.exchange("GET", path))
        self.current()
        return result

    async def verify_async(self):
        async with asyncio.timeout(VERIFY_SECONDS):
            who = await self.exchange(
                "POST", SSR, {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"}
            )
            user = who.get("status", {}).get("userInfo", {})
            ns = self.config.binding.namespace
            if (
                user.get("username") != f"system:serviceaccount:{ns}:{self.account_name}"
                or user.get("uid") != str(self.config.service_account_uid)
                or sorted(user.get("groups", []))
                != sorted(
                    [
                        "system:authenticated",
                        "system:serviceaccounts",
                        f"system:serviceaccounts:{ns}",
                    ]
                )
            ):
                raise ValueError("dedicated reader identity required")
            for name, uid in (
                ("kube-system", self.config.binding.cluster_uid),
                (ns, self.config.binding.namespace_uid),
            ):
                meta = (await self.exchange("GET", "/api/v1/namespaces/" + name)).get(
                    "metadata", {}
                )
                if meta.get("uid") != uid or meta.get("deletionTimestamp"):
                    raise ValueError("namespace identity mismatch")
            for attrs, allowed in self.permission_checks():
                status = (
                    await self.exchange(
                        "POST",
                        SSAR,
                        {
                            "apiVersion": "authorization.k8s.io/v1",
                            "kind": "SelfSubjectAccessReview",
                            "spec": {"resourceAttributes": attrs},
                        },
                    )
                ).get("status", {})
                if (
                    status.get("allowed") is not allowed
                    or status.get("evaluationError")
                    or (allowed and status.get("denied", False) is not False)
                ):
                    raise ValueError("reader permission mismatch")
            return {
                "identity": "Matched",
                "scope": "Matched",
                "permission_checks": len(self.permission_checks()),
                "permission_contract": self.config.contract,
                "actual_negative_requests": False,
            }

    def verify(self):
        self.current()
        try:
            proof = asyncio.run(self.verify_async())
            self.current()
            return proof
        except (ValueError, TypeError, AttributeError, TimeoutError):
            raise Problem(
                "ProviderVerificationFailed", 503, "전용 신원/범위/권한 검증에 실패했습니다."
            ) from None

    @property
    def account_name(self):
        return {
            "restricted-reader-v1": "access-reader",
            "restricted-watch-v2": "access-watcher",
            "restricted-log-v1": "access-logger",
        }[self.config.contract]

    def permission_checks(self):
        return permissions(self.config.binding.namespace, self.config.contract)


def load_reader_provider(values):
    if values.get("contract") == "restricted-serving-reader-v1":
        from gpu_platform.adapters.serving_access_provider import ServingObjectProvider

        return ServingObjectProvider.load(values)
    return KubernetesObjectProvider(ProviderConfig.load(values))
