"""Native events, scoped resumptions, and fail-closed authority changes."""

# ruff: noqa: F811
import asyncio
import copy
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.cluster_reader import read_cluster_snapshot
from gpu_platform.adapters.native_watch import NativeWatch, watch_events
from gpu_platform.adapters.object_provider import KubernetesObjectProvider, ProviderConfig
from gpu_platform.application.watch_cursors import WatchCursors
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_access_leases import change
from test_cluster_sessions import c  # noqa: F401
from test_cpu_jobs import cpu  # noqa: F401
from test_execution_objects import o  # noqa: F401
from test_inventory_control import managed, unchanged  # noqa: F401
from test_kubernetes_gateway import g  # noqa: F401
from test_reader_provider_https import tls  # noqa: F401
from test_reader_providers import p as base_p
from test_snapshot_follow import network  # noqa: F401


@pytest.fixture
def p(h, managed):
    with_fixture = base_p.__wrapped__(h, managed)
    provider = next(with_fixture)
    provider.provider.binding.update(
        contract="restricted-watch-v2", service_account_name="access-watcher"
    )
    original = provider.provider.verify

    def verify():
        return {**original(), "permission_checks": 23, "permission_contract": "restricted-watch-v2"}

    provider.provider.verify = verify
    try:
        yield provider
    finally:
        with pytest.raises(StopIteration):
            next(with_fixture)


@pytest.fixture
def w(h, c, o, g, monkeypatch):
    get = c.p.provider.get

    def listed(path):
        value = copy.deepcopy(get(path))
        if "items" in value:
            value.setdefault("metadata", {})["resourceVersion"] = "100"
        return value

    c.p.provider.get = listed
    g.watch_factory = NativeWatch
    path = f"{g.base}/api/v1/namespaces/{g.ns}/pods"
    state = SimpleNamespace(events=[], seen=[], hold=False, hook=None, closed=False)

    async def events(self, version, seconds):
        state.seen.append((self.resource, version, seconds))
        try:
            for event in state.events:
                yield copy.deepcopy(event)
            if state.hook:
                await asyncio.to_thread(state.hook)
            if state.hold:
                await asyncio.sleep(60)
        finally:
            state.closed = True

    monkeypatch.setattr(NativeWatch, "events", events)
    app = create_app(
        h.service,
        h.db.run,
        "watch-fixture-secret-at-least-32-bytes",
        reader_provider=c.p.provider,
        cluster_signer=c.signer,
        cluster_reader=read_cluster_snapshot,
        gateway_tls=g.gateway,
        watch_factory=NativeWatch,
    )
    with TestClient(app) as client:
        response = client.get(path, headers=g.headers)
        assert response.status_code == 200, response.text
        state.cursor = response.json()["metadata"]["resourceVersion"]
        state.item = copy.deepcopy(g.upstream.api.pods[0])
        state.item.update(kind="Pod", apiVersion="v1")
        state.item["metadata"].update(namespace=g.ns, resourceVersion="101")
        state.item["metadata"]["ownerReferences"][0].update(kind="Job", apiVersion="batch/v1")
        state.client, state.path, state.headers = client, path, g.headers
        state.app = app
        yield state


def watch(w, **params):
    return w.client.get(
        w.path,
        headers=w.headers,
        params={
            "watch": "true",
            "resourceVersion": w.cursor,
            "timeoutSeconds": 2,
            "allowWatchBookmarks": "true",
            **params,
        },
    )


def frames(response):
    assert response.status_code == 200, response.text
    return [json.loads(line) for line in response.text.splitlines()]


def test_list_watch_reconnect_bookmark_projection_and_accounting(h, w):
    before = unchanged(h)
    bookmark = {"kind": "Pod", "apiVersion": "v1", "metadata": {"resourceVersion": "105"}}
    w.events = [{"type": t, "object": w.item} for t in ("ADDED", "MODIFIED", "DELETED")]
    w.events.append({"type": "BOOKMARK", "object": bookmark})
    result = frames(watch(w))
    assert [v["type"] for v in result] == ["ADDED", "MODIFIED", "DELETED", "BOOKMARK"]
    assert all(v["object"]["metadata"]["resourceVersion"].startswith("gw2.") for v in result)
    assert "spec" not in json.dumps(result) and "ownerReferences" not in json.dumps(result)
    w.cursor = result[-1]["object"]["metadata"]["resourceVersion"]
    w.events = []
    assert frames(watch(w)) == []
    assert w.seen == [("pods", "100", 2), ("pods", "105", 2)]
    assert w.closed and not w.app.state.follow_slots.active
    assert unchanged(h) == before


def test_replacement_uid_excluded_and_foreign_resource_cursor_denied(w):
    replacement = copy.deepcopy(w.item)
    replacement["metadata"]["uid"] = str(uuid4())
    w.events = [{"type": "ADDED", "object": replacement}, {"type": "DELETED", "object": w.item}]
    result = frames(watch(w))
    assert len(result) == 1 and result[0]["type"] == "DELETED"
    w.path = w.path.replace("/api/v1/", "/apis/batch/v1/").replace("/pods", "/jobs")
    assert watch(w).status_code == 410
    assert len(w.seen) == 1


@pytest.mark.parametrize("fault", ["uid", "controller", "kind", "version", "event", "rv"])
def test_malformed_authorized_event_never_published(w, fault):
    if fault == "uid":
        w.item["metadata"]["uid"] = None
    elif fault == "controller":
        w.item["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    elif fault == "kind":
        w.item["kind"] = "Secret"
    elif fault == "version":
        w.item["apiVersion"] = "batch/v1"
    elif fault == "rv":
        w.item["metadata"]["resourceVersion"] = "injected?selector=x"
    w.events = [{"type": "INVALID" if fault == "event" else "MODIFIED", "object": w.item}]
    result = frames(watch(w))
    assert len(result) == 1 and result[0]["type"] == "ERROR"
    assert result[0]["object"]["code"] == 503
    assert "private" not in json.dumps(result)


def test_upstream_410_needs_explicit_relist(w):
    w.events = [{"type": "ERROR", "object": {"kind": "Status", "code": 410, "message": "private"}}]
    result = frames(watch(w))
    assert result[0]["object"]["code"] == 410 and "private" not in json.dumps(result)
    assert watch(w, resourceVersion="0").status_code == 410
    listed = w.client.get(w.path, headers=w.headers).json()
    assert listed["metadata"]["resourceVersion"] != w.cursor


@pytest.mark.parametrize("fault", ["revoke", "provider", "namespace"])
def test_idle_stream_closes_and_releases_on_authority_loss(h, c, w, fault):
    w.hold = True
    if fault == "revoke":
        w.hook = lambda: change(h, c.lease, "revoke")
    elif fault == "provider":
        w.hook = lambda: setattr(c.p.provider, "changed", True)
    else:
        get = c.p.provider.get

        def corrupt():
            def changed(path):
                value = get(path)
                if path.endswith(w.item["metadata"]["namespace"]):
                    value["metadata"]["uid"] = str(uuid4())
                return value

            c.p.provider.get = changed

        w.hook = corrupt
    import time

    start = time.monotonic()
    assert frames(watch(w, timeoutSeconds=30)) == []
    assert time.monotonic() - start < 2
    assert w.closed and not w.app.state.follow_slots.active


@pytest.mark.parametrize(
    "query",
    [
        {"timeoutSeconds": "31"},
        {"fieldSelector": "metadata.name=x"},
        {"limit": "1"},
        {"resourceVersionMatch": "NotOlderThan"},
        {"sendInitialEvents": "true"},
    ],
)
def test_unsupported_queries_never_open_upstream(w, query):
    assert watch(w, **query).status_code == 400
    assert not w.seen


def test_cursor_binding_expiry_capacity_restart():
    now = [0.0]
    cursors = WatchCursors(capacity=2, ttl=5, clock=lambda: now[0])
    one = cursors.issue("lease-A-generation-1", "123")
    assert cursors.resolve(one, "lease-A-generation-1") == "123"
    for scope in ("lease-B-generation-1", "lease-A-generation-2"):
        with pytest.raises(Problem, match="Expired"):
            cursors.resolve(one, scope)
    with pytest.raises(Problem):
        WatchCursors().resolve(one, "lease-A-generation-1")
    cursors.issue("other", "124")
    cursors.issue("other", "125")
    with pytest.raises(Problem):
        cursors.resolve(one, "lease-A-generation-1")
    two = cursors.issue("A", "126")
    now[0] = 5
    with pytest.raises(Problem):
        cursors.resolve(two, "A")
    assert len(cursors.positions) == 2


def watch_provider(tls):
    tls.values["contract"] = "restricted-watch-v2"
    return KubernetesObjectProvider(ProviderConfig.load(tls.values))


def test_real_tls_watch_identity_contract_and_frames(tls, monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "http://unreachable.invalid:1")
    provider = watch_provider(tls)
    proof = provider.verify()
    assert (
        proof["permission_checks"] == 23 and proof["permission_contract"] == "restricted-watch-v2"
    )
    assert provider.descriptor()["service_account_name"] == "access-watcher"
    tls.watch_raw = b'{"type":"BOOKMARK","object":{"metadata":{"resourceVersion":"123"}}}\n'

    async def consume():
        return [e async for e in watch_events(provider, "pods", "100", 1)]

    assert asyncio.run(consume())[0]["type"] == "BOOKMARK"
    path = tls.calls[-1][1]
    assert "watch=true" in path and "resourceVersion=100" in path and "timeoutSeconds=1" in path


@pytest.mark.parametrize("fault", ["truncated", "array", "oversize", "redirect", "gzip", "gone"])
def test_real_tls_watch_transport_rejects_invalid_streams(tls, fault):
    provider = watch_provider(tls)
    tls.watch_raw = {"truncated": b"{}", "array": b"[]\n", "oversize": b"x" * (2097152 + 1)}.get(
        fault, b"{}\n"
    )
    tls.watch_status = {"redirect": 302, "gone": 410}.get(fault, 200)
    tls.watch_encoding = "gzip" if fault == "gzip" else "identity"

    async def consume():
        return [e async for e in watch_events(provider, "jobs", "100", 1)]

    with pytest.raises(Problem) as error:
        asyncio.run(consume())
    assert error.value.status == (410 if fault == "gone" else 503)


def test_v1_identity_cannot_open_watch(tls):
    async def consume():
        return [e async for e in watch_events(tls.provider, "pods", "100", 1)]

    with pytest.raises(Problem, match="UnsupportedWatch"):
        asyncio.run(consume())
    assert not tls.calls


def test_actual_kubectl_native_watch(w, network, tmp_path):
    import subprocess

    w.events = [{"type": "MODIFIED", "object": w.item}]
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {
                "apiVersion": "v1",
                "kind": "Config",
                "current-context": "test",
                "clusters": [
                    {
                        "name": "test",
                        "cluster": {
                            "server": network.url + w.path.split("/api/v1/")[0],
                            "certificate-authority": network.ca,
                        },
                    }
                ],
                "users": [{"name": "test", "user": {"token": w.headers["Authorization"][7:]}}],
                "contexts": [
                    {
                        "name": "test",
                        "context": {
                            "cluster": "test",
                            "user": "test",
                            "namespace": w.item["metadata"]["namespace"],
                        },
                    }
                ],
            }
        )
    )
    config.chmod(0o600)
    result = subprocess.run(
        [
            "kubectl",
            "--kubeconfig",
            str(config),
            "--cache-dir",
            str(tmp_path / "cache"),
            "--request-timeout=5s",
            "get",
            "pods",
            "--watch",
            "--output-watch-events",
            "-o",
            "json",
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    config.unlink()
    assert any(json.loads(line)["type"] == "MODIFIED" for line in result.stdout.splitlines()), (
        result.stdout + result.stderr
    )
    assert w.seen and w.seen[0][1] == "100"


@pytest.mark.parametrize("fault", ["log-allowed", "watch-missing"])
def test_watch_contract_rejects_logs_or_missing_watch_permission(tls, fault):
    provider = watch_provider(tls)
    tls.fault = fault
    with pytest.raises(Problem, match="ProviderVerificationFailed"):
        provider.verify()
