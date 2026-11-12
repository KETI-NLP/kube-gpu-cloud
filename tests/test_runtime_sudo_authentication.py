"""CPU pipes only: these tests are NOT actual sudo/SSH/GPU acceptance."""

import hashlib
import io
import json
import os
import select
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from scripts import runtime_ssh_installer_transport as transport
from scripts import runtime_sudo_authentication as module

TOKEN = "a" * 32
PROMPT, READY = module.markers(TOKEN)


@pytest.fixture
def processes():
    children = []

    def make(code):
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-u", "-c", code],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
        )
        children.append(child)
        return child

    yield make
    for child in children:
        if not child.stdin.closed:
            child.stdin.close()
        child.wait(timeout=5)
        child.stdout.close()
        child.stderr.close()


def gate(child, reader=lambda _: "TEST-password", current=lambda: True):
    return module.SudoAuthentication(child, TOKEN, reader, current)


def script(body):
    return "import os,sys,time\nprompt=" + repr(PROMPT) + "\nready=" + repr(READY) + "\n" + body


def test_split_prompt_password_once_and_no_read_ahead(processes):
    calls = []
    child = processes(
        script(
            "os.write(2,prompt[:5]);time.sleep(.02);os.write(2,prompt[5:])\n"
            "assert sys.stdin.buffer.readline()==b'TEST-password\\n'\n"
            "os.write(1,ready+b'NEXT-INSTALLER-LINE\\n')\n"
            "sys.stdin.buffer.read()"
        )
    )
    auth = gate(child, lambda prompt: calls.append(prompt) or "TEST-password")
    assert auth.poll(timeout=3) and auth.ready and auth.prompt_seen
    assert auth.poll(timeout=3) and len(calls) == 1
    assert child.stdout.readline() == b"NEXT-INSTALLER-LINE\n"
    assert not auth.diagnostic
    # The TEST peer code itself includes a literal expected password in argv;
    # check only controller state, not that artificial child argv literal.
    assert all(
        "TEST-password" not in repr(value)
        for key, value in vars(auth).items()
        if key not in {"child", "policy"}
    )


def test_nopasswd_ready_never_sends_unsolicited_password(processes):
    child = processes(script("os.write(1,ready)\nsys.stdin.buffer.read()"))
    auth = gate(child, lambda _: pytest.fail("must not ask without challenge"))
    assert auth.poll(timeout=3) and not auth.prompt_seen
    assert not auth.output.endswith(b"TEST-password")


def test_complete_ready_does_not_recheck_live_API_for_each_character(processes):
    child = processes(script("os.write(1,ready+b'NEXT\\n')\nsys.stdin.buffer.read()"))
    calls = []
    auth = gate(child, current=lambda: calls.append(1) or True)
    assert auth.poll(timeout=3)
    assert len(calls) <= 4
    assert child.stdout.readline() == b"NEXT\n"


@pytest.mark.parametrize("offset", [0, 10, 40])
def test_timeout_resumes_same_handshake_without_resending(processes, offset):
    child = processes(
        script(
            "os.write(2,prompt)\nassert sys.stdin.buffer.readline()==b'TEST-password\\n'\n"
            f"os.write(1,ready[:{offset}]);time.sleep(.2);os.write(1,ready[{offset}:])\n"
            "sys.stdin.buffer.read()"
        )
    )
    calls = []
    auth = gate(child, lambda _: calls.append(1) or "TEST-password")
    with pytest.raises(TimeoutError, match="Pending"):
        auth.poll(timeout=0.08)
    assert not auth.ready and not auth.rejected
    assert auth.poll(timeout=3) and calls == [1]


@pytest.mark.parametrize("suffix", ["second-prompt", "wrong-ready", "eof", "flood"])
def test_auth_failure_no_retry_or_bootstrap(processes, suffix):
    tail = {
        "second-prompt": "os.write(2,prompt)\nsys.stdin.buffer.read()",
        "wrong-ready": "os.write(1,b'WRONG\\n')\nsys.stdin.buffer.read()",
        "eof": "sys.exit(1)",
        "flood": "os.write(2,b'x'*65537)\nsys.stdin.buffer.read()",
    }[suffix]
    child = processes(
        script(
            "os.write(2,prompt)\nassert sys.stdin.buffer.readline()==b'TEST-password\\n'\n" + tail
        )
    )
    calls = []
    auth = gate(child, lambda _: calls.append(1) or "TEST-password")
    with pytest.raises(ValueError, match="Rejected"):
        auth.poll(timeout=3)
    assert auth.rejected and calls == [1] and not auth.ready
    with pytest.raises(ValueError):
        auth.poll(timeout=3)


@pytest.mark.parametrize("secret", ["", "a\nb", "a\rb", "a\x00b", "a" * 1025, None, b"bytes"])
def test_invalid_password_never_written(processes, secret):
    child = processes(script("os.write(2,prompt)\nassert sys.stdin.buffer.read()==b''"))
    auth = gate(child, lambda _: secret)
    with pytest.raises(ValueError, match="Rejected"):
        auth.poll(timeout=3)
    child.stdin.close()
    assert child.wait(timeout=3) == 0


@pytest.mark.parametrize("error_type", [RuntimeError, TimeoutError, KeyboardInterrupt])
def test_reader_error_redacts_secret(processes, error_type):
    child = processes(script("os.write(2,prompt)\nsys.stdin.buffer.read()"))

    def fail(_):
        raise error_type("TEST-password must not escape")

    with pytest.raises(ValueError) as error:
        gate(child, fail).poll(timeout=3)
    assert "TEST-password" not in str(error.value)


def test_revocation_while_operator_types_denies_password_write(processes):
    child = processes(script("os.write(2,prompt)\nassert sys.stdin.buffer.read()==b''"))
    allowed = [True]

    def read(_):
        allowed[0] = False
        return "TEST-password"

    auth = gate(child, read, lambda: allowed[0])
    with pytest.raises(ValueError):
        auth.poll(timeout=3)
    child.stdin.close()
    assert child.wait(timeout=3) == 0


@pytest.mark.parametrize(
    "mutation",
    ["callback", "current", "prompt", "child-args", "child-stdin", "child-stdout", "child-stderr"],
)
def test_policy_drift_before_prompt_rejected(processes, mutation):
    child = processes(script("os.write(2,prompt)\nsys.stdin.buffer.read()"))
    auth = gate(child)
    if mutation == "callback":
        auth.password_reader = lambda _: "another"
    elif mutation == "current":
        auth.check_current = lambda: True
    elif mutation == "prompt":
        auth.prompt = b"other"
    elif mutation == "child-args":
        child.args = ["other"]
    else:
        setattr(child, mutation.removeprefix("child-"), None)
    try:
        with pytest.raises(ValueError):
            auth.poll(timeout=3)
    finally:
        child.stdin, child.stdout, child.stderr = auth.stdin, auth.stdout, auth.stderr
    assert not auth.prompt_seen


def test_other_thread_cannot_consume_prompt(processes):
    child = processes(script("os.write(2,prompt)\nsys.stdin.buffer.read()"))
    auth = gate(child)
    failures = []

    def run():
        try:
            auth.poll(timeout=3)
        except ValueError:
            failures.append(True)

    thread = threading.Thread(target=run)
    thread.start()
    thread.join(timeout=3)
    assert failures == [True] and not auth.prompt_seen


def test_terminal_reader_refuses_redirected_input(monkeypatch, tmp_path):
    path = tmp_path / "not-a-tty"
    path.write_text("TEST redirect")
    monkeypatch.setattr(module, "open", lambda *args: path.open("r+"), raising=False)
    monkeypatch.setattr(module.getpass, "getpass", lambda *args, **kwargs: pytest.fail("fallback"))
    with pytest.raises(ValueError):
        module.terminal_password("TEST")


def test_terminal_echo_failure_never_falls_back(monkeypatch):
    class Terminal:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def isatty(self):
            return True

    def fallback(*args, **kwargs):
        import warnings

        warnings.warn(
            "TEST echo could not be disabled", module.getpass.GetPassWarning, stacklevel=2
        )
        pytest.fail("must stop before insecure fallback")

    monkeypatch.setattr(module, "open", lambda *args: Terminal(), raising=False)
    monkeypatch.setattr(module.getpass, "getpass", fallback)
    with pytest.raises(module.getpass.GetPassWarning):
        module.terminal_password("TEST")


def test_real_operator_terminal_hides_password_and_restores_echo():
    import termios

    master, slave = os.openpty()
    secret = b"TEST-only-terminal-password"
    code = (
        "import os,sys,fcntl,termios,runpy,hashlib\nos.setsid()\n"
        "fd=os.open(sys.argv[1],os.O_RDWR)\nfcntl.ioctl(fd,termios.TIOCSCTTY,0)\n"
        "read=runpy.run_path(sys.argv[2])['terminal_password']\n"
        "value=read('TEST-terminal-prompt: ')\n"
        "print(hashlib.sha256(value.encode()).hexdigest(),flush=True)"
    )
    child = subprocess.Popen(
        [sys.executable, "-I", "-B", "-u", "-c", code, os.ttyname(slave), module.__file__],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    observed = bytearray()
    try:
        while b"TEST-terminal-prompt: " not in observed:
            assert select.select([master], [], [], 5)[0]
            observed.extend(os.read(master, 4096))
        assert not termios.tcgetattr(slave)[3] & termios.ECHO
        os.write(master, secret + b"\n")
        stdout, stderr = child.communicate(timeout=5)
        assert child.returncode == 0 and not stderr
        assert stdout.strip().decode() == hashlib.sha256(secret).hexdigest()
        while select.select([master], [], [], 0)[0]:
            observed.extend(os.read(master, 4096))
        assert secret not in observed
        assert termios.tcgetattr(slave)[3] & termios.ECHO
    finally:
        os.close(master)
        os.close(slave)
        if child.poll() is None:
            child.wait(timeout=5)


@pytest.fixture
def plan(tmp_path):
    key, hosts = tmp_path / "key", tmp_path / "hosts"
    key.write_text("TEST not a credential")
    key.chmod(0o600)
    hosts.write_text("TEST pinned host key")
    return dict(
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
        boot_id=str(uuid4()),
        attempt_id=str(uuid4()),
    )


def test_explicit_mode_only_sudo_prompt_not_ssh_password_or_remote_tty(plan):
    argv, _, _ = transport.command(plan, sudo_token=TOKEN)
    assert argv[-1].startswith("/usr/bin/sudo -k -S -p GP_SUDO_" + TOKEN + ": -- ")
    assert "PasswordAuthentication=no" in argv and "RequestTTY=no" in argv
    assert "TEST-password" not in repr(argv)
    plan.update(user="root", sudo=False)
    with pytest.raises(ValueError):
        transport.command(plan, sudo_token=TOKEN)


@pytest.mark.parametrize("mode", ["normal", "pending", "revoked", "expected-drift", "gate-drift"])
def test_transport_original_startup_only_after_authenticated_ready(
    plan, tmp_path, monkeypatch, mode
):
    children = []
    calls = []
    actual = subprocess.Popen

    def launch(argv, **kwargs):
        token = owner.sudo_token
        prompt, ready = module.markers(token)
        code = (
            "import os,sys,time\nos.write(2," + repr(prompt) + ")\n"
            "assert sys.stdin.buffer.readline()==b'TEST-password\\n'\n"
            + ("time.sleep(.2)\n" if mode != "normal" else "")
            + "os.write(1,"
            + repr(ready)
            + ")\nsys.stdin.buffer.read()"
        )
        child = actual([sys.executable, "-I", "-B", "-u", "-c", code], **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(transport, "_spawn", launch)
    access = [True]
    owner = transport.OriginalSSHInstallerTransport(
        plan,
        lambda: access[0],
        tmp_path / "evidence",
        sudo_password_reader=lambda _: calls.append(1) or "TEST-password",
    )
    expected = dict(
        cluster_uid=str(uuid4()),
        node_uid=str(uuid4()),
        boot_id=plan["boot_id"],
        namespace="TEST",
        namespace_uid=str(uuid4()),
        executor_subject="TEST",
        attempt_id=plan["attempt_id"],
    )
    try:
        if mode == "normal":
            startup = owner.launch_once(lambda: None, expected, timeout=3)
        else:
            with pytest.raises(TimeoutError):
                owner.launch_once(lambda: None, expected, timeout=0.08)
            assert owner.startup is None and len(children) == 1
            if mode == "revoked":
                access[0] = False
            elif mode == "expected-drift":
                owner.startup_inputs[1]["node_uid"] = str(uuid4())
            elif mode == "gate-drift":
                owner.authentication = object()
            if mode != "pending":
                with pytest.raises(ValueError):
                    owner.finish_authentication(timeout=3)
                assert owner.startup is None
                return
            startup = owner.finish_authentication(timeout=3)
        assert startup.port.child is owner.child and calls == [1] and len(children) == 1
        assert startup.credential_stage == owner.remote["stage"]
        intent = json.loads((owner.directory / "launch-intent.json").read_bytes())
        assert intent["interactive_sudo"] and not intent["credentials_recorded"]
        assert b"TEST-password" not in (owner.directory / "launch-intent.json").read_bytes()
        assert (owner.directory / "stderr.private.log").read_bytes() == b""
        with pytest.raises(ValueError):
            owner.launch_once(lambda: None, expected)
        with pytest.raises(ValueError):
            owner.finish_authentication()
    finally:
        if owner.child:
            owner.child.stdin.close()
            owner.child.wait(timeout=3)
            if isinstance(owner.authentication, module.SudoAuthentication):
                if owner.authentication.drainer is not None:
                    owner.authentication.drainer.join(timeout=3)
            owner.child.stdout.close()
            owner.child.stderr.close()


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "root",
        "boot",
        "namespace",
        "cgroup",
        "python",
        "manifest",
        "session",
        "stage",
        "token",
    ],
)
def test_remote_ready_only_after_host_checks_before_child_or_stage(monkeypatch, fault):
    from scripts import runtime_retained_installer_stream as retained

    config = dict(
        boot_id=str(uuid4()),
        prefix="/var/lib/gpu-platform/runtime-pilot-TEST",
        manifest_sha256=hashlib.sha256(b"TEST-manifest").hexdigest(),
        session="/var/lib/gpu-platform/runtime-pilot-TEST/state/session-TEST",
        stage="/run/gp-original-ssh-stage-TEST",
    )
    if fault in {"session", "stage"}:
        config[fault] = "/tmp/not-approved"
    stdout = io.BytesIO()
    stores = []
    real_stat = os.stat

    def stat(path, *args, **kwargs):
        if str(path) in {"/proc/self/ns/pid", "/proc/1/ns/pid"}:
            return SimpleNamespace(
                st_dev=1, st_ino=2 if fault == "namespace" and str(path) == "/proc/1/ns/pid" else 1
            )
        return real_stat(path, *args, **kwargs)

    def text(path, *args, **kwargs):
        assert str(path) in {"/proc/sys/kernel/random/boot_id", "/proc/self/cgroup"}
        if str(path).endswith("boot_id"):
            return "wrong-boot" if fault == "boot" else config["boot_id"]
        return "kubepods" if fault == "cgroup" else "0::/system.slice/sshd"

    def store(path):
        stores.append(path)
        raise RuntimeError("TEST-stop-before-any-write-or-child")

    with monkeypatch.context() as patch:
        patch.setattr(retained.os, "getuid", lambda: 1000 if fault == "root" else 0)
        patch.setattr(retained.os, "geteuid", lambda: 0)
        patch.setattr(retained.os, "getgid", lambda: 0)
        patch.setattr(retained.os, "stat", stat)
        patch.setattr(retained.Path, "read_text", text)
        patch.setattr(
            retained.Path,
            "read_bytes",
            lambda _: b"wrong" if fault == "manifest" else b"TEST-manifest",
        )
        patch.setattr(
            retained.sys,
            "prefix",
            "/tmp/not-python" if fault == "python" else config["prefix"] + "/python",
        )
        patch.setattr(retained.sys, "stdout", SimpleNamespace(buffer=stdout))
        patch.setattr(retained.signal, "signal", lambda *args: None)
        patch.setattr(retained, "ReplyStore", store)
        with pytest.raises(RuntimeError if fault is None else ValueError):
            retained.remote_main(
                config, "TEST-never-run", authentication_token="bad" if fault == "token" else TOKEN
            )
    assert stdout.getvalue() == (READY if fault is None else b"")
    assert bool(stores) is (fault is None)
