"""Explicit, TLS-verified Kubernetes REST transport; no ambient kubeconfig or exec plugins."""

import hashlib
import json
import os
import re
import ssl
import stat
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Protocol

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.pinned_https import PinnedHTTPSHandler, literal_address
from gpu_platform_agent.strict_json import decode_json


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class KubernetesError(Exception):
    def __init__(self, status):
        self.status = status
        super().__init__(f"Kubernetes API status {status}")


def _decode_json_response(data):
    return decode_json(data, "Kubernetes JSON response")


def read_private_token(path):
    """Read a rotating projected token through one verified descriptor."""
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        if not (
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and info.st_mode & 0o077 == 0
            and 0 < info.st_size <= 16384
        ):
            raise ProtocolError("Kubernetes token must be owner-only regular file")
        value = os.read(fd, 16385)
        if not (0 < len(value) == info.st_size <= 16384):
            raise ProtocolError("Kubernetes token size invalid")
        token = value.decode("utf-8").strip()
        if not token or any(character.isspace() for character in token):
            raise ProtocolError("Kubernetes token invalid")
        return token
    finally:
        os.close(fd)


class KubernetesAPI(Protocol):
    def request(self, method: str, path: str, body=None, *, patch=False): ...


class TLSConfig(Protocol):
    def __getitem__(self, key): ...


class CpuConfig:
    def __init__(self, values):
        required = {
            "server",
            "ca_file",
            "ca_sha256",
            "token_file",
            "cluster_uid",
            "namespace",
            "namespace_uid",
            "node_name",
            "node_uid",
            "image",
        }
        if set(values) - {"gpu_smoke_hold_seconds"} != required:
            raise ProtocolError("CPU configuration fields mismatch")
        hold = values.get("gpu_smoke_hold_seconds", 0)
        if type(hold) is not int or hold not in {0, 20}:
            raise ProtocolError("GPU smoke hold must be 0 or 20 seconds")
        self.values = values
        parsed = urllib.parse.urlsplit(values["server"])
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or ".." in parsed.path
        ):
            raise ProtocolError("explicit HTTPS Kubernetes endpoint required")
        for key in ("namespace", "node_name"):
            if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,251}", values[key]):
                raise ProtocolError("invalid Kubernetes name")
        if not values["namespace"].startswith("gpu-platform-dev-p-"):
            raise ProtocolError("dedicated development namespace required")
        if not re.fullmatch(r"[a-zA-Z0-9./:_-]+@sha256:[a-f0-9]{64}", values["image"]):
            raise ProtocolError("immutable image digest required")
        for key in ("cluster_uid", "namespace_uid", "node_uid"):
            from uuid import UUID

            UUID(values[key])

    def __getitem__(self, key):
        return self.values[key]


class KubernetesHTTPS:
    def __init__(self, config: TLSConfig):
        self.config = config
        try:
            connect_address = config["connect_address"]
        except KeyError:
            connect_address = None
        if connect_address is not None:
            literal_address(connect_address)
            if urllib.parse.urlsplit(config["server"]).scheme != "https":
                raise ProtocolError("pinned Kubernetes HTTPS required")
        ca = Path(config["ca_file"])
        raw = ca.read_bytes()
        if hashlib.sha256(raw).hexdigest() != config["ca_sha256"]:
            raise ProtocolError("CA bundle mismatch")
        # Use the SAME bytes that matched the pin, not a second path open.
        context = ssl.create_default_context(cadata=raw.decode("ascii"))
        self.http = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            NoRedirect(),
            PinnedHTTPSHandler(context, connect_address)
            if connect_address is not None
            else urllib.request.HTTPSHandler(context=context),
        )

    def logs(self, namespace, pod, container="main"):
        if (
            namespace != self.config["namespace"]
            or not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", pod)
            or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", container)
        ):
            raise ProtocolError("invalid scoped log request")
        return self._request(
            "GET",
            f"/api/v1/namespaces/{namespace}/pods/{pod}/log?container={container}&limitBytes=262144",
            text=True,
        )

    def request(self, method, path, body=None, *, patch=False):
        return self._request(method, path, body, patch=patch)

    def put_status(self, path, body):
        if not path.endswith("/status"):
            raise ProtocolError("status subresource required")
        return self._request_with_status("PUT", path, body)

    def delete_with_status(self, path, body):
        """Return the actual DELETE status with its bounded JSON Status body.

        Callers that durably journal a mutating request must not reconstruct an
        HTTP status from a decoded response body.  A 204 response is the sole
        successful empty-body form supported here.
        """
        status, value = self._request_with_status("DELETE", path, body)
        if not isinstance(status, int):
            raise ProtocolError("Kubernetes response status unavailable")
        return status, value

    def _request(self, method, path, body=None, *, patch=False, text=False):
        _, value = self._request_with_status(method, path, body, patch=patch, text=text)
        return value

    def _request_with_status(self, method, path, body=None, *, patch=False, text=False):
        if not path.startswith(("/api/", "/apis/")) or ".." in path:
            raise ProtocolError("invalid API path")
        token = read_private_token(self.config["token_file"])
        req = urllib.request.Request(
            self.config["server"].rstrip("/") + path,
            method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={
                "Authorization": "Bearer " + token,
                "Content-Type": "application/json-patch+json" if patch else "application/json",
            },
        )
        try:
            with self.http.open(req, timeout=5) as response:
                status = getattr(response, "status", None)
                limit = 262144 if text else 4 * 1024 * 1024
                data = response.read(limit + 1)
                if len(data) > limit or (text and len(data) == limit):
                    raise ProtocolError("Kubernetes response exceeds limit")
                if text:
                    value = data.decode("utf-8")
                elif status == 204 and not data:
                    value = None
                else:
                    value = _decode_json_response(data)
                return status, value
        except urllib.error.HTTPError as error:
            raise KubernetesError(error.code) from None
