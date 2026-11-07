"""TEST UDS/Kubernetes, real private FD/ownership; no GPU or cluster authority."""

import copy
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from types import SimpleNamespace

import pytest
from gpu_platform_evidence import canonical
from test_live_observation_publisher_lifecycle import prepared as prepared

from scripts import runtime_metadata_read_scope as module
from scripts.run_observation_node_relay import RelayKubernetes
from scripts.run_release_pilot_scope_operator import _fd_identity


class Proxy:
    def __init__(self, path, subject, allowed, *, credential_fd):
        assert path is None
        self.kubeconfig_fd = os.dup(credential_fd)
        self.kubeconfig_identity = _fd_identity(self.kubeconfig_fd)
        self.subject, self.allowed = subject, allowed
        self.status, self.value = 200, {"metadata": {"uid": "TEST-original"}}
        self.returncode = None
        self.process = SimpleNamespace(poll=lambda: self.returncode)
        self.calls = []
        self.closed = False
        self.after = lambda: None

    def _credential_current(self):
        assert _fd_identity(self.kubeconfig_fd) == self.kubeconfig_identity

    def request(self, method, path, value=None):
        assert method in self.allowed[path]
        self.calls.append((method, path, copy.deepcopy(value)))
        self.after()
        return self.status, copy.deepcopy(self.value)

    def close(self):
        assert not self.closed
        self.closed = True
        os.close(self.kubeconfig_fd)


@pytest.fixture
def case(tmp_path):
    path = tmp_path / "credential"
    path.write_text("TEST-credential-not-exported")
    path.chmod(0o600)
    fd = os.open(path, os.O_RDONLY)
    api = RelayKubernetes.__new__(RelayKubernetes)
    api.fd, api.subject, api.identity = fd, "TEST-owner", _fd_identity(fd)
    api._metadata_owner = (os.getpid(), threading.get_native_id())
    api.runner = lambda *a, **kw: pytest.fail("No kubectl fallback in read scope")
    target = dict(
        node="test-node",
        namespace="test-user",
        relay_namespace="test-system",
        expected_subject=api.subject,
    )
    items = [dict(kind="Pod", metadata=dict(name="test-publisher", namespace="test-system"))]
    scope = module.OriginalMetadataReadScope(api, target, items, proxy_factory=Proxy)
    try:
        yield api, scope, target, items, path
    finally:
        scope.__exit__(None, None, None)
        os.close(fd)


def test_fresh_get_and_reviews_keep_original_fd_and_do_not_cache(case):
    api, scope, _, _, _ = case
    with scope:
        proxy = scope.proxy
        first = api.get("/api/v1/nodes/test-node")
        proxy.value = {"metadata": {"uid": "TEST-replacement"}}
        second = api.get("/api/v1/nodes/test-node")
        assert first != second
        for _ in range(2):
            api._run(["auth", "whoami", "-o", "json"])
            body = canonical(
                dict(
                    apiVersion="authorization.k8s.io/v1",
                    kind="SelfSubjectAccessReview",
                    spec=dict(
                        resourceAttributes=dict(
                            group="", resource="pods", verb="get", namespace="test-system"
                        )
                    ),
                )
            )
            api._run(["create", "--raw", module.SSAR, "-f", "-"], body=body)
        assert len(proxy.calls) == 6
        assert [c[1] for c in proxy.calls].count(module.SSR) == 2
        assert [c[1] for c in proxy.calls].count(module.SSAR) == 2
    assert proxy.closed and api._metadata_scope is None
    assert _fd_identity(api.fd) == api.identity
    with pytest.raises(ValueError):
        scope.__enter__()


@pytest.mark.parametrize(
    "command",
    [
        ["get", "--raw", "/api/v1/namespaces/other"],
        ["get", "--raw", "/api/v1/nodes/test-node?watch=true"],
        ["get", "--raw", "/api/v1/nodes/test-node/../secrets"],
        ["get", "pods", "other", "-n", "test-system", "--ignore-not-found=true", "-o", "json"],
        ["exec", "test-publisher", "--", "true"],
        ["delete", "pod", "test-publisher"],
        ["create", "--raw", "/api/v1/namespaces", "-f", "-"],
        ["auth", "can-i", "*", "*"],
    ],
)
def test_unscoped_reads_mutations_exec_and_extra_options_never_fallback(case, command):
    api, scope, _, _, _ = case
    with scope:
        with pytest.raises((ValueError, KeyError)):
            api._run(command)
        assert scope.proxy.calls == [] and scope.failed
        with pytest.raises(ValueError):
            api.get("/api/v1/nodes/test-node")


@pytest.mark.parametrize("status", [401, 403, 404, 409, 500, 503])
def test_http_failure_poisoned_no_retry_or_conversion_to_absence(case, status):
    api, scope, _, _, _ = case
    with scope:
        scope.proxy.status = status
        with pytest.raises(ValueError):
            api.get("/api/v1/nodes/test-node")
        scope.proxy.status = 200
        with pytest.raises(ValueError):
            api.get("/api/v1/nodes/test-node")
        assert len(scope.proxy.calls) == 1


@pytest.mark.parametrize("status", [200, 201])
def test_fresh_review_accepts_synchronous_OK_or_Created(case, status):
    api, scope, _, _, _ = case
    with scope:
        scope.proxy.status = status
        api._run(["auth", "whoami", "-o", "json"])
        body = canonical(
            dict(
                apiVersion="authorization.k8s.io/v1",
                kind="SelfSubjectAccessReview",
                spec=dict(resourceAttributes=dict(resource="pods", verb="get")),
            )
        )
        api._run(["create", "--raw", module.SSAR, "-f", "-"], body=body)
        assert len(scope.proxy.calls) == 2


@pytest.mark.parametrize("status", [201, 202])
def test_GET_never_accepts_created_or_async_response(case, status):
    api, scope, _, _, _ = case
    with scope:
        scope.proxy.status = status
        with pytest.raises(ValueError):
            api.get("/api/v1/nodes/test-node")


@pytest.mark.parametrize("status", [202, 204])
def test_review_never_accepts_async_or_empty_success(case, status):
    api, scope, _, _, _ = case
    with scope:
        scope.proxy.status = status
        with pytest.raises(ValueError):
            api._run(["auth", "whoami", "-o", "json"])


def test_only_exact_optional_object_404_is_absence_not_physical_proof(case):
    api, scope, _, items, _ = case
    with scope:
        scope.proxy.status = 404
        assert api.optional(items[0]) is None
        scope.proxy.status = 200
        assert api.optional(items[0])["metadata"]["uid"] == "TEST-original"
        assert len(scope.proxy.calls) == 2


@pytest.mark.parametrize(
    "fault", ["subject", "permission", "credential", "policy", "process", "reply-loss"]
)
def test_change_or_lost_reply_during_transport_denies_and_never_reuses(case, fault):
    api, scope, _, _, path = case
    with scope:

        def change():
            if fault == "subject":
                api.subject = "TEST-other"
            elif fault == "permission":
                scope.proxy.status = 403
            elif fault == "credential":
                path.write_text("TEST-rotated")
            elif fault == "policy":
                scope.allowed["/api/v1/nodes/test-node"].add("DELETE")
            elif fault == "process":
                scope.proxy.returncode = 0
            else:
                raise TimeoutError("TEST-response-lost")

        scope.proxy.after = change
        with pytest.raises((ValueError, TimeoutError)):
            api.get("/api/v1/nodes/test-node")
        assert scope.failed and len(scope.proxy.calls) == 1
        scope.proxy.after = lambda: None
        with pytest.raises(ValueError):
            api.get("/api/v1/nodes/test-node")


def test_foreign_thread_cannot_read_or_close_original_scope(case):
    api, scope, _, _, _ = case
    with scope:

        def foreign():
            with pytest.raises(ValueError):
                module.OriginalMetadataReadScope(api, case[2], case[3], proxy_factory=Proxy)
            with pytest.raises(ValueError):
                api.get("/api/v1/nodes/test-node")
            with pytest.raises(ValueError):
                scope.__exit__(None, None, None)

        with ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(foreign).result()
        assert not scope.proxy.closed and scope.proxy.calls == []
        assert api.get("/api/v1/nodes/test-node")


def test_fork_cannot_touch_parent_proxy_and_parent_remains_current(case):
    api, scope, _, _, _ = case
    with scope:
        pid = os.fork()
        if pid == 0:
            try:
                with pytest.raises(ValueError):
                    module.OriginalMetadataReadScope(api, case[2], case[3], proxy_factory=Proxy)
                with pytest.raises(ValueError):
                    api.get("/api/v1/nodes/test-node")
                with pytest.raises(ValueError):
                    scope.__exit__(None, None, None)
            except BaseException:
                os._exit(1)
            os._exit(0)
        assert os.waitpid(pid, 0)[1] == 0
        assert api.get("/api/v1/nodes/test-node")


def test_nested_or_changed_context_never_closes_or_replaces_foreign_proxy(case):
    api, scope, target, items, _ = case
    with scope:
        another = module.OriginalMetadataReadScope(api, target, items, proxy_factory=Proxy)
        with pytest.raises(ValueError):
            another.__enter__()
        with pytest.raises(ValueError):
            scope.__enter__()
        assert api._metadata_scope is scope and not scope.proxy.closed
        assert api.get("/api/v1/nodes/test-node")


def test_each_new_scope_obtains_new_proxy_and_new_reads(case):
    api, scope, target, items, _ = case
    with scope:
        api.get("/api/v1/nodes/test-node")
        first = scope.proxy
    with module.OriginalMetadataReadScope(api, target, items, proxy_factory=Proxy) as second:
        api.get("/api/v1/nodes/test-node")
        assert second.proxy is not first and len(second.proxy.calls) == 1
    assert first.closed and second.proxy.closed


@pytest.mark.parametrize("verb", ["create", "patch", "delete", "list"])
def test_review_transport_only_accepts_existing_get_resource_review(case, verb):
    api, scope, _, _, _ = case
    with scope:
        body = canonical(
            dict(
                apiVersion="authorization.k8s.io/v1",
                kind="SelfSubjectAccessReview",
                spec=dict(resourceAttributes=dict(resource="pods", verb=verb)),
            )
        )
        with pytest.raises(ValueError):
            api._run(["create", "--raw", module.SSAR, "-f", "-"], body=body)
        assert not scope.proxy.calls


@pytest.mark.parametrize("body", [None, b"", "not bytes", b'{"kind":1,"kind":2}', b"x" * 65537])
def test_bad_review_body_never_reaches_transport(case, body):
    api, scope, _, _, _ = case
    with scope:
        with pytest.raises(ValueError):
            api._run(["create", "--raw", module.SSAR, "-f", "-"], body=body)
        assert not scope.proxy.calls


def test_target_mutation_during_read_is_poisoned_even_if_restored(case):
    api, scope, target, _, _ = case
    with scope:
        original = target["node"]
        scope.proxy.after = lambda: target.update(node="other-node")
        with pytest.raises(ValueError):
            api.get("/api/v1/nodes/test-node")
        target["node"] = original
        with pytest.raises(ValueError):
            api.get("/api/v1/nodes/test-node")
        assert len(scope.proxy.calls) == 1


def test_inherited_config_proxy_owns_duplicate_not_callers_descriptor(tmp_path):
    from test_release_pilot_scope_operator import FakeClient, FakeProcess

    from scripts import run_release_pilot_scope_operator as release

    path = tmp_path / "config"
    path.write_text("TEST-private-original-config")
    path.chmod(0o600)
    fd = os.open(path, os.O_RDONLY)
    calls = []

    def whoami(args, **kwargs):
        assert kwargs["pass_fds"][0] != fd
        assert _fd_identity(kwargs["pass_fds"][0]) == _fd_identity(fd)
        return SimpleNamespace(
            returncode=0,
            stdout=canonical(
                dict(
                    apiVersion="authentication.k8s.io/v1",
                    kind="SelfSubjectReview",
                    status=dict(userInfo=dict(username="TEST-owner")),
                )
            ).decode(),
        )

    def popen(args, **kwargs):
        assert kwargs["pass_fds"][0] != fd and kwargs["umask"] == 0o077
        return FakeProcess(args, calls)

    try:
        proxy = release.KubectlProxyAPI(
            None,
            "TEST-owner",
            {release.CLUSTER_PATH: {"GET"}},
            credential_fd=fd,
            runner=whoami,
            popen=popen,
            client_factory=lambda **kw: FakeClient(),
        )
        duplicate = proxy.kubeconfig_fd
        directory = proxy.directory
        assert duplicate != fd and proxy.request("GET", release.CLUSTER_PATH)[0] == 200
        proxy.close()
        assert _fd_identity(fd) and not directory.exists()
        with pytest.raises(OSError):
            os.fstat(duplicate)
    finally:
        os.close(fd)


@pytest.mark.parametrize("invalid", [True, -1, 999999])
def test_invalid_borrowed_descriptor_is_rejected_before_proxy(tmp_path, invalid):
    from scripts.run_release_pilot_scope_operator import KubectlProxyAPI

    with pytest.raises((ValueError, OSError)):
        KubectlProxyAPI(
            None,
            "TEST-owner",
            {module.SSR: {"POST"}},
            credential_fd=invalid,
            runner=lambda *a, **kw: pytest.fail("whoami on invalid descriptor"),
            popen=lambda *a, **kw: pytest.fail("proxy on invalid descriptor"),
        )


@pytest.mark.parametrize("fault", [None, "permission", "boot", "pod"])
def test_real_publisher_current_checks_through_scoped_transport(case, prepared, fault):
    from test_live_observation_publisher_lifecycle import create_all, live
    from test_observation_node_relay_lifecycle import API

    from scripts import live_observation_publisher_lifecycle as publisher
    from scripts import run_observation_node_relay as relay

    api = case[0]
    with closing(publisher.PublisherJournal(prepared[0], prepared[1]["plan_sha256"])) as journal:
        backend = API()
        create_all(journal, backend)
        live(backend, journal)
        target = journal.plan["target"]
        api.subject = target["expected_subject"]
        proxies = []

        class CurrentProxy(Proxy):
            def request(self, method, endpoint, value=None):
                assert method in self.allowed[endpoint]
                self.calls.append((method, endpoint, copy.deepcopy(value)))
                if endpoint == module.SSR:
                    return 200, dict(
                        apiVersion="authentication.k8s.io/v1",
                        kind="SelfSubjectReview",
                        status=dict(userInfo=dict(username=api.subject)),
                    )
                if endpoint == module.SSAR:
                    return 200, value | dict(status=dict(allowed=fault != "permission"))
                if endpoint == "/api/v1/nodes/" + target["node"]:
                    return 200, dict(
                        metadata=dict(uid=target["node_uid"]),
                        status=dict(
                            nodeInfo=dict(
                                bootID="TEST-wrong-boot" if fault == "boot" else target["boot_id"]
                            ),
                            conditions=[dict(type="Ready", status="True")],
                        ),
                    )
                namespaces = {
                    "kube-system": target["cluster_uid"],
                    target["namespace"]: target["namespace_uid"],
                }
                if "relay_namespace" in target:
                    namespaces[target["relay_namespace"]] = target["relay_namespace_uid"]
                if endpoint in {"/api/v1/namespaces/" + name for name in namespaces}:
                    return 200, dict(metadata=dict(uid=namespaces[endpoint.rsplit("/", 1)[1]]))
                result = copy.deepcopy(backend.objects[endpoint])
                if fault == "pod" and endpoint == relay.path(journal.items[-1]):
                    result["metadata"]["uid"] = "11111111-1111-4111-8111-111111111111"
                return 200, result

        def factory(*a, **kw):
            proxy = CurrentProxy(*a, **kw)
            proxies.append(proxy)
            return proxy

        api.metadata_reads = lambda t, items: module.OriginalMetadataReadScope(
            api, t, items, proxy_factory=factory
        )
        head = journal.snapshot()["event_head"]
        if fault:
            with pytest.raises(ValueError):
                publisher.running(api, journal, head)
        else:
            assert publisher.running(api, journal, head) is True
            assert (
                len([c for c in proxies[0].calls if c[1] == module.SSAR]) == len(journal.items) + 1
            )
        assert len(proxies) == 1 and proxies[0].closed and api._metadata_scope is None
        assert journal.snapshot()["event_head"] == head
