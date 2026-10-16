"""Real signed S1/files/flock/threads; native/driver/BPF/central positives TEST only."""

import io
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_target_driver_pins as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_target_capture_recovery as m
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.cgroup_device_link_pin import OriginalLinkPinPort
from gpu_platform_agent.runtime_gpu_current import GPUNativeInstallation
from gpu_platform_agent.runtime_permission_reader import (
    RuntimePermissionRemote,
    gpu_permission_binding,
)
from gpu_platform_agent.runtime_sandbox_current import identity_record
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_agent.systemd_private_manager import PrivateManagerPolicy
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.boundary_events import signed
from gpu_platform_evidence.runtime_permissions import CEILING

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
prepared = f.prepared
setup = f.setup
pin_setup = f.pin_setup


@pytest.fixture
def original(pin_setup, tmp_path, monkeypatch, request):
    p = pin_setup
    setup = p.setup
    journal = setup[1].handler.authority.journal
    body = bootstrap.receipt(str(journal.directory), setup[-1])
    flags = dict(now=datetime.now(UTC), fault=None, queries=[], mutation=lambda: None)

    class Wire:
        def open(self, request, timeout):
            q = json.loads(request.data)
            flags["queries"].append(q)
            result = dict(
                profile=q["profile"],
                request_sha256=digest(q),
                target_sha256=q["reference"]["target_sha256"],
                custody_sha256=q["reference"]["custody_sha256"],
                observed_at=flags["now"].isoformat(),
                permission_current=True,
                ownership_current=True,
                **CEILING,
            )
            if flags["fault"] == "denied":
                result["permission_current"] = False
            elif flags["fault"] == "nonce":
                result["request_sha256"] = "a" * 64
            elif flags["fault"] == "ceiling":
                result["execution_enabled"] = True
            elif flags["fault"] == "old":
                result["observed_at"] = (flags["now"] - timedelta(seconds=11)).isoformat()
            elif flags["fault"] == "network":
                raise OSError("TEST SECRET never print")
            flags["mutation"]()
            return io.BytesIO(canonical(result))

    remote = RuntimePermissionRemote(
        AuthorityRemote("allocation", "http://127.0.0.1", "TEST-secret", opener=Wire()),
        clock=lambda: flags["now"],
    )
    value = dict(
        profile=m.PROFILE,
        permission=dict(
            server="http://127.0.0.1",
            token_file=str(tmp_path / "unread-credential"),
        ),
    )

    def provision(node):
        # NEW TEST bootstrap at NEW prospective S1 BEFORE CaptureStart/effects.
        # Never modify a previously committed bootstrap or historical pilot raw.
        j = node.handler.authority.journal
        n = node.handler.native
        controller = replace(setup[3].creator_identity, uid=0, gid=0, parent_pid=1)
        manager = replace(controller, pid=1, parent_pid=0)
        installation = GPUNativeInstallation(
            controller,
            PrivateManagerPolicy(manager, manager.executable_sha256, "/TEST-unused-lib", "a" * 64),
            n.target,
            n.binary,
            n.binary_sha256,
            n.root,
            n.root_pin,
            n.bundle,
            n.bundle_pin,
        )
        b = deepcopy(body)
        b.update(
            directory=str(j.directory),
            directory_pin=DirectoryPin.capture(str(j.directory)).__dict__,
            original_shim=identity_record(controller),
            cri={},
            gpu_native_installation=dict(
                installation=installation.record(),
                target_sha256=n.target.sha256,
                custody_sha256=b["custody_sha256"],
                plan_sha256=b["plan_sha256"],
                worker_sha256=controller.sha256,
            ),
            gpu_permissions=gpu_permission_binding(
                n.target,
                b["custody_sha256"],
                remote,
                controller.sha256,
                n.gpu_spec.program,
            ),
        )
        raw = canonical(signed(j.key, bootstrap.DOMAIN, b))
        with bootstrap.opened(str(j.directory), directory=True) as fd:
            bootstrap.publish(fd, raw)
        value.update(directory=str(j.directory), bootstrap_sha256=digest_bytes(raw))

    p.state["before_capture"] = provision
    gen = p.start(getattr(request, "param", f.c.V2))
    capture, current_setup, counters = next(gen)
    monkeypatch.setattr(
        m.OriginalTargetTracePins,
        "_read_state",
        lambda self, fd, size, **kw: dict(
            created_entries=2,
            created_returns=2,
            destroy_entries=2,
            destroy_returns=2,
            errors=0,
            **({"captured_blocks": 2} if kw.get("captured") else {}),
            **(
                dict(deferred_entries=0, deferred_returns=0, retired_objects=2)
                if size == 88
                else {}
            ),
        ),
    )
    s = SimpleNamespace(
        p=p,
        capture=capture,
        setup=current_setup,
        counters=counters,
        value=value,
        remote=remote,
        flags=flags,
    )
    try:
        yield s
    finally:
        next(gen, None)


def digest_bytes(raw):
    import hashlib

    return hashlib.sha256(raw).hexdigest()


def release(s):
    s.original_head = s.capture.authority.journal.state()["head"]
    s.capture.close()
    s.capture.authority.close()


def reader(s):
    return m.RuntimeTargetCaptureRecovery(s.value, remote=s.remote)


def test_original_keyless_read_and_restart_preserve_raw_pins_claims_and_false_authority(
    original,
    monkeypatch,
):
    s = original
    release(s)
    n = s.setup[1].handler.native
    Path(s.setup[1].handler.native.binary).unlink()
    Path(n.bundle).rename(n.bundle + "-gone")
    Path(bootstrap.receipt(s.value["directory"], s.value["bootstrap_sha256"])["key_file"]).unlink()
    monkeypatch.setattr(bootstrap, "load", lambda *_: pytest.fail("native reconstruction"))
    db = Path(s.value["directory"], "boundary.sqlite3")
    before = db.read_bytes()
    pins = sorted((p.name, p.stat().st_ino) for p in s.p.directory.iterdir())
    for _ in range(2):
        r = reader(s)
        try:
            out = r.sample()
            assert out["counts"]["RM"]["created_entries"] == 2
            assert all(out[k] is False for k in CEILING)
            assert not out["continuity_verified"] and not out["all_target_GPU_resources_proven"]
            assert out["original_head"] == s.original_head
        finally:
            r.close()
        assert not s.setup[3].gpu_claims
    assert db.read_bytes() == before
    assert sorted((p.name, p.stat().st_ino) for p in s.p.directory.iterdir()) == pins
    assert all(q["phase"] == "Owned" and q["operation"] == "state" for q in s.flags["queries"])
    assert len({q["nonce"] for q in s.flags["queries"]}) == len(s.flags["queries"])


def test_live_writer_refused_before_credential_or_kernel_io(original, monkeypatch):
    s = original
    before = len(s.p.state["opened"])
    monkeypatch.setattr(m, "read_token", lambda *_: pytest.fail("credential before lock"))
    with pytest.raises(m.CaptureRecoveryError):
        m.RuntimeTargetCaptureRecovery(s.value)
    assert not s.flags["queries"] and len(s.p.state["opened"]) == before


def test_threads_competing_reader_and_fork_do_not_steal_or_deadlock(original):
    s = original
    release(s)
    r = reader(s)
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: r.sample(), range(8)))
        assert all(x == results[0] for x in results)
        with pytest.raises(m.CaptureRecoveryError):
            reader(s)
        pid = os.fork()
        if pid == 0:
            try:
                r.sample()
            except m.CaptureRecoveryError:
                os._exit(91)
            os._exit(92)
        assert os.waitpid(pid, 0)[1] == 91 << 8
    finally:
        r.close()


@pytest.mark.parametrize("fault", ["denied", "nonce", "ceiling", "old", "network"])
def test_current_authority_response_required_before_any_reopen(original, fault):
    s = original
    release(s)
    before = len(s.p.state["opened"])
    s.flags["fault"] = fault
    with pytest.raises(m.CaptureRecoveryError, match="^OriginalTargetCaptureReadRejected$"):
        reader(s)
    assert len(s.p.state["opened"]) == before
    s.flags["fault"] = None
    r = reader(s)  # Failed open released original lock, never repinned.
    r.close()


@pytest.mark.parametrize("loss", ["origin", "ref", "peer", "installation"])
def test_signed_identity_and_origin_checked_before_credentials(original, monkeypatch, loss):
    s = original
    release(s)
    path = Path(s.value["directory"], bootstrap.NAME)
    envelope = json.loads(path.read_bytes())
    b = envelope["body"]
    if loss == "origin":
        s.value["permission"]["server"] = "http://localhost"
    elif loss == "ref":
        b["gpu_permissions"]["reference"]["custody_sha256"] = "b" * 64
    elif loss == "peer":
        b["gpu_permissions"]["peer_sha256"] = "b" * 64
    else:
        b["gpu_native_installation"]["custody_sha256"] = "b" * 64
    if loss != "origin":
        # Explicit hostile NEW TEST signature, not changing any production raw.
        raw = canonical(signed(s.capture.authority.journal.key, bootstrap.DOMAIN, b))
        path.write_bytes(raw)
        s.value["bootstrap_sha256"] = digest_bytes(raw)
    monkeypatch.setattr(m, "read_token", lambda *_: pytest.fail("unbound credential read"))
    with pytest.raises(m.CaptureRecoveryError):
        m.RuntimeTargetCaptureRecovery(s.value)
    assert not s.flags["queries"]


@pytest.mark.parametrize("loss", ["database", "bootstrap", "sidecar", "remote", "clock"])
def test_loss_during_permission_io_yields_no_sample(original, loss):
    s = original
    release(s)
    r = reader(s)
    db = Path(s.value["directory"], "boundary.sqlite3")

    def change():
        if loss == "database":
            db.chmod(0o640)
        elif loss == "bootstrap":
            Path(s.value["directory"], bootstrap.NAME).chmod(0o640)
        elif loss == "sidecar":
            Path(str(db) + "-wal").touch(mode=0o600)
        elif loss == "remote":
            r.remote.transport.server = "http://localhost"
        else:
            s.flags["now"] -= timedelta(seconds=1)

    s.flags["mutation"] = change
    try:
        with pytest.raises(m.CaptureRecoveryError):
            r.sample()
    finally:
        r.close()


def test_revocation_after_map_read_and_failed_get_close_candidates(original, monkeypatch):
    s = original
    release(s)
    r = reader(s)
    read = m.OriginalTargetTracePins._read_state

    def revoke(*args):
        out = read(*args)
        s.flags["fault"] = "denied"
        return out

    monkeypatch.setattr(m.OriginalTargetTracePins, "_read_state", revoke)
    try:
        with pytest.raises(m.CaptureRecoveryError):
            r.sample()
    finally:
        r.close()
    assert r.retained.closed and not r.retained.cleanup_failed
    s.flags["fault"] = None
    # A missing original pin is not recreated or discovered elsewhere.
    next(iter(s.p.directory.iterdir())).unlink()
    with pytest.raises(m.CaptureRecoveryError):
        reader(s)


@pytest.mark.parametrize("loss", ["revoked", "cancelled"])
def test_get_response_followed_by_loss_closes_own_fd_and_keeps_pins(original, monkeypatch, loss):
    s = original
    release(s)
    initial = len(s.p.state["opened"])
    pins = sorted(p.name for p in s.p.directory.iterdir())
    get = OriginalLinkPinPort._object

    def cancelled(self, command, *args, **kwargs):
        result = get(self, command, *args, **kwargs)
        if loss == "revoked":
            s.flags["fault"] = "denied"
        else:

            def abort():
                raise KeyboardInterrupt("TEST cancellation SECRET")

            s.flags["mutation"] = abort
        return result

    monkeypatch.setattr(OriginalLinkPinPort, "_object", cancelled)
    with pytest.raises(m.CaptureRecoveryError):
        reader(s)
    candidates = s.p.state["opened"][initial:]
    assert len(candidates) == 1
    for fd in candidates:
        with pytest.raises(OSError):
            os.fstat(fd)
    assert sorted(p.name for p in s.p.directory.iterdir()) == pins


def test_cleanup_failure_is_sticky_but_releases_original_lock(original, monkeypatch):
    s = original
    release(s)
    r = reader(s)
    close = r.retained.close

    def failed():
        close()
        raise OSError("TEST cleanup SECRET")

    monkeypatch.setattr(r.retained, "close", failed)
    for _ in range(2):
        with pytest.raises(m.CaptureRecoveryError):
            r.close()
    assert r.closed and r.cleanup_failed
    reopened = reader(s)
    reopened.close()


@pytest.mark.parametrize(
    "before", ["GPUDriverCapturePinIntent", "GPUDriverCapturePins", "GPUDriverCaptureReady"]
)
def test_incomplete_signed_prefix_refused_before_credentials(
    original, tmp_path, monkeypatch, before
):
    from test_runtime_target_driver_capture import clone_prefix

    s = original
    j = clone_prefix(s.capture, tmp_path, before)
    b = bootstrap.receipt(s.value["directory"], s.value["bootstrap_sha256"])
    b["directory"] = str(j.directory)
    b["directory_pin"] = DirectoryPin.capture(str(j.directory)).__dict__
    raw = canonical(signed(j.key, bootstrap.DOMAIN, b))
    with bootstrap.opened(str(j.directory), directory=True) as fd:
        bootstrap.publish(fd, raw)
    j.close()
    value = s.value | dict(directory=str(j.directory), bootstrap_sha256=digest_bytes(raw))
    monkeypatch.setattr(m, "read_token", lambda *_: pytest.fail("incomplete credential read"))
    with pytest.raises(m.CaptureRecoveryError):
        m.RuntimeTargetCaptureRecovery(value)
    assert not s.flags["queries"]


def test_terminal_capture_not_resurrected_as_new_observation(original, monkeypatch):
    s = original
    s.capture.authority.gpu_allocation_issuer.allocate()
    s.capture.retain(close=True)
    release(s)
    monkeypatch.setattr(m, "read_token", lambda *_: pytest.fail("terminal credential read"))
    with pytest.raises(m.CaptureRecoveryError):
        m.RuntimeTargetCaptureRecovery(s.value)
    assert not s.flags["queries"]


@pytest.mark.parametrize(
    "value",
    [
        None,
        {},
        {"profile": m.PROFILE},
        {
            "profile": m.PROFILE,
            "directory": "/tmp/original",
            "bootstrap_sha256": "a" * 64,
            "permission": {"server": "https://example.test", "token_file": "/tmp/token"},
        },
    ],
)
def test_closed_input_before_io(value):
    with pytest.raises(m.CaptureRecoveryError):
        m.inputs(value)


def test_cli_redacts_invalid_private_input(tmp_path):
    path = tmp_path / "input.json"
    path.write_text(json.dumps({"SECRET": "do-not-leak"}))
    path.chmod(0o600)
    p = subprocess.run(
        [sys.executable, "-B", "-m", m.__name__, "--input", str(path)],
        capture_output=True,
        timeout=30,
    )
    assert p.returncode == 2 and not p.stdout
    assert p.stderr == b"OriginalTargetCaptureReadRejected\n"


def test_official_cli_success_closes_before_print_and_redacts_cleanup_failure(
    original,
    monkeypatch,
    tmp_path,
    capsys,
):
    s = original
    release(s)
    path = tmp_path / "input.json"
    path.write_bytes(canonical(s.value))
    path.chmod(0o600)
    r = reader(s)
    monkeypatch.setattr(m, "RuntimeTargetCaptureRecovery", lambda _: r)
    assert m.main(["--input", str(path)]) == 0
    out = capsys.readouterr()
    assert r.closed and not out.err
    assert json.loads(out.out)["profile"] == m.PROFILE
    assert "TEST-secret" not in out.out
    # Reuse of the closed instance is rejected without leaking old output.
    assert m.main(["--input", str(path)]) == 2
    out = capsys.readouterr()
    assert not out.out and out.err == "OriginalTargetCaptureReadRejected\n"
