"""One owner-local, exact-path UDS transport for fresh metadata requests.

Reuses the existing kubectl proxy. It caches neither objects nor SSR/SSAR
answers. No Kubernetes mutation, exec, native owner, credential export, fallback
on error, restart, allocation, fence or accounting authority is supplied here.
"""

import os
import re
import threading

from gpu_platform_evidence import canonical

from scripts.run_release_pilot_scope_operator import KubectlProxyAPI, _fd_identity, _unique_json

SSR = "/apis/authentication.k8s.io/v1/selfsubjectreviews"
SSAR = "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews"


def check(value):
    if not value:
        raise ValueError("OriginalMetadataReadScopeRejected")


class OriginalMetadataReadScope:
    def __init__(self, api, target, items, *, proxy_factory=KubectlProxyAPI):
        from scripts.run_observation_node_relay import RESOURCES, path

        check(api._metadata_owner == (os.getpid(), threading.get_native_id()))
        self.api, self.factory = api, proxy_factory
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.target = target
        self.target_pin = canonical(target)
        check(api.subject == target["expected_subject"])
        names = [target["node"], target["namespace"]]
        if "relay_namespace" in target:
            names.append(target["relay_namespace"])
        check(all(type(n) is str and re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,251}", n) for n in names))
        paths = {"/api/v1/namespaces/kube-system", "/api/v1/nodes/" + target["node"]}
        for key in ("namespace", "relay_namespace"):
            if key in target:
                paths.add("/api/v1/namespaces/" + target[key])
        self.named = {}
        for item in items:
            check(
                item["metadata"]["namespace"]
                in {target[k] for k in ("namespace", "relay_namespace") if k in target}
            )
            check(
                type(item["metadata"]["name"]) is str
                and re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,251}", item["metadata"]["name"])
            )
            endpoint = path(item)
            paths.add(endpoint)
            self.named[
                (
                    RESOURCES[item["kind"]][1],
                    item["metadata"]["name"],
                    item["metadata"]["namespace"],
                )
            ] = endpoint
        self.paths = frozenset(paths)
        self.allowed = {p: {"GET"} for p in self.paths} | {SSR: {"POST"}, SSAR: {"POST"}}
        self.identity = _fd_identity(api.fd)
        self.pin = self._pin()
        self.proxy = None
        self._owned_proxy = None
        self.closed = self.entered = self.failed = False

    def _local(self):
        check(os.getpid() == self.pid and threading.get_native_id() == self.tid)

    def _pin(self):
        return (
            id(self.api),
            self.api.fd,
            self.api.subject,
            id(self.api.runner),
            self.api._metadata_owner,
            id(self.factory),
            canonical(self.target),
            self.target_pin,
            tuple(sorted(self.paths)),
            canonical(
                tuple((p, tuple(sorted(methods))) for p, methods in sorted(self.allowed.items()))
            ),
            canonical(tuple(sorted(self.named.items()))),
        )

    def _owner(self):
        self._local()
        check(not self.closed and not self.failed)
        check(self.pin == self._pin())
        self.api._current()
        check(_fd_identity(self.api.fd) == self.identity)
        if self.entered:
            assert self.proxy is not None
            check(self.proxy is self._owned_proxy)
            check(self.api._metadata_scope is self and self.proxy.process.poll() is None)
            check(self.proxy.kubeconfig_identity == self.identity)
            self.proxy._credential_current()

    def __enter__(self):
        self._local()
        check(not self.entered)
        try:
            self._owner()
            check(not self.entered and getattr(self.api, "_metadata_scope", None) is None)
            self.proxy = self.factory(
                None, self.api.subject, self.allowed, credential_fd=self.api.fd
            )
            self._owned_proxy = self.proxy
            check(self.proxy.kubeconfig_identity == self.identity)
            self._owner()
            self.entered = True
            self.api._metadata_scope = self
            self._owner()
            return self
        except BaseException:
            self.failed = True
            self.__exit__(None, None, None)
            raise

    def run(self, args, *, body=None, expected=None):
        self._local()
        try:
            self._owner()
            check(self.entered)
            optional = False
            if args == ["auth", "whoami", "-o", "json"] and body is None:
                method, endpoint = "POST", SSR
                value = {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"}
            elif len(args) == 3 and args[:2] == ["get", "--raw"] and body is None:
                method, endpoint, value = "GET", args[2], None
                check(endpoint in self.paths)
            elif (
                len(args) == 8
                and args[0] == "get"
                and args[3] == "-n"
                and args[5:] == ["--ignore-not-found=true", "-o", "json"]
                and body is None
            ):
                method, endpoint, value = "GET", self.named[(args[1], args[2], args[4])], None
                optional = True
            elif args == ["create", "--raw", SSAR, "-f", "-"]:
                method, endpoint = "POST", SSAR
                check(type(body) is bytes and 0 < len(body) <= 65536)
                value = _unique_json(body, "OriginalMetadataReviewInvalid")
                check(set(value) == {"apiVersion", "kind", "spec"})
                check(
                    value["apiVersion"] == "authorization.k8s.io/v1"
                    and value["kind"] == "SelfSubjectAccessReview"
                )
                check(type(value["spec"]) is dict and set(value["spec"]) == {"resourceAttributes"})
                attributes = value["spec"]["resourceAttributes"]
                check(
                    type(attributes) is dict
                    and set(attributes)
                    <= {"namespace", "group", "resource", "verb", "name", "subresource"}
                )
                check(attributes.get("verb") == "get" and attributes.get("subresource") is None)
            else:
                check(False)
            assert self.proxy is not None
            status, result = self.proxy.request(method, endpoint, value)
            self._owner()
            check(status == 200 or method == "POST" and status == 201 or optional and status == 404)
            check(status == 404 or type(result) is dict)
            raw = b"" if status == 404 else canonical(result)
            check(expected is None or raw == expected)
            return raw
        except BaseException:
            self.failed = True
            raise

    def __exit__(self, *unused):
        self._local()  # A fork/thread must never close its parent's proxy/FD.
        if self.closed:
            return
        self.closed = True
        try:
            if self._owned_proxy is not None:
                self._owned_proxy.close()
        finally:
            if self.entered:
                check(getattr(self.api, "_metadata_scope", None) is self)
                self.api._metadata_scope = None
