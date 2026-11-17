"""CPU/TTY-fixture checks, never actual SSH, kubelet or GPU acceptance."""

import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError

from scripts import check_original_ssh_control as module
from scripts import runtime_ssh_installer_transport as ssh
from scripts import runtime_sudo_authentication as authentication


@pytest.fixture
def job(tmp_path):
    key, hosts, kubeconfig = [tmp_path / name for name in ("key", "hosts", "kubeconfig")]
    for path in (key, hosts, kubeconfig):
        path.write_text("TEST only, not a credential")
        path.chmod(0o600)
    boot, attempt = str(uuid4()), str(uuid4())
    plan = dict(
        host="192.0.2.10",
        port=22,
        user="operator",
        sudo=True,
        identity_file=str(key),
        known_hosts_file=str(hosts),
        ssh_binary="/usr/bin/ssh",
        ssh_sha256=hashlib.sha256(Path("/usr/bin/ssh").read_bytes()).hexdigest(),
        prefix="/var/lib/gpu-platform/runtime-pilot-test",
        manifest_sha256="a" * 64,
        boot_id=boot,
        attempt_id=attempt,
    )
    expected = dict(
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        boot_id=boot,
        namespace="test-users",
        namespace_uid=str(uuid4()),
        executor_subject="TEST-operator",
        attempt_id=attempt,
    )
    value = dict(
        profile=module.PROFILE,
        kubectl="/usr/local/bin/kubectl",
        kubectl_sha256=hashlib.sha256(Path("/usr/local/bin/kubectl").read_bytes()).hexdigest(),
        kubeconfig=str(kubeconfig),
        nodes=[dict(name="test-node", plan=plan, expected=expected)],
    )
    path = tmp_path / "plan.json"

    def write(value=value):
        raw = json.dumps(value).encode()
        path.write_bytes(raw)
        path.chmod(0o600)
        return hashlib.sha256(raw).hexdigest()

    return SimpleNamespace(
        value=value, path=path, write=write, digest=write(), row=value["nodes"][0]
    )


def queries(monkeypatch, job, *, fault=None):
    calls = []

    def query(argv, **kwargs):
        calls.append((argv, kwargs))
        expected = job.row["expected"]
        if "whoami" in argv:
            out = json.dumps(
                dict(
                    status=dict(
                        userInfo=dict(
                            username="wrong" if fault == "subject" else expected["executor_subject"]
                        )
                    )
                )
            )
        else:
            rows = [
                ["Node", job.row["name"], expected["node_uid"], expected["boot_id"], ""],
                ["Namespace", expected["namespace"], expected["namespace_uid"], "", ""],
                ["Namespace", "kube-system", expected["cluster_uid"], "", ""],
            ]
            if fault in {"node", "namespace", "cluster"}:
                rows[{"node": 0, "namespace": 1, "cluster": 2}[fault]][2] = str(uuid4())
            elif fault == "boot":
                rows[0][3] = str(uuid4())
            elif fault == "deleted":
                rows[0][4] = "TEST-deleted"
            elif fault == "duplicate":
                rows[2] = rows[1]
            out = "".join("\t".join(row) + "\n" for row in rows)
            if fault == "credentials":
                credentials = Path(job.value["kubeconfig"])
                before = credentials.stat()
                credentials.write_text("X" * before.st_size)
                os.utime(credentials, ns=(before.st_atime_ns, before.st_mtime_ns))
        return SimpleNamespace(
            returncode=1 if fault == "query" else 0,
            stdout=out.encode(),
            stderr=b"TEST-secret-error-never-print",
        )

    monkeypatch.setattr(module, "_query", query)
    return calls


def native_row(job):
    row = copy.deepcopy(job.row)
    row["plan"]["attempt_id"] = str(uuid4())
    row["expected"].update(
        attempt_id=row["plan"]["attempt_id"],
        namespace="test-native",
        namespace_uid=str(uuid4()),
        executor_subject="system:serviceaccount:test-native:agent-execution",
    )
    return row


def test_native_row_rechecks_original_management_identity_without_impersonation(job, monkeypatch):
    calls = queries(monkeypatch, job)
    current = module.Current(job.path, job.digest)
    row = native_row(job)
    with pytest.raises(ValueError):
        current(row)  # Reproduce the old direct wiring failure, before any GET.
    assert calls == []
    before = json.dumps(row, sort_keys=True)
    assert current.native_current(row) is True and len(calls) == 2
    assert json.dumps(row, sort_keys=True) == before
    assert "namespace/" + job.row["expected"]["namespace"] in calls[1][0]
    assert "namespace/test-native" not in calls[1][0]
    assert not any("--as" in arg or "--token" in arg for argv, _ in calls for arg in argv)
    assert all(not value for value in module.AUTHORITY.values())


@pytest.mark.parametrize(
    "fault",
    [
        "host",
        "prefix",
        "manifest_sha256",
        "name",
        "node_uid",
        "boot_id",
        "cluster_uid",
        "attempt_id",
        "namespace_uid",
        "namespace",
        "executor_subject",
        "extra",
    ],
)
def test_native_management_binding_rejects_mismatch_before_live_queries(job, monkeypatch, fault):
    calls = queries(monkeypatch, job)
    current = module.Current(job.path, job.digest)
    row = native_row(job)
    if fault in {"host", "prefix", "manifest_sha256"}:
        row["plan"][fault] = {
            "host": "192.0.2.99",
            "prefix": "/var/lib/gpu-platform/runtime-pilot-other",
            "manifest_sha256": "b" * 64,
        }[fault]
    elif fault == "name":
        row["name"] = "other-node"
    elif fault == "extra":
        row["expected"]["approved"] = True
    elif fault == "namespace":
        row["expected"][fault] = "kube-system"
    elif fault == "executor_subject":
        row["expected"][fault] = ""
    else:
        row["expected"][fault] = "invalid" if fault == "namespace_uid" else str(uuid4())
    with pytest.raises((ValueError, ProtocolError)):
        current.native_current(row)
    assert calls == []


@pytest.mark.parametrize(
    "fault", ["subject", "node", "namespace", "cluster", "boot", "query", "credentials"]
)
def test_native_management_binding_keeps_live_revocation_and_credential_checks(
    job, monkeypatch, fault
):
    queries(monkeypatch, job, fault=fault)
    current = module.Current(job.path, job.digest)
    with pytest.raises(ValueError):
        current.native_current(native_row(job))


def test_native_row_mutation_during_live_query_is_rejected(job, monkeypatch):
    queries(monkeypatch, job)
    query = module._query
    row = native_row(job)

    def mutate(*args, **kwargs):
        result = query(*args, **kwargs)
        row["expected"]["namespace_uid"] = str(uuid4())
        return result

    monkeypatch.setattr(module, "_query", mutate)
    current = module.Current(job.path, job.digest)
    with pytest.raises(ValueError):
        current.native_current(row)


def test_load_and_validate_only_live_metadata_without_ssh_or_output_directory(
    job, tmp_path, monkeypatch, capsys
):
    calls = queries(monkeypatch, job)
    monkeypatch.setattr(
        module, "_transport", lambda *args, **kwargs: pytest.fail("SSH not allowed")
    )
    directory = tmp_path / "no-created-output"
    assert (
        module.main(
            [
                "--plan",
                str(job.path),
                "--plan-sha256",
                job.digest,
                "--validate-only",
                "--directory",
                str(directory),
            ]
        )
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    assert result["state"] == "CurrentPlanChecked" and not result["SSH_launched"]
    assert not directory.exists() and len(calls) == 2
    assert all("--request-timeout=10s" in argv for argv, _ in calls)
    assert all("--cache-dir=" + str(job.path.parent / "kubectl-cache") in argv for argv, _ in calls)
    assert stat_mode(job.path.parent / "kubectl-cache") == 0o700
    assert not any(
        word in {"exec", "secret", "apply", "delete"} for argv, _ in calls for word in argv
    )
    assert all(value is False for value in module.AUTHORITY.values())


@pytest.mark.parametrize(
    "fault",
    [
        "subject",
        "node",
        "namespace",
        "cluster",
        "boot",
        "deleted",
        "duplicate",
        "query",
        "credentials",
    ],
)
def test_live_identity_failure_before_any_remote_effect(job, monkeypatch, capsys, fault):
    queries(monkeypatch, job, fault=fault)
    monkeypatch.setattr(
        module, "_transport", lambda *args, **kwargs: pytest.fail("SSH not allowed")
    )
    assert (
        module.main(["--plan", str(job.path), "--plan-sha256", job.digest, "--validate-only"]) == 2
    )
    output = capsys.readouterr().out
    assert "TEST-secret-error" not in output and json.loads(output)["state"] == "Rejected"


@pytest.mark.parametrize(
    "fault",
    [
        "digest",
        "public",
        "symlink",
        "hardlink",
        "oversize",
        "duplicate-json",
        "nan",
        "unknown",
        "root",
        "bad-uuid",
        "duplicate-node",
        "same-namespace",
    ],
)
def test_untrusted_plan_rejected_without_query_or_ssh(job, monkeypatch, fault):
    monkeypatch.setattr(module, "_query", lambda *args, **kwargs: pytest.fail("no query"))
    path, digest = job.path, job.digest
    if fault == "digest":
        digest = "0" * 64
    elif fault == "public":
        path.chmod(0o644)
    elif fault == "symlink":
        path = path.with_name("link")
        path.symlink_to(job.path)
    elif fault == "hardlink":
        os.link(path, path.with_name("second"))
    elif fault in {"oversize", "duplicate-json", "nan"}:
        raw = {
            "oversize": b"x" * 65537,
            "duplicate-json": b'{"profile":1,"profile":2}',
            "nan": b'{"profile":NaN}',
        }[fault]
        path.write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
    else:
        if fault == "unknown":
            job.value["command"] = "TEST-never-run"
        elif fault == "root":
            job.row["plan"].update(user="root", sudo=False)
        elif fault == "bad-uuid":
            job.row["expected"]["node_uid"] = "not-uuid"
        elif fault == "duplicate-node":
            job.value["nodes"].append(job.row)
        else:
            job.row["expected"]["namespace"] = "kube-system"
        digest = job.write()
    with pytest.raises((ValueError, OSError, ProtocolError)):
        module.read_plan(path, digest)


@pytest.mark.parametrize("field", ["namespace_uid", "executor_subject", "plan-file"])
def test_current_guard_detects_plan_drift(job, monkeypatch, field):
    queries(monkeypatch, job)
    current = module.Current(job.path, job.digest)
    if field == "plan-file":
        job.row["expected"]["namespace_uid"] = str(uuid4())
        job.write()
    else:
        current.value["nodes"][0]["expected"][field] = str(uuid4())
    with pytest.raises(ValueError):
        current(current.value["nodes"][0])


@pytest.mark.parametrize("fault", ["symlink", "public", "replaced"])
def test_cache_is_private_local_non_authority_not_an_unmanaged_worktree_write(
    job, monkeypatch, fault
):
    queries(monkeypatch, job)
    cache = job.path.parent / "kubectl-cache"
    if fault == "symlink":
        cache.symlink_to(job.path.parent, target_is_directory=True)
    elif fault == "public":
        cache.mkdir(mode=0o755)
        cache.chmod(0o755)  # Explicit fault even under the runner's private umask.
    else:
        current = module.Current(job.path, job.digest)
        cache.rename(cache.with_name("old-cache"))
        cache.mkdir(mode=0o700)
        with pytest.raises(ValueError):
            current(job.row)
        return
    with pytest.raises(ValueError):
        module.Current(job.path, job.digest)


@pytest.fixture
def cpu_transport(job, tmp_path, monkeypatch):
    actual = subprocess.Popen
    children, owners, passwords = [], [], []
    mode = ["normal"]

    def transport(*args, **kwargs):
        owner = ssh.OriginalSSHInstallerTransport(*args, **kwargs)
        owners.append(owner)
        return owner

    def spawn(argv, **kwargs):
        owner = owners[-1]
        prompt, ready = authentication.markers(owner.sudo_token)
        code = "import os,sys,time\n"
        if mode[0] == "eof":
            code += "sys.exit(1)\n"
        else:
            code += "os.write(2," + repr(prompt) + ")\n"
            code += "assert sys.stdin.buffer.readline()==b'TEST-password\\n'\n"
            if mode[0] == "second-prompt":
                code += "os.write(2," + repr(prompt) + ")\n"
            else:
                code += "time.sleep(.15)\n" if mode[0] == "pending" else ""
                code += "os.write(1," + repr(ready) + ")\n"
                if mode[0] == "unexpected":
                    code += "os.write(1,b'TEST-private-unexpected'*10000)\n"
            code += (
                "assert sys.stdin.buffer.read()==b''\nsys.exit("
                + ("0" if mode[0] == "exit0" else "1")
                + ")"
            )
        child = actual([sys.executable, "-I", "-B", "-u", "-c", code], **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(module, "_transport", transport)
    monkeypatch.setattr(ssh, "_spawn", spawn)
    monkeypatch.setattr(
        module, "terminal_password", lambda prompt: passwords.append(prompt) or "TEST-password"
    )
    poll = authentication.SudoAuthentication.poll
    monkeypatch.setattr(
        authentication.SudoAuthentication,
        "poll",
        lambda self, **kwargs: poll(self, timeout=0.04 if mode[0] == "pending" else 3),
    )
    yield SimpleNamespace(children=children, owners=owners, passwords=passwords, mode=mode)
    for child in children:
        assert child.poll() is not None  # Caller checked same child; no fixture kill/retry.


@pytest.mark.parametrize(
    "mode", ["normal", "pending", "second-prompt", "eof", "unexpected", "exit0"]
)
def test_same_original_child_no_bootstrap_and_no_secret_output(
    job, tmp_path, cpu_transport, capsys, mode
):
    cpu_transport.mode[0] = mode
    result = module.check_node(job.row, lambda row: True, tmp_path / "check")
    output = capsys.readouterr().out
    assert "TEST-password" not in output and "TEST-private-unexpected" not in output
    assert len(cpu_transport.children) == 1 and len(cpu_transport.passwords) <= 1
    owner = cpu_transport.owners[0]
    assert owner.startup is None or not owner.startup.write_attempted
    assert (owner.directory / "stderr.private.log").read_bytes() == b""
    assert all(result[key] is False for key in module.AUTHORITY)
    assert result["state"] == (
        "AuthenticatedNoBootstrap" if mode in {"normal", "pending"} else "Rejected"
    )


def test_same_output_directory_cannot_relaunch(job, tmp_path, cpu_transport):
    path = tmp_path / "check"
    assert module.check_node(job.row, lambda row: True, path)["state"] == "AuthenticatedNoBootstrap"
    with pytest.raises(FileExistsError):
        module.check_node(job.row, lambda row: True, path)
    assert len(cpu_transport.children) == 1


def test_subject_revoked_during_password_never_sends_bootstrap(
    job, tmp_path, cpu_transport, monkeypatch
):
    allowed = [True]

    def password(prompt):
        allowed[0] = False
        return "TEST-password"

    monkeypatch.setattr(module, "terminal_password", password)
    result = module.check_node(job.row, lambda row: allowed[0], tmp_path / "check")
    assert result["state"] == "Rejected" and len(cpu_transport.children) == 1
    assert cpu_transport.owners[0].startup is None


def test_main_saves_single_use_intent_results_and_stops_on_failed_node(
    job, tmp_path, cpu_transport, monkeypatch, capsys
):
    queries(monkeypatch, job)

    class TTY:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def isatty(self):
            return True

    monkeypatch.setattr(module, "open", lambda *args: TTY(), raising=False)
    directory = tmp_path / "run"
    argv = ["--plan", str(job.path), "--plan-sha256", job.digest, "--directory", str(directory)]
    assert module.main(argv) == 0
    result = json.loads((directory / "result.json").read_bytes())
    assert result["all_nodes_authenticated_no_bootstrap"]
    assert stat_mode(directory) == 0o700
    assert all(stat_mode(path) == 0o600 for path in directory.glob("*.json"))
    assert module.main(argv) == 2 and len(cpu_transport.children) == 1
    assert "TEST-password" not in capsys.readouterr().out


def stat_mode(path):
    return path.stat().st_mode & 0o777
