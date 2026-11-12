"""Failure reporting and whole CLI CPU fixtures, never actual sudo or nodes."""

import errno
import inspect
import io
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_kubelet_ssh_survival import cpu as cpu_fixture
from test_kubelet_ssh_survival import echo_code, target

from scripts import check_kubelet_ssh_survival as cli
from scripts import runtime_retained_installer_stream as retained
from scripts import runtime_ssh_installer_transport as ssh
from scripts import runtime_sudo_authentication as auth
from scripts.runtime_kubelet_control_session import KubeletControlSession

SECRET = "TEST-sensitive-credential-never-serialize"


@pytest.fixture
def cpu(tmp_path):
    yield from cpu_fixture.__wrapped__(tmp_path)


@pytest.mark.parametrize(
    "error,kind,number",
    [
        (ValueError(SECRET), "ValidationRejected", None),
        (OSError(errno.EAGAIN, SECRET, SECRET), "OSFailure", errno.EAGAIN),
        (TimeoutError(SECRET), "ObservationTimeout", None),
        (EOFError(SECRET), "OriginalStreamEnded", None),
        (KeyboardInterrupt(SECRET), "OperatorInterrupted", None),
        (RuntimeError(SECRET), "InternalFailure", None),
    ],
)
def test_failure_error_message_filename_and_args_never_serialized(error, kind, number):
    progress = cli.Progress()
    progress.node = "test-node"
    progress.at("LaunchOrAuthenticate")
    report = cli.failure_report(error, progress)
    assert report["error_kind"] == kind and report["OS_errno"] == number
    assert report["phase"] == "LaunchOrAuthenticate" and report["node"] == "test-node"
    assert report["kubelet_signal_delivery"] == "NotRequestedForThisNode"
    assert SECRET not in json.dumps(report)


def test_unrecognized_phase_node_and_auth_text_not_exposed(cpu):
    child = cpu("import sys;sys.stdin.buffer.read()")
    gate = auth.SudoAuthentication(child, "a" * 32, lambda _: SECRET, lambda: True)
    gate.diagnostic.extend(SECRET.encode())
    gate.output.extend(SECRET.encode())
    gate.checkpoint = SECRET
    gate.diagnostic_tags.update({SECRET, "SudoPolicyDenied"})
    progress = cli.Progress()
    progress.phase = progress.node = SECRET
    progress.owner = SimpleNamespace(child=child, authentication=gate)
    report = cli.failure_report(ValueError(SECRET), progress)
    assert report["phase"] == "Unknown" and report["node"] is None
    assert report["original_Popen_returned"] and report["SSH_exit_code_observed"] is None
    assert report["authentication"]["checkpoint"] == "Unknown"
    assert report["authentication"]["diagnostic_tags"] == ["SudoPolicyDenied"]
    assert SECRET not in json.dumps(report)


@pytest.mark.parametrize(
    "label,raw",
    [
        ("SSHAuthenticationDenied", b"Permission denied"),
        ("SSHHostKeyRejected", b"REMOTE HOST IDENTIFICATION HAS CHANGED"),
        ("SSHConnectionFailed", b"Connection refused"),
        ("SudoPasswordRequired", b"no password was provided"),
        ("SudoPolicyDenied", b"not allowed to execute"),
        ("SudoTerminalRequired", b"a terminal is required"),
    ],
)
def test_only_allowlisted_stderr_tags_survive_split_messages(cpu, label, raw):
    child = cpu("import sys;sys.stdin.buffer.read()")
    gate = auth.SudoAuthentication(child, "a" * 32, lambda _: SECRET, lambda: True)
    gate._diagnostics(SECRET.encode() + b" " + raw[:5])
    gate._diagnostics(raw[5:])
    snapshot = gate.failure_snapshot()
    assert snapshot["diagnostic_tags"] == [label]
    assert not snapshot["prompt_seen"] and not snapshot["root_ready_seen"]
    assert SECRET not in json.dumps(snapshot)


class TTY(io.StringIO):
    def isatty(self):
        return True


@pytest.fixture
def job(tmp_path, monkeypatch):
    tmp_path.chmod(0o700)
    row = dict(name="test-node", plan={}, expected={})
    current = SimpleNamespace(value=dict(nodes=[row]))

    class Current:
        value = current.value

        def __call__(self, _):
            return True

    monkeypatch.setattr(cli, "Current", lambda *_: Current())
    monkeypatch.setattr(cli, "read_targets", lambda *_: {"test-node": target()})
    monkeypatch.setattr(cli, "ready", lambda *_: None)
    monkeypatch.setattr(cli, "open", lambda *args: TTY(), raising=False)
    output = tmp_path / "output"
    argv = [
        "--plan",
        str(tmp_path / "plan.json"),
        "--plan-sha256",
        "a" * 64,
        "--targets",
        str(tmp_path / "targets.json"),
        "--targets-sha256",
        "b" * 64,
        "--directory",
        str(output),
    ]
    return SimpleNamespace(row=row, directory=output, argv=argv, owners=[])


def install_owner(monkeypatch, job, mode):
    class Owner:
        def __init__(self, plan, current, directory, **kwargs):
            assert kwargs["purpose"] == "kubelet-control"
            self.child = self.authentication = None
            self.directory = Path(directory)
            self.remote = {"session": "TEST-private-session"}
            job.owners.append(self)
            if mode == "construct":
                raise OSError(errno.EACCES, SECRET, SECRET)
            cli.create_directory(self.directory)
            self.evidence_pin = cli.directory_pin(self.directory)

        def current(self):
            if mode == "before-command" and (self.directory / "held.json").exists():
                raise ValueError(SECRET)
            return True

        def launch_once(self, *_, **kwargs):
            if mode == "launch":
                raise OSError(errno.EAGAIN, SECRET)
            if mode == "authentication":
                code = "import sys;sys.stdin.buffer.read()"
            else:
                code = (
                    inspect.getsource(retained)
                    + "\ns=ReplyStore(sys.argv[1]);c=subprocess.Popen([sys.executable,'-I','-B','-u','-c',sys.argv[2]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=sys.stderr,bufsize=0);status=relay(c,sys.stdin.buffer,sys.stdout.buffer,s)\nif status: raise SystemExit(status)\n"
                    + ssh.control_terminal_footer(str(self.directory / "store"))
                )
            self.child = subprocess.Popen(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-u",
                    "-c",
                    code,
                    str(self.directory / "store"),
                    echo_code(),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
            )
            if mode == "authentication":
                self.authentication = auth.SudoAuthentication(
                    self.child, "a" * 32, lambda _: SECRET, lambda: True
                )
                self.authentication.checkpoint = "ReadingAuthenticationStderr"
                self.authentication.rejected = True
                self.authentication.diagnostic.extend(SECRET.encode())
                raise ValueError(SECRET)
            value = KubeletControlSession(self.child, self.current, timeout=3)
            if mode == "held-eof":
                monkeypatch.setattr(
                    value, "receive", lambda: (_ for _ in ()).throw(EOFError(SECRET))
                )
            if mode == "command-write":
                original = value.send

                def send(item):
                    if "operation" in item:
                        raise OSError(errno.EPIPE, SECRET)
                    return original(item)

                monkeypatch.setattr(value, "send", send)
            return value

    monkeypatch.setattr(cli, "OriginalSSHInstallerTransport", Owner)


@pytest.mark.parametrize(
    "mode,phase,attempted",
    [
        ("construct", "ConstructTransport", False),
        ("launch", "LaunchOrAuthenticate", False),
        ("authentication", "LaunchOrAuthenticate", False),
        ("held-eof", "ReceiveHeld", False),
        ("held-save", "PersistHeld", False),
        ("before-command", "CheckBeforeCommand", False),
        ("command-write", "SendControlCommand", True),
    ],
)
def test_whole_cli_failure_is_saved_once_no_relaunch_or_sensitive_text(
    job, monkeypatch, capsys, mode, phase, attempted
):
    install_owner(monkeypatch, job, mode)
    if mode == "held-save":
        original = cli.save

        def save(directory, name, *args):
            if name == "held.json":
                raise OSError(errno.ENOSPC, SECRET)
            return original(directory, name, *args)

        monkeypatch.setattr(cli, "save", save)
    try:
        assert cli.main(job.argv + ["--restart-kubelet-once"]) == 1
        stdout = capsys.readouterr().out
        report = json.loads(stdout)
        assert report["phase"] == phase and report["node"] == "test-node"
        assert report["kubelet_command_write_attempted"] is attempted
        assert report["kubelet_signal_delivery"] == (
            "Uncertain" if attempted else "NotRequestedForThisNode"
        )
        assert report["failure_record_saved"]
        path = job.directory / "failure.json"
        before = path.read_bytes()
        assert SECRET not in stdout and SECRET.encode() not in before
        assert path.stat().st_mode & 0o777 == 0o600
        if mode == "authentication":
            assert report["authentication"]["checkpoint"] == "ReadingAuthenticationStderr"
        assert len(job.owners) == 1
        assert cli.main(job.argv) == 1
        second = json.loads(capsys.readouterr().out)
        assert second["phase"] == "CreateOutput" and not second["failure_record_saved"]
        assert path.read_bytes() == before and len(job.owners) == 1
    finally:
        for owner in job.owners:
            if owner.child is not None:
                if not owner.child.stdin.closed:
                    owner.child.stdin.close()
                owner.child.wait(timeout=5)
                owner.child.stdout.close()
                owner.child.stderr.close()


def test_whole_cli_cpu_success_same_terminal_inventory_no_false_failure(job, monkeypatch, capsys):
    install_owner(monkeypatch, job, "normal")
    try:
        assert cli.main(job.argv) == 0
        report = json.loads(capsys.readouterr().out)
        assert (
            report["state"] == "ClosedWithoutRestart"
            and report["retained_remote_terminal_inspected"]
        )
        assert not report["GPU_invoked"] and not report["settlement_authorized"]
        assert (job.directory / "result.json").exists() and not (
            job.directory / "failure.json"
        ).exists()
        assert (job.directory / "test-node/retained-terminal.json").exists()
    finally:
        for owner in job.owners:
            if owner.child is not None:
                owner.child.wait(timeout=5)
                owner.child.stdout.close()
                owner.child.stderr.close()


def test_pre_output_exception_reports_phase_without_creating_or_logging_secrets(
    job, monkeypatch, capsys
):
    def fail(*_):
        raise OSError(errno.ENOENT, SECRET, SECRET)

    monkeypatch.setattr(cli, "Current", fail)
    assert cli.main(job.argv) == 1
    stdout = capsys.readouterr().out
    report = json.loads(stdout)
    assert report["phase"] == "LoadPlan" and report["OS_errno"] == errno.ENOENT
    assert not report["failure_record_saved"] and not job.directory.exists()
    assert SECRET not in stdout
