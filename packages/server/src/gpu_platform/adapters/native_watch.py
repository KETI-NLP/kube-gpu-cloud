"""Pinned native Kubernetes watch. Never synthesizes events from snapshots."""

import asyncio
import hashlib
import json
import re

import httpx

from gpu_platform.adapters.restricted_objects import ObjectBinding, RestrictedObjectReader
from gpu_platform.application.snapshot_follow import SnapshotFollow
from gpu_platform.domain.models import Problem

MAX_UPSTREAM_EVENT = 2 * 1024 * 1024
MAX_UPSTREAM_TOTAL = 8 * 1024 * 1024


async def watch_events(provider, resource, version, seconds):
    if (
        provider.config.contract != "restricted-watch-v2"
        or resource not in {"jobs", "pods"}
        or not re.fullmatch(r"[0-9]{1,32}", version)
        or type(seconds) is not int
        or not 1 <= seconds <= 30
    ):
        raise Problem("UnsupportedWatch", 400, "고정 watch 계약과 범위가 필요합니다.")
    prefix = "/apis/batch/v1" if resource == "jobs" else "/api/v1"
    path = f"{prefix}/namespaces/{provider.config.binding.namespace}/{resource}"
    try:
        async with asyncio.timeout(seconds + 1):
            async with httpx.AsyncClient(
                verify=provider._context,
                trust_env=False,
                follow_redirects=False,
                timeout=httpx.Timeout(seconds + 1, connect=2, write=2, pool=2),
            ) as client:
                async with client.stream(
                    "GET",
                    provider.config.server + path,
                    params={
                        "watch": "true",
                        "resourceVersion": version,
                        "allowWatchBookmarks": "true",
                        "timeoutSeconds": seconds,
                    },
                    headers={
                        "Authorization": "Bearer " + provider._token.decode("ascii"),
                        "Accept": "application/json",
                        "Accept-Encoding": "identity",
                    },
                ) as response:
                    if response.status_code == 410:
                        raise Problem("Expired", 410, "새 list가 필요합니다.")
                    if (
                        response.status_code != 200
                        or response.headers.get("content-type", "").split(";")[0].strip().lower()
                        != "application/json"
                        or response.headers.get("content-encoding", "identity").lower()
                        != "identity"
                    ):
                        raise ValueError("invalid watch response")
                    pending = bytearray()
                    total, events = 0, 0
                    # httpx aiter_lines has no line bound. Decode only bounded complete frames.
                    async for chunk in response.aiter_raw():
                        total += len(chunk)
                        if total > MAX_UPSTREAM_TOTAL:
                            raise ValueError("watch byte limit")
                        pending.extend(chunk)
                        while b"\n" in pending:
                            index = pending.index(b"\n")
                            if index > MAX_UPSTREAM_EVENT:
                                raise ValueError("watch frame limit")
                            raw = bytes(pending[:index])
                            del pending[: index + 1]
                            events += 1
                            if events > 4096:
                                raise ValueError("watch event limit")
                            event = json.loads(raw)
                            if not isinstance(event, dict):
                                raise ValueError("watch event type")
                            yield event
                        if len(pending) > MAX_UPSTREAM_EVENT:
                            raise ValueError("watch frame limit")
                    if pending:
                        raise ValueError("truncated watch frame")
    except (httpx.HTTPError, TimeoutError, ValueError, RecursionError):
        raise Problem(
            "WatchUpstreamUnavailable", 503, "watch 응답을 확인하지 못했습니다."
        ) from None


class NativeWatch(SnapshotFollow):
    def __init__(self, manager, gateway, credential, lease_id, attempt_id, resource):
        super().__init__(manager, None, gateway, credential, lease_id, attempt_id, resource)
        _, descriptor = manager.configured()
        if descriptor["contract"] != "restricted-watch-v2":
            raise Problem("WatchUnavailable", 503, "별도 watch provider 검증이 필요합니다.")
        authority = self

        class Authority:
            def read(self, token, lease, attempt):
                authority.check()
                return manager.objects(token, lease, attempt)

        self.objects_reader = RestrictedObjectReader(
            ObjectBinding(
                **{
                    k: descriptor[k]
                    for k in ("source_id", "cluster_uid", "namespace", "namespace_uid")
                }
            ),
            manager.provider,
            Authority(),
        )
        self.binding = hashlib.sha256(
            json.dumps(
                [
                    str(lease_id),
                    str(attempt_id),
                    resource,
                    self.baseline,
                    descriptor["config_hash"],
                ],
                sort_keys=True,
                default=str,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        self.allowed = {
            str(e["object_uid"]): e for e in self.baseline[1]["items"] if e["resource"] == resource
        }

    def check_scope(self):
        self.check()
        self.objects_reader.scope()
        self.check()

    def initial(self):
        result = self.objects_reader.watch_list(
            self.credential, self.lease_id, self.attempt_id, self.resource
        )
        self.check()
        return result

    def project_event(self, event):
        event_type, obj = event.get("type"), event.get("object")
        if not isinstance(obj, dict):
            raise self.objects_reader.invalid()
        if event_type == "ERROR":
            if obj.get("kind") == "Status" and obj.get("code") == 410:
                raise Problem("Expired", 410, "새 list가 필요합니다.")
            raise Problem("WatchUpstreamUnavailable", 503, "upstream watch가 종료되었습니다.")
        kind, version = ("Job", "batch/v1") if self.resource == "jobs" else ("Pod", "v1")
        meta = obj.get("metadata")
        if (
            not isinstance(meta, dict)
            or obj.get("kind") != kind
            or obj.get("apiVersion") != version
            or not isinstance(meta.get("resourceVersion"), str)
            or not re.fullmatch(r"[0-9]{1,32}", meta["resourceVersion"])
        ):
            raise self.objects_reader.invalid()
        if event_type == "BOOKMARK":
            return {
                "type": "BOOKMARK",
                "object": {
                    "kind": kind,
                    "apiVersion": version,
                    "metadata": {"resourceVersion": meta["resourceVersion"]},
                },
            }
        if event_type not in {"ADDED", "MODIFIED", "DELETED"}:
            raise self.objects_reader.invalid()
        items = self.objects_reader.select(
            {"kind": kind + "List", "apiVersion": version, "items": [obj]},
            self.resource,
            self.allowed,
        )
        return {"type": event_type, "object": items[0]} if items else None

    def events(self, version, seconds):
        return watch_events(self.manager.provider, self.resource, version, seconds)
