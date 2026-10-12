"""Private descriptor/receipt and exact UDS proxy for the owner scope operator."""

import json
import os
import socket
import sys
from collections import Counter
from types import SimpleNamespace

import pytest
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.application.serving_scopes import ServingScopeService
from gpu_platform.domain.models import Problem
from test_serving_scope_provisioning import FakeKubernetes, apply, plan

from scripts import run_release_pilot_scope_operator as release


def private_file(directory, name, value):
    path = directory / name
    path.write_text(value)
    path.chmod(0o600)
    return path


class FakeProxy:
    def __init__(self, runtime, subject, allowed):
        self.runtime, self.subject, self.allowed = runtime, subject, allowed
        self.counts: Counter[str] = Counter()

    def request(self, method, path, body=None):
        assert method in self.allowed[path]
        self.counts[method] += 1
        if path == release.CLUSTER_PATH:
            return 200, {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {"name": "kube-system", "uid": self.runtime.cluster_uid},
            }
        if method == "GET":
            return self.runtime.get(path)
        if method == "POST":
            return self.runtime.post(path, body)
        return self.runtime.delete(path, body["preconditions"]["uid"])

    def close(self):
        pass


def test_prepare_execute_verify_writes_private_nonsecret_receipt(h, tmp_path, monkeypatch):
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    kubeconfig = private_file(private, "kubeconfig", "synthetic owner secret")
    database = private_file(private, "database-url", h.db.dsn)
    scope_id, value = plan(h)
    runtime = FakeKubernetes(value["cluster_uid"])
    apply(h, scope_id, value["revision"])
    proxies = []

    def proxy(kubeconfig_path, subject, allowed):
        assert kubeconfig_path == kubeconfig
        result = FakeProxy(runtime, subject, allowed)
        proxies.append(result)
        return result

    monkeypatch.setattr(release, "KubectlProxyAPI", proxy)
    output = private / "operator"
    prepared = release.prepare(
        SimpleNamespace(
            directory=output,
            database_url_file=database,
            kubeconfig=kubeconfig,
            expected_subject="local://cluster-owner",
            expected_cluster_uid=value["cluster_uid"],
            expected_plan_sha256=value["plan_sha256"],
            scope_id=scope_id,
        )
    )
    assert prepared["cluster_mutation_performed"] is False
    assert output.stat().st_mode & 0o777 == 0o700
    assert (output / release.PLAN_FILE).stat().st_mode & 0o777 == 0o600
    assert release.verify(SimpleNamespace(directory=output))["receipt_present"] is False

    completed = release.execute(
        SimpleNamespace(
            directory=output,
            database_url_file=database,
            kubeconfig=kubeconfig,
            max_turns=64,
        )
    )
    assert completed["accepted"] is True
    verified = release.verify(SimpleNamespace(directory=output))
    assert verified["accepted"] is True and verified["receipt_present"] is True
    assert (output / release.RECEIPT_FILE).stat().st_mode & 0o777 == 0o600
    raw = (output / release.PLAN_FILE).read_text() + (output / release.RECEIPT_FILE).read_text()
    assert "synthetic owner secret" not in raw and h.db.dsn not in raw
    receipt = json.loads((output / release.RECEIPT_FILE).read_text())
    assert receipt["api_requests"] == {"DELETE": 0, "GET": 12, "POST": 11}
    assert ServingScopeService(h.db.uow).get(h.operator, PROJECT, scope_id)["state"] == "Ready"
    assert len(proxies) == 2 and proxies[0].counts == {"GET": 1}


class FakeResponse:
    status_code = 200
    headers = {"Content-Encoding": "identity", "Content-Type": "application/json"}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def iter_raw(self):
        yield b'{"apiVersion":"v1","kind":"Namespace","metadata":{"uid":"x"}}'


class FakeClient:
    def stream(self, method, path, json=None, headers=None):
        assert method == "GET" and path == release.CLUSTER_PATH and json is None
        return FakeResponse()

    def close(self):
        pass


class FakeProcess:
    def __init__(self, args, record):
        self.args, self.record, self.returncode = args, record, None
        socket_path = next(
            value.split("=", 1)[1] for value in args if value.startswith("--unix-socket=")
        )
        self.server = socket.socket(socket.AF_UNIX)
        self.server.bind(socket_path)
        os.chmod(socket_path, 0o700)
        record.append(args)

    def poll(self):
        return self.returncode

    def terminate(self):
        self.server.close()
        self.returncode = 0

    def wait(self, timeout=None):
        return self.returncode

    def kill(self):
        self.terminate()


def test_proxy_inherits_private_kubeconfig_and_limits_socket_paths(tmp_path):
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    kubeconfig = private_file(private, "kubeconfig", "secret")
    commands: list[list[str]] = []

    def runner(args, **kwargs):
        assert kwargs["pass_fds"] and "/proc/self/fd/" in args[2]
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {
                    "apiVersion": "authentication.k8s.io/v1",
                    "kind": "SelfSubjectReview",
                    "status": {"userInfo": {"username": "local://cluster-owner"}},
                }
            ),
        )

    def popen(args, **kwargs):
        assert kwargs["pass_fds"] and kwargs["umask"] == 0o077
        return FakeProcess(args, commands)

    api = release.KubectlProxyAPI(
        kubeconfig,
        "local://cluster-owner",
        {release.CLUSTER_PATH: {"GET"}},
        runner=runner,
        popen=popen,
        client_factory=lambda **kwargs: FakeClient(),
    )
    directory = api.directory
    assert directory is not None
    try:
        assert api.request("GET", release.CLUSTER_PATH)[0] == 200
        with pytest.raises(ValueError, match="ScopeOperatorPathDenied"):
            api.request("POST", "/api/v1/namespaces", {})
        command = commands[0]
        assert "--accept-paths=^(?:/api/v1/namespaces/kube\\-system)$" in command
        assert "--reject-methods=^(CONNECT|HEAD|OPTIONS|PATCH|PUT|TRACE)$" in command
        assert all("secret" not in value for value in command)
        kubeconfig.write_text("changed credential")
        kubeconfig.chmod(0o600)
        with pytest.raises(ValueError, match="ScopeOperatorCredentialChanged"):
            api.request("GET", release.CLUSTER_PATH)
    finally:
        api.close()
    assert not directory.exists()


def test_plan_digest_subject_and_cli_error_tampering_fail_closed(h, tmp_path, monkeypatch, capsys):
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    kubeconfig = private_file(private, "kubeconfig", "secret")
    database = private_file(private, "database-url", h.db.dsn)
    scope_id, value = plan(h)
    apply(h, scope_id, value["revision"])
    runtime = FakeKubernetes(value["cluster_uid"])
    monkeypatch.setattr(
        release,
        "KubectlProxyAPI",
        lambda kubeconfig_path, subject, allowed: FakeProxy(runtime, subject, allowed),
    )
    output = private / "operator"
    release.prepare(
        SimpleNamespace(
            directory=output,
            database_url_file=database,
            kubeconfig=kubeconfig,
            expected_subject="local://cluster-owner",
            expected_cluster_uid=value["cluster_uid"],
            expected_plan_sha256=value["plan_sha256"],
            scope_id=scope_id,
        )
    )
    plan_file = output / release.PLAN_FILE
    descriptor = json.loads(plan_file.read_text())
    descriptor["expected_subject"] = "local://other-owner"
    plan_file.write_text(json.dumps(descriptor))
    plan_file.chmod(0o600)
    with pytest.raises(ValueError, match="ScopeOperatorPlanInvalid"):
        release.verify(SimpleNamespace(directory=output))

    marker = "private-secret-path-marker"
    monkeypatch.setattr(
        sys,
        "argv",
        ["scope-operator", "verify", "--directory", str(private / marker)],
    )
    with pytest.raises(SystemExit):
        release.main()
    assert marker not in capsys.readouterr().err


@pytest.mark.parametrize("code", sorted(release.SAFE_OPERATOR_PROBLEMS))
def test_owner_cli_reports_known_local_state_without_sensitive_message_or_details(
    monkeypatch, capsys, code
):
    marker = "TEST-private-password-and-path-marker"

    def fail(args):
        raise Problem(code, 409, marker, details={"private": marker})

    monkeypatch.setattr(release, "verify", fail)
    monkeypatch.setattr(sys, "argv", ["scope-operator", "verify", "--directory", "/tmp/TEST"])
    with pytest.raises(SystemExit) as result:
        release.main()
    output = capsys.readouterr()
    assert result.value.code == 2 and code in output.err
    assert marker not in output.err + output.out and not output.out


@pytest.mark.parametrize(
    "error",
    [
        Problem("TEST-private-token-not-a-local-code", 409, "TEST-private-message"),
        ValueError("ServingScopeCommandNotReady TEST-private-secret"),
        RuntimeError("TEST-private-password-DSN"),
    ],
)
def test_owner_cli_unknown_or_remote_errors_keep_generic_type_only(monkeypatch, capsys, error):
    def fail(args):
        raise error

    monkeypatch.setattr(release, "verify", fail)
    monkeypatch.setattr(sys, "argv", ["scope-operator", "verify", "--directory", "/tmp/TEST"])
    with pytest.raises(SystemExit):
        release.main()
    output = capsys.readouterr()
    assert type(error).__name__ in output.err and "TEST-private" not in output.err + output.out
    assert "ServingScopeCommandNotReady" not in output.err and not output.out
