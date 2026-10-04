"""Bounded local CRI reads and authenticated Kubernetes identity snapshots."""

import os
import re
import selectors
import signal
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

from gpu_platform_evidence.node_observation import derive, require, scope, sha

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import KubernetesError, KubernetesHTTPS
from gpu_platform_agent.strict_json import decode_json

LABELS = "io.kubernetes.pod.uid io.kubernetes.pod.name io.kubernetes.pod.namespace io.kubernetes.container.name".split()


def bounded_command(args, *, timeout=8, limit=1048576):
    """No shell, inherited stdin, stderr text, or unbounded communicate buffer."""
    with subprocess.Popen(
        args,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        env={"PATH": "/usr/bin:/bin", "LANG": "C"},
    ) as child:
        data, code = bounded_output(child, timeout=timeout, limit=limit)
        if code:
            raise OSError("Runtime read failed")
        return data


def bounded_output(child, *, timeout, limit):
    """Read an already fixed, session-isolated CLI; always reap its process group.

    The caller owns argv, descriptors and environment. This is transport only,
    not container termination, absence or release evidence.
    """
    assert child.stdout is not None
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(child.stdout, selectors.EVENT_READ)
            data = bytearray()
            deadline = time.monotonic() + timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not selector.select(remaining):
                    raise TimeoutError("Runtime read timed out")
                part = os.read(child.stdout.fileno(), min(65536, limit + 1 - len(data)))
                if not part:
                    break
                data.extend(part)
                if len(data) > limit:
                    raise ValueError("Runtime read exceeds limit")
            code = child.wait(timeout=max(0.01, deadline - time.monotonic()))
            return bytes(data), code
    except subprocess.TimeoutExpired:
        raise TimeoutError("Runtime read timed out") from None
    finally:
        # Descendants could retain a pipe after the CLI exits.
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait()


class CrictlReader:
    def __init__(self, binary, endpoint, *, run=bounded_command):
        require(isinstance(binary, str) and binary.startswith("/") and "\x00" not in binary)
        require(
            isinstance(endpoint, str)
            and re.fullmatch(r"unix:///[a-zA-Z0-9/_.-]+", endpoint) is not None
        )
        require(".." not in endpoint.split("/") and "//" not in endpoint[7:])
        self.args = [binary, "--config=/dev/null", "--runtime-endpoint=" + endpoint, "--timeout=5s"]
        self.run = run

    def version(self):
        lines = self.run([*self.args, "version"]).decode().splitlines()
        require(len(lines) == 4)
        fields = [line.split(":", 1) for line in lines]
        require(all(len(field) == 2 for field in fields))
        raw = dict(fields)
        require(set(raw) == {"Version", "RuntimeName", "RuntimeVersion", "RuntimeApiVersion"})
        raw = {key: value.strip() for key, value in raw.items()}
        return {
            "runtimeName": raw["RuntimeName"],
            "runtimeVersion": raw["RuntimeVersion"],
            "runtimeApiVersion": raw["RuntimeApiVersion"],
        }

    def _containers_with_label(self, label, *, maximum):
        raw = decode_json(
            self.run(
                [
                    *self.args,
                    "ps",
                    "-a",
                    "-o",
                    "json",
                    "--label",
                    label,
                ]
            ),
            "CRI containers JSON",
        )
        items = raw.get("containers", [])
        require(type(items) is list and len(items) <= maximum)
        result = []
        for item in items:
            require(type(item) is dict and type(item.get("labels")) is dict)
            sha(item["id"])
            result.append(
                {k: item[k] for k in ("id", "podSandboxId", "metadata")}
                | {"labels": {k: item["labels"][k] for k in LABELS}}
            )
        return sorted(result, key=lambda item: item["id"])

    def containers(self, binding):
        return self._containers_with_label(
            "io.kubernetes.pod.uid=" + binding["pod_uid"], maximum=16
        )

    def containers_in_namespace(self, namespace):
        """List a bounded namespace CRI view for post-DaemonSet cleanup checks."""
        require(
            isinstance(namespace, str)
            and re.fullmatch(r"[a-z0-9](?:[-a-z0-9.]{0,251}[a-z0-9])?", namespace) is not None
        )
        return self._containers_with_label("io.kubernetes.pod.namespace=" + namespace, maximum=1024)

    def status(self, container_id):
        sha(container_id)
        raw = decode_json(
            self.run([*self.args, "inspect", "--quiet", "-o", "json", container_id]),
            "CRI status JSON",
        )["status"]
        return {
            k: raw[k] for k in ("id", "metadata", "state", "createdAt", "startedAt", "finishedAt")
        } | {"labels": {k: raw["labels"][k] for k in LABELS}}


class NodeConfig:
    """Transport configuration stays outside the signed/public observation binding."""

    def __init__(self, values):
        require(
            set(values) == {"server", "ca_file", "ca_sha256", "token_file", "observer_username"}
        )
        parsed = urlsplit(values["server"])
        require(
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and not any(
                (
                    parsed.username,
                    parsed.password,
                    parsed.query,
                    parsed.fragment,
                    ".." in parsed.path,
                )
            )
        )
        sha(values["ca_sha256"])
        require(
            re.fullmatch(
                r"system:serviceaccount:[a-z0-9.-]+:[a-z0-9.-]+", values["observer_username"]
            )
            is not None
        )
        self.values = values

    def __getitem__(self, key):
        return self.values[key]


class NodeIdentity:
    def __init__(self, api, username):
        self.api, self.username = api, username

    @classmethod
    def connect(cls, config):
        # The transport only needs explicit TLS/token fields; no CpuConfig parsing.
        return cls(KubernetesHTTPS(config), config["observer_username"])

    def kubelet_version(self, binding):
        value = self.api.request("GET", "/api/v1/nodes/" + binding["node_name"])
        require(value["metadata"]["uid"] == binding["node_uid"])
        version = value["status"]["nodeInfo"]["kubeletVersion"]
        require(type(version) is str and 0 < len(version) <= 128)
        return version

    def snapshot(self, binding):
        who = self.api.request(
            "POST",
            "/apis/authentication.k8s.io/v1/selfsubjectreviews",
            {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
        )
        require(who["status"]["userInfo"]["username"] == self.username)
        cluster = self.api.request("GET", "/api/v1/namespaces/kube-system")
        namespace = self.api.request("GET", "/api/v1/namespaces/" + binding["namespace"])
        node = self.api.request("GET", "/api/v1/nodes/" + binding["node_name"])
        require(not any(v["metadata"].get("deletionTimestamp") for v in (cluster, namespace, node)))
        pod = None
        try:
            value = self.api.request(
                "GET", f"/api/v1/namespaces/{binding['namespace']}/pods/{binding['pod_name']}"
            )
        except KubernetesError as error:
            if error.status != 404:
                raise
        else:
            statuses = [
                c
                for c in value.get("status", {}).get("containerStatuses", [])
                if c["name"] == binding["container_name"]
            ]
            require(len(statuses) == 1)
            pod = {
                "uid": value["metadata"]["uid"],
                "node_name": value["spec"]["nodeName"],
                "container_id": statuses[0]["containerID"],
                "restart_count": statuses[0]["restartCount"],
            }
        return {
            "cluster_uid": cluster["metadata"]["uid"],
            "namespace_uid": namespace["metadata"]["uid"],
            "node_uid": node["metadata"]["uid"],
            "boot_id": node["status"]["nodeInfo"]["bootID"],
            "runtime": node["status"]["nodeInfo"]["containerRuntimeVersion"],
            "node_ready": any(
                c["type"] == "Ready" and c["status"] == "True"
                for c in node["status"].get("conditions", [])
            ),
            "pod": pod,
        }


def failed(code):
    return {
        "error": code,
        **dict.fromkeys("boot_before boot_after before after runtime containers statuses".split()),
    }


def collect(
    binding,
    identity,
    runtime,
    *,
    boot=lambda: Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    clock=time.time_ns,
    monotonic=time.monotonic,
):
    scope(binding)
    start, timer = clock(), monotonic()
    try:
        raw = {
            "error": None,
            "boot_before": boot(),
            "before": identity.snapshot(binding),
            "runtime": runtime.version(),
        }
        raw["containers"] = runtime.containers(binding)
        raw["statuses"] = [runtime.status(c["id"]) for c in raw["containers"]]
        raw["after"], raw["boot_after"] = identity.snapshot(binding), boot()
        derive(binding, raw)
        if monotonic() - timer > 30:
            raw = failed("ObservationTooSlow")
    except (OSError, TimeoutError, KubernetesError):
        raw = failed("SourceUnavailable")
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, ProtocolError):
        raw = failed("SourceInvalid")
    end = clock()
    # Clock regression cannot be repaired by guessing a timestamp.
    require(0 < start <= end < 2**63)
    if end - start > 30 * 10**9 and raw["error"] is None:
        raw = failed("ObservationTooSlow")
    return start, end, raw
