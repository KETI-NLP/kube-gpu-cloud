"""Pinned leader HTTPS, no forwarded caller or Kubernetes credentials, no model assertion."""

import hashlib
import json
import ssl
import time
from datetime import UTC, datetime
from ipaddress import ip_address
from urllib.parse import urlsplit
from uuid import UUID

import httpx
from gpu_platform_contracts.user_invocations import bounded_json

from gpu_platform.adapters.lws import observe
from gpu_platform.adapters.lws_runtime import (
    LwsRuntime,
    manifest,
    projected,
    projected_lws,
    projected_resources,
)
from gpu_platform.adapters.object_provider import private_read
from gpu_platform.adapters.serving_graph import ServingGraphReader, metadata
from gpu_platform.domain.serving_backends import EngineHTTPStatusError
from gpu_platform.domain.serving_execution import group_name


class UserLeaderWitness:
    def __init__(self, api):
        self.runtime = LwsRuntime(api)

    def __call__(self, group):
        first = self.snapshot(group)
        current = self.snapshot(group)
        if any(current[k] != first[k] for k in first if k != "observed_at"):
            raise ValueError("graph changed during read")
        return current

    def snapshot(self, group):
        self.runtime.scope(group, launch=True)
        if "user_gateway" in group["binding"]:
            from gpu_platform.adapters.serving_gateway_network import check_gateway

            check_gateway(self.runtime.get, group)
        reader = ServingGraphReader(self.runtime)
        ns = group["binding"]["namespace"]
        lws = reader.get(self.runtime.path(group) + "/" + group_name(group["id"]))
        metadata(lws, "leaderworkerset.x-k8s.io/v1", "LeaderWorkerSet", ns)
        self.runtime.owned(group, lws)
        if not projected_lws(manifest(group), lws):
            raise ValueError("LWS specification changed")
        sets = reader.listing(
            "/apis/apps/v1/namespaces/" + ns + "/statefulsets", "apps/v1", "StatefulSet"
        )
        pods = reader.listing("/api/v1/namespaces/" + ns + "/pods", "v1", "Pod")
        objects = [lws, *sets, *pods]
        if len({o["metadata"]["uid"] for o in objects}) != len(objects):
            raise ValueError("duplicate graph UID")
        for items, api, kind in ((sets, "apps/v1", "StatefulSet"), (pods, "v1", "Pod")):
            for obj in items:
                metadata(obj, api, kind, ns)
        result = observe(lws, str(group["lws_uid"]), sets, pods)
        if result["state"] != "GroupReady":
            raise ValueError("two ready ranks required")
        selected = [p for p in pods if p["metadata"]["uid"] in result["pod_uids"]]
        if len(selected) != 2 or len({p["metadata"]["uid"] for p in selected}) != 2:
            raise ValueError("complete current graph required")
        ranks = {}
        for p in selected:
            rank = int(p["metadata"]["labels"]["leaderworkerset.sigs.k8s.io/worker-index"])
            if (
                rank not in (0, 1)
                or rank in ranks
                or p["spec"]["nodeName"] != group["binding"]["ranks"][rank]["node_name"]
            ):
                raise ValueError("rank identity changed")
            pod = p["spec"]
            statuses = p["status"]["containerStatuses"]
            if (
                len(pod["containers"]) != 1
                or len(statuses) != 1
                or pod.get("initContainers")
                or pod.get("ephemeralContainers")
            ):
                raise ValueError("single user engine required")
            expected = manifest(group)["spec"]["leaderWorkerTemplate"][
                "leaderTemplate" if rank == 0 else "workerTemplate"
            ]["spec"]
            container = pod["containers"][0]
            expected_container = expected["containers"][0]
            for key in (
                "name",
                "image",
                "command",
                "args",
                "workingDir",
                "resources",
                "securityContext",
                "volumeMounts",
            ):
                compare = projected_resources if key == "resources" else projected
                if not compare(expected_container[key], container.get(key)):
                    raise ValueError("engine manifest changed")
            for key in (
                "serviceAccountName",
                "automountServiceAccountToken",
                "enableServiceLinks",
                "securityContext",
                "volumes",
                "nodeSelector",
            ):
                if not projected(expected[key], pod.get(key)):
                    raise ValueError("pod isolation changed")
            # Core Pod API omits these non-pointer bools when false. Other
            # isolation fields still require explicit equality with the manifest.
            for key in ("hostNetwork", "hostPID", "hostIPC"):
                if not projected(expected[key], pod.get(key, False)):
                    raise ValueError("pod host isolation changed")
            if (
                container.get("envFrom")
                or container.get("volumeDevices")
                or container.get("lifecycle")
            ):
                raise ValueError("unexpected engine injection")
            if container.get("securityContext", {}).get("capabilities", {}).get("add"):
                raise ValueError("added capabilities")
            actual_env = container.get("env", [])
            env = {v["name"]: v for v in actual_env}
            if len(env) != len(actual_env):
                raise ValueError("duplicate environment")
            for value in expected_container["env"]:
                if not projected(value, env.pop(value["name"], None)):
                    raise ValueError("user environment changed")
            for name, value in env.items():
                if (
                    name not in {"LWS_LEADER_ADDRESS", "LWS_WORKER_INDEX", "LWS_GROUP_SIZE"}
                    or set(value) != {"name", "value"}
                    or not isinstance(value["value"], str)
                ):
                    raise ValueError("unexpected environment injection")
                if (
                    name == "LWS_WORKER_INDEX"
                    and value["value"] != str(rank)
                    or name == "LWS_GROUP_SIZE"
                    and value["value"] != "2"
                ):
                    raise ValueError("controller rank environment changed")
            state = statuses[0]
            if (
                state["name"] != "engine"
                or state.get("ready") is not True
                or state.get("restartCount") != 0
                or set(state.get("state", {})) != {"running"}
            ):
                raise ValueError("engine restarted or not ready")
            if p["metadata"].get("deletionTimestamp") or p["status"].get("phase") != "Running":
                raise ValueError("pod terminating")
            ranks[rank] = p
        return {
            "contract": "user-serving-json-witness-v1",
            "group_id": str(group["id"]),
            "lws_uid": str(group["lws_uid"]),
            "pod_uids": [ranks[i]["metadata"]["uid"] for i in (0, 1)],
            "leader_uid": ranks[0]["metadata"]["uid"],
            "leader_ip": str(ip_address(ranks[0]["status"]["podIP"])),
            "observed_at": datetime.now(UTC).isoformat(),
        }


class UserHTTPSBackend:
    def __init__(self, config, prove):
        required = {"profile_id", "group_id", "lws_uid", "server", "path", "ca_file", "ca_sha256"}
        if not required <= config.keys() <= required | {"tls_server_name", "readiness_path"}:
            raise ValueError("fixed user HTTPS configuration required")
        if "readiness_path" in config and config["readiness_path"] != "/health/ready":
            raise ValueError("fixed HTTPS readiness path required")
        self.config = dict(config)
        if "tls_server_name" in config:
            from gpu_platform_contracts.serving_gateway import DNSName
            from pydantic import TypeAdapter

            TypeAdapter(DNSName).validate_python(config["tls_server_name"])
        for key in ("profile_id", "group_id", "lws_uid"):
            UUID(config[key])
        origin = urlsplit(config["server"])
        self.ip = str(ip_address(origin.hostname or ""))
        if (
            origin.scheme != "https"
            or origin.username
            or origin.password
            or origin.path not in ("", "/")
            or origin.query
            or origin.fragment
            or not origin.port
            or not 1024 <= origin.port <= 65535
        ):
            raise ValueError("literal leader IP HTTPS origin and explicit port required")
        path = config["path"]
        import re

        if not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*", path):
            raise ValueError("fixed request path required")
        ca = private_read(config["ca_file"], 65536, private=False)
        if hashlib.sha256(ca).hexdigest() != config["ca_sha256"]:
            raise ValueError("engine CA pin mismatch")
        self.port = origin.port
        self.prove = prove
        self.http = httpx.Client(
            base_url=config["server"].rstrip("/") + "/",
            verify=ssl.create_default_context(cadata=ca.decode("ascii")),
            trust_env=False,
            follow_redirects=False,
            timeout=10,
        )

    def close(self):
        self.http.close()

    def witness(self, group):
        if any(
            str(group[k]) != self.config[c] for k, c in (("id", "group_id"), ("lws_uid", "lws_uid"))
        ):
            raise ValueError("wrong engine group")
        if "user_gateway" in group["binding"]:
            gateway = group["binding"]["user_gateway"]
            if (
                self.config.get("tls_server_name") != gateway["tls_server_name"]
                or self.config["ca_sha256"] != gateway["ca_sha256"]
            ):
                raise ValueError("TLS identity differs from approved gateway binding")
        elif "tls_server_name" in self.config:
            raise ValueError("DNS TLS identity requires an approved gateway binding")
        expected_port = manifest(group)["spec"]["leaderWorkerTemplate"]["leaderTemplate"]["spec"][
            "containers"
        ][0]["readinessProbe"]["tcpSocket"]["port"]
        value = self.prove(group)
        if value["leader_ip"] != self.ip or self.port != expected_port:
            raise ValueError("endpoint is not the current leader")
        return value

    def invocation_witness(self, group):
        observed = self.witness(group)
        if "readiness_path" in self.config:
            request = self.http.build_request(
                "GET",
                self.config["readiness_path"],
                timeout=3,
                extensions={"sni_hostname": self.config["tls_server_name"]}
                if "tls_server_name" in self.config
                else {},
            )
            request.headers.pop("cookie", None)
            response = self.http.send(request, stream=True)
            try:
                if response.status_code != 200:
                    raise ValueError("engine not ready to accept an invocation")
            finally:
                response.close()
        return observed

    def complete(self, group, request_id, payload, deadline, expected):
        current = self.witness(group)
        if any(
            current[k] != expected[k]
            for k in ("group_id", "lws_uid", "pod_uids", "leader_uid", "leader_ip")
        ):
            raise ValueError("leader changed before send")
        bounded_json(payload, 32768)
        remaining = (deadline - datetime.now(UTC)).total_seconds()
        if not 0 < remaining <= 30 or deadline > group["deadline"]:
            raise ValueError("invocation expired")
        end = time.monotonic() + remaining
        # A previous engine response cannot attach cookies to another caller's request.
        self.http.cookies.clear()
        # No caller token, execution SA token, ambient cookies or user-supplied headers.
        with self.http.stream(
            "POST",
            self.config["path"].lstrip("/"),
            content=json.dumps(
                payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            ).encode(),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Accept-Encoding": "identity",
                "X-Request-Id": str(UUID(request_id)),
            },
            timeout=min(10, remaining),
            extensions={"sni_hostname": self.config["tls_server_name"]}
            if "tls_server_name" in self.config
            else {},
        ) as response:
            if response.status_code != 200:
                raise EngineHTTPStatusError(response.status_code)
            if (
                response.headers.get("Content-Encoding", "identity") != "identity"
                or response.headers.get("Content-Type", "").split(";")[0].strip()
                != "application/json"
            ):
                raise ValueError("bounded successful JSON response required")
            raw = bytearray()
            for part in response.iter_raw():
                if time.monotonic() >= end or len(raw) + len(part) > 65536:
                    raise ValueError("response bound exceeded")
                raw.extend(part)
            if time.monotonic() >= end:
                raise ValueError("response deadline")

            def pairs(values):
                obj = {}
                for key, value in values:
                    if key in obj:
                        raise ValueError("duplicate JSON key")
                    obj[key] = value
                return obj

            return bounded_json(json.loads(raw, object_pairs_hook=pairs), 65536)
