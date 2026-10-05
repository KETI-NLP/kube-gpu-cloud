"""Original local kernel caller/ELF/image/journal; rights/Pod/TLS are fixtures.

No runc, container/pause, installed independent deadline, GPU or actual pilot.
"""

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from types import SimpleNamespace

import pytest
import test_runtime_cri as cri_f
import test_runtime_cri_peer as peer_f
import test_runtime_sandbox_execution as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent.runtime_cri import CRIInvocation, CRINativeOptions
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_provision import ProvisionError
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget, SandboxSpec
from gpu_platform_agent.runtime_sandbox_provision import create_sandbox
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical
from gpu_platform_evidence.boundary_events import signed
from test_workload_compiler import NOW

target = f.target
elf = cri_f.cri_elf
calls = cri_f.fixtures.native_fixture.calls


@pytest.fixture
def setup(target, tmp_path, elf, monkeypatch):
    fixture = f.setup.__wrapped__(
        target,
        tmp_path,
        elf,
        cri_options=CRINativeOptions("/run/containerd/runc/k8s.io"),
        create_dispatch=False,
    )
    s = next(fixture)
    monkeypatch.setattr(peer, "local_boot", lambda: s["target"].member.boot_id)
    key = tmp_path / "installer-key"
    key.write_bytes(bytes.fromhex(s["key"]))  # TEST key, not an authority.
    key.chmod(0o600)
    s["key_file"] = str(key)
    s["directory"] = str(tmp_path / "first-journal")
    s["kwargs"] = dict(
        cri=s["adapter"].cri,
        binary=s["options"]["binary"],
        binary_sha256=s["options"]["binary_sha256"],
        runtime_root=str(s["root"]),
        root_pin=s["options"]["root_pin"],
        bundle_pin=s["options"]["bundle_pin"],
        journal_directory=s["directory"],
        key_file=s["key_file"],
        current_reader=lambda *_: s["state"][0],
        clock=lambda: NOW,
    )
    try:
        yield s
    finally:
        for handler in s.get("handlers", []):
            handler.authority.close()
        fixture.close()


@contextmanager
def caller(s):
    argv = cri_f.args(SimpleNamespace(native=s["adapter"]))
    with peer_f.shim(argv=argv) as (process, child, prefix):
        original = peer.ShimIdentity.inspect(process.pid)
        with peer.ProcessHandle(original) as parent:
            with peer.ProcessHandle(peer.ShimIdentity.inspect(child)) as held:
                with peer._caller_scope(
                    parent,
                    (child, os.getuid(), os.getgid()),
                    CRIInvocation.parse(argv),
                    original.executable_sha256,
                    prefix,
                    peer_fd=held.fd,
                ) as scope:
                    yield original, scope


def create(s, original, scope, **kwargs):
    result = create_sandbox(
        s["target"],
        s["policy"],
        s["original"],
        original_shim=original,
        caller_scope=scope,
        **(s["kwargs"] | kwargs),
    )
    s.setdefault("handlers", []).append(result[0])
    return result


def restore(s, digest, **kwargs):
    return bootstrap.restore(
        s["directory"],
        digest,
        current_reader=lambda *_: s["state"][0],
        sandbox_preparation=s["original"],
        clock=lambda: NOW,
        **kwargs,
    )


def unclaimed(s):
    assert not (s["bundle"] / "initial-custody.json").exists()
    assert not os.path.exists(s["directory"])
    assert calls(s["root"]) == []


def test_CPU_first_original_claim_bootstrap_no_native_effect_then_known_reopen(setup):
    s = setup
    with caller(s) as (original, scope):
        h, digest = create(s, original, scope)
        assert h.authority.journal.state()["sequence"] == 0
        assert calls(s["root"]) == []
        assert bootstrap.retain(h, key_file=s["key_file"]) == digest
        claim = json.loads((s["bundle"] / "initial-custody.json").read_bytes())
        assert claim["target_sha256"] == s["target"].sha256
        assert claim["custody_sha256"] == h.custody_sha256
        assert claim["journal_directory"] == s["directory"]
        assert h.invoke("create")["native_invoked"]
        old = h.authority.journal.bundle()
        h.authority.close()
        with restore(s, digest) as restarted:
            assert restarted.original_shim == original
            assert restarted.authority.journal.bundle() == old
            assert not restarted.invoke("create")["native_invoked"]
            assert restarted.invoke("start")["native_invoked"]
    output = bootstrap.inspect(s["directory"], digest)
    assert output["plan_sha256"] is None
    assert output["operations"] == {"create": "Known", "start": "Known"}
    assert not output["execution_enabled"] and not output["physical_release_verified"]
    assert s["key"] not in json.dumps(output)
    assert calls(s["root"]) == ["create", "start"]


@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "source_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_CPU_first_denies_explicit_rights_before_claim(setup, field):
    s = setup
    s["state"][0] = replace(s["state"][0], **{field: field == "launch_fenced"})
    with caller(s) as (original, scope), pytest.raises(ProvisionError):
        create(s, original, scope)
    unclaimed(s)


@pytest.mark.parametrize(
    "bad", ["callback", "closed", "call", "parent", "member", "receipt", "fork"]
)
def test_CPU_first_rejects_unheld_or_changed_caller_and_metadata(setup, bad, monkeypatch):
    s = setup
    with caller(s) as (original, scope):
        if bad == "callback":

            def scope():
                return True
        elif bad == "closed":
            scope.close()
        elif bad == "call":
            scope.call = replace(scope.call, operation="start")
        elif bad == "parent":
            original = replace(original, start_ticks=original.start_ticks + 1)
        elif bad == "member":
            s["target"] = replace(s["target"], member=replace(s["target"].member, rank=1))
        elif bad == "receipt":
            s["target"] = replace(s["target"], receipt_sha256="f" * 64)
        with monkeypatch.context() as m:
            if bad == "fork":
                m.setattr(os, "getpid", lambda: s["original"].pid + 1)
            with pytest.raises(ProvisionError):
                create(s, original, scope)
    unclaimed(s)


@pytest.mark.parametrize("bad", ["key", "binary", "root", "bundle", "image", "OCI", "PID"])
def test_CPU_first_invalid_original_inputs_do_not_create_custody(setup, bad):
    s = setup
    kwargs = {}
    if bad == "key":
        os.chmod(s["key_file"], 0o644)
    elif bad == "binary":
        kwargs["binary_sha256"] = "f" * 64
    elif bad in {"root", "bundle"}:
        kwargs["root_pin" if bad == "root" else "bundle_pin"] = replace(
            DirectoryPin.capture(str(s[bad])),
            inode=1,
        )
    elif bad == "image":
        (s["bundle"] / "rootfs" / "bin" / "program").write_bytes(b"changed")
    elif bad == "OCI":
        (s["bundle"] / "config.json").write_bytes(b"{}")
    else:
        (s["bundle"] / "init.pid").write_text("123\n")
    with caller(s) as (original, scope), pytest.raises(ProvisionError):
        create(s, original, scope, **kwargs)
    unclaimed(s)


def test_CPU_first_32_competitors_one_claim_no_other_journal(setup):
    s = setup
    with caller(s) as (original, scope):

        def attempt(i):
            try:
                return create(s, original, scope, journal_directory=s["directory"] + str(i))
            except ProvisionError:
                return None

        with ThreadPoolExecutor(max_workers=32) as pool:
            results = list(pool.map(attempt, range(32)))
        successful = [r for r in results if r is not None]
        assert len(successful) == 1
        h, _ = successful[0]
        assert h.authority.journal.state()["sequence"] == 0
        assert len(list(s["bundle"].parent.glob("first-journal*"))) == 1
    assert calls(s["root"]) == []


@pytest.mark.parametrize("stage", ["claim-fsync", "journal", "bootstrap", "after-bootstrap"])
def test_CPU_partial_publication_consumed_claim_never_rebased(setup, stage, monkeypatch):
    from gpu_platform_agent import runtime_sandbox_provision as factory

    s = setup
    with caller(s) as (original, scope):
        with monkeypatch.context() as m:

            def lost(*_a, **_k):
                raise OSError("private payload must not escape")

            if stage == "claim-fsync":
                m.setattr(factory.os, "fsync", lost)
            elif stage == "journal":
                m.setattr(factory, "RuntimeDispatchAuthority", lost)
            elif stage == "bootstrap":
                m.setattr(bootstrap, "retain", lost)
            else:
                original_retain = bootstrap.retain

                def after(handler, **kwargs):
                    value = original_retain(handler, **kwargs)
                    s["state"][0] = replace(s["state"][0], permission_current=False)
                    return value

                m.setattr(bootstrap, "retain", after)
            with pytest.raises(ProvisionError) as error:
                create(s, original, scope)
            assert str(error.value) == "RuntimeInitialProvisionRejected"
        claim = s["bundle"] / "initial-custody.json"
        before, inode = claim.read_bytes(), claim.stat().st_ino
        s["state"][0] = replace(s["state"][0], permission_current=True)
        with pytest.raises(ProvisionError):
            create(s, original, scope, journal_directory=s["directory"] + "-new")
        assert claim.read_bytes() == before and claim.stat().st_ino == inode
        assert not os.path.exists(s["directory"] + "-new")
    assert calls(s["root"]) == []


def test_CPU_recovery_only_keeps_known_owned_and_unknown_but_denies_new(setup):
    s = setup
    with caller(s) as (original, scope):
        h, digest = create(s, original, scope)
        assert h.invoke("create")["native_invoked"]
        before = h.authority.journal.bundle()
        h.authority.close()
        s["original"].lost = True
        s["state"][0] = replace(
            s["state"][0],
            source_current=False,
            independent_deadline_current=False,
            launch_fenced=True,
        )
        (s["bundle"] / "config.json").unlink()
        with restore(s, digest, recovery_only=True) as restarted:
            assert restarted.authority.journal.bundle() == before
            assert not restarted.invoke("create")["native_invoked"]
            with pytest.raises(RuntimeHandlerError):
                restarted.invoke("start")
            assert restarted.invoke("kill")["native_invoked"]
            assert restarted.invoke("delete")["physical_release_verified"] is False
            s["state"][0] = replace(s["state"][0], permission_current=False)
            with pytest.raises(RuntimeHandlerError):
                restarted.invoke("kill")


def test_CPU_unknown_native_receipt_loss_stays_unresolved_on_same_bootstrap(setup, monkeypatch):
    s = setup
    with caller(s) as (original, scope):
        h, digest = create(s, original, scope)
        append = h.authority.journal.append

        def lost(kind, *args):
            if kind == "Receipt":
                raise OSError("private")
            return append(kind, *args)

        with monkeypatch.context() as m:
            m.setattr(h.authority.journal, "append", lost)
            with pytest.raises(RuntimeHandlerError):
                h.invoke("create")
        before = h.authority.journal.bundle()
        h.authority.close()
        with restore(s, digest, recovery_only=True) as restarted:
            with pytest.raises(RuntimeHandlerError):
                restarted.invoke("create")
            assert restarted.authority.journal.bundle() == before
            assert restarted.authority.journal.state()["operations"]["create"]["exit_code"] is None
    assert calls(s["root"]) == ["create"]


@pytest.mark.parametrize("bad", ["target", "policy", "GPU", "plan", "source", "shim", "extra"])
def test_CPU_signed_bootstrap_rejects_mixed_or_changed_custody(setup, bad):
    s = setup
    with caller(s) as (original, scope):
        h, digest = create(s, original, scope)
        h.authority.close()
        path = h.authority.journal.directory / bootstrap.NAME
        envelope = json.loads(path.read_bytes())
        body = envelope["body"]
        if bad == "target":
            body["target"]["container_id"] = "f" * 64
        elif bad == "policy":
            body["sandbox_spec"]["cpu_milli"] = 999
        elif bad == "GPU":
            body["gpu_spec"] = {}
        elif bad in {"plan", "source"}:
            body["plan_sha256" if bad == "plan" else "source_policy"] = "f" * 64
        elif bad == "shim":
            body["original_shim"]["boot_id"] = "00000000-0000-4000-8000-000000000001"
        else:
            body["sandbox_spec"]["extra"] = True
        raw = canonical(signed(s["key"], bootstrap.DOMAIN, body))
        path.write_bytes(raw)  # TEST signed-corruption; production publisher never overwrites.
        with pytest.raises(bootstrap.RuntimeBootstrapError):
            bootstrap.inspect(s["directory"], hashlib.sha256(raw).hexdigest())
    assert calls(s["root"]) == []


def test_CPU_record_roundtrip_closed_profiles_and_no_grants(setup):
    s = setup
    assert SandboxExecutionTarget.from_record(s["target"].record()) == s["target"]
    assert SandboxSpec.from_record(s["policy"].record()) == s["policy"]
    for cls, value in [
        (SandboxExecutionTarget, s["target"].record()),
        (SandboxSpec, s["policy"].record()),
    ]:
        value["allocation_id"] = "f" * 64
        with pytest.raises(ValueError):
            cls.from_record(value)
    unclaimed(s)


def test_CPU_image_IO_revocation_is_rechecked_before_first_claim(setup, monkeypatch):
    s = setup
    original_spec = SandboxSpec.spec

    def changed(policy, *args, **kwargs):
        original_spec(policy, *args, **kwargs)
        s["state"][0] = replace(s["state"][0], permission_current=False)

    with caller(s) as (original, scope):
        monkeypatch.setattr(SandboxSpec, "spec", changed)
        with pytest.raises(ProvisionError):
            create(s, original, scope)
    unclaimed(s)


@pytest.mark.parametrize("after_IO", [False, True])
def test_CPU_factory_hashes_same_original_thread_mount_view_only(setup, monkeypatch, after_IO):
    s = setup
    original_stat, original_spec = os.stat, SandboxSpec.spec
    changed = [not after_IO]

    def namespace(path, *args, **kwargs):
        value = original_stat(path, *args, **kwargs)
        if path == "/proc/thread-self/ns/mnt" and changed[0]:
            return SimpleNamespace(st_dev=value.st_dev, st_ino=value.st_ino + 1)
        return value

    def image_IO(policy, *args, **kwargs):
        original_spec(policy, *args, **kwargs)
        changed[0] = True

    with caller(s) as (original, scope):
        monkeypatch.setattr(os, "stat", namespace)
        monkeypatch.setattr(SandboxSpec, "spec", image_IO)
        with pytest.raises(ProvisionError):
            create(s, original, scope)
    unclaimed(s)


@pytest.mark.parametrize(
    "bad", ["missing-preparation", "GPU-head", "GPU-deadline", "other-preparation", "fork"]
)
def test_CPU_bootstrap_restore_requires_original_preparation_no_GPU_or_PID_adoption(
    setup, bad, monkeypatch
):
    s = setup
    with caller(s) as (original, scope):
        h, digest = create(s, original, scope)
        before = h.authority.journal.bundle()
        h.authority.close()
        kwargs = dict(
            current_reader=lambda *_: s["state"][0],
            sandbox_preparation=s["original"],
            clock=lambda: NOW,
        )
        if bad == "missing-preparation":
            kwargs.pop("sandbox_preparation")
        elif bad == "GPU-head":
            kwargs["head_reader"] = object()
        elif bad == "GPU-deadline":
            kwargs["os_reader"] = object()
        elif bad == "other-preparation":
            kwargs["sandbox_preparation"] = object()
        with monkeypatch.context() as m:
            if bad == "fork":
                m.setattr(os, "getpid", lambda: s["original"].pid + 1)
            with pytest.raises(bootstrap.RuntimeBootstrapError):
                bootstrap.restore(s["directory"], digest, **kwargs)
        with restore(s, digest) as restarted:
            assert restarted.authority.journal.bundle() == before
    assert calls(s["root"]) == []


def test_CPU_same_root_competing_owner_and_recovery_mode_mutation_rejected(setup):
    s = setup
    with caller(s) as (original, scope):
        h, digest = create(s, original, scope)
        with pytest.raises(bootstrap.RuntimeBootstrapError):
            restore(s, digest)
        h.authority.close()
        with restore(s, digest, recovery_only=True) as restarted:
            with restarted.authority.lease(restarted.native.target, "create") as lease:
                restarted.authority.sandbox_recovery_only = False
                with pytest.raises(ValueError):
                    lease.current_launch()
                restarted.authority.sandbox_recovery_only = True
            # Positive fixture current never defeats explicit recovery-only.
            with pytest.raises(RuntimeHandlerError):
                restarted.invoke("create")
            assert restarted.authority.journal.state()["sequence"] == 0
    assert calls(s["root"]) == []


@pytest.mark.parametrize(
    "field", ["member_sha256", "receipt_sha256", "container_id", "spec_sha256", "image_config_json"]
)
def test_CPU_bootstrap_policy_binding_rejects_self_consistent_but_crossed_metadata(setup, field):
    s = setup
    with caller(s) as (original, scope):
        h, digest = create(s, original, scope)
        h.authority.close()
        path = h.authority.journal.directory / bootstrap.NAME
        body = json.loads(path.read_bytes())["body"]
        new_policy = replace(
            s["policy"], **{field: "{}" if field == "image_config_json" else "f" * 64}
        )
        new_target = replace(s["target"], policy_sha256=new_policy.sha256)
        body["sandbox_spec"] = new_policy.record()
        body["target"] = new_target.record()
        body["target_sha256"] = new_target.sha256
        # Even if the trusted test signer also recomputes native custody, the
        # retained target/policy field binding MUST not accept crossed input.
        from gpu_platform_agent.scoped_runc import ScopedRunc

        crossed = ScopedRunc(
            new_target, authority=object(), **(s["options"] | {"sandbox_spec": new_policy})
        )
        body["custody_sha256"] = crossed.custody_sha256
        raw = canonical(signed(s["key"], bootstrap.DOMAIN, body))
        path.write_bytes(raw)
        with pytest.raises(bootstrap.RuntimeBootstrapError):
            bootstrap.inspect(s["directory"], hashlib.sha256(raw).hexdigest())
    assert calls(s["root"]) == []
