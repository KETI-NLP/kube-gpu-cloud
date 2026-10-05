"""Signed CPU ownership recovery; actual API/PG/ELF/history, TEST Root/OS/native.

New controller is an explicit TEST kernel projection, not actual Root pilot
installation or GPU/whole-manager physical authority. Metadata subprocess is real.
"""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_sandbox_current as installed
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_sandbox_current as current
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_sandbox_member import SandboxPreparationError
from gpu_platform_evidence import canonical
from gpu_platform_evidence.boundary_events import signed
from test_administration import OPERATOR, membership

elf = installed.elf
base = installed.base
setup = installed.setup
placement_case = installed.placement_case
registry_case = installed.registry_case
sandbox = installed.sandbox


def recovered(s, receipt):
    return bootstrap.recover_sandbox_preparation(
        s["directory"],
        receipt,
        permission_remote=s["remote"],
        creation_lease=s["original"].creation_lease,
    )


def replace_controller(s):
    old = s["installation"].controller
    new = replace(old, start_ticks=old.start_ticks + 1)
    s["current_fixture"]["controller"] = new  # Explicit TEST Root incarnation only.
    return new


@contextmanager
def restart(s, receipt, *, new=None, preparation=None, **overrides):
    p = recovered(s, receipt) if preparation is None else preparation
    new = s["current_fixture"]["controller"] if new is None else new
    reader = current.InstalledSandboxCurrent(s["installation"], p, recovery_controller=new)
    result = None
    try:
        result = bootstrap.restore(
            s["directory"],
            receipt,
            **(
                dict(
                    current_reader=reader,
                    sandbox_preparation=p,
                    permission_remote=s["remote"],
                    recovery_only=True,
                    clock=lambda: s["now"],
                )
                | overrides
            ),
        )
        result.handler.installer.run = s["run"]
        yield result.handler, reader, p
    finally:
        if result is not None:
            result.close()
        reader.close()


@contextmanager
def retained(s, *, create=True):
    with installed.first.caller(s) as (original, scope):
        h, receipt = installed.create(s, original, scope)
        installed.deadline.install(h)
        if create:
            h.invoke("create")
        try:
            yield h, receipt
        finally:
            h.authority.close()


def test_signed_owner_bytes_rehydrate_without_new_source_or_API_preparation(setup, monkeypatch):
    s = setup
    with retained(s) as (h, receipt):
        expected = s["original"].graph.receipt
        body, _, _, _ = bootstrap.load(s["directory"], receipt)
        assert canonical(body["sandbox_source_receipt"]) == expected
        history = h.authority.journal.bundle()
        h.authority.close()
        s["original"].lost = True

        def unexpected(*_args, **_kwargs):
            pytest.fail("recovery tried NewAdmission/source/Pod preparation")

        monkeypatch.setattr(s["remote"], "prepare_member", unexpected)
        p = recovered(s, receipt)
        assert p is not s["original"] and p.pid == os.getpid()
        assert p.recovery_only and p.lost and p.prepared is None
        assert p.graph.receipt == expected
        for action in (p._original, p._refresh, p.current, lambda: p.accept(json.loads(expected))):
            with pytest.raises(SandboxPreparationError):
                action()
        assert bootstrap.inspect(s["directory"], receipt)["operations"]["create"] == "Known"
        assert p.graph.receipt == expected
        assert h.authority.closed and history


@pytest.mark.parametrize("view", ["same", "separate-mount"])
def test_explicit_replacement_controller_owned_cleanup_keeps_original_signed_descriptor(
    setup, monkeypatch, view
):
    s = setup
    with retained(s) as (h, receipt):
        body, _, _, _ = bootstrap.load(s["directory"], receipt)
        path = Path(s["directory"], bootstrap.NAME)
        before = path.read_bytes(), path.stat().st_ino
        history = h.authority.journal.bundle()
        h.authority.close()
        s["original"].lost = True
        s["process_fixture"]["live"] = False
        new = replace_controller(s)
        if view == "separate-mount":
            new = replace(new, namespaces=((1, 901), *new.namespaces[1:]))
            s["current_fixture"]["controller"] = new
        monkeypatch.setattr(
            s["remote"], "prepare_member", lambda *_a, **_k: pytest.fail("fresh source")
        )
        p = recovered(s, receipt)
        with pytest.raises(current.SandboxCurrentError):
            current.InstalledSandboxCurrent(s["installation"], p)  # No implicit approval/adoption.
        with restart(s, receipt, new=new, preparation=p) as (r, reader, _p):
            assert r.authority.journal.bundle() == history
            assert reader.installation.controller != reader.active_controller
            assert (
                reader.descriptor(r.native, r.installer.plan) == body["sandbox_native_installation"]
            )
            assert not r.invoke("create")["native_invoked"]
            with pytest.raises(RuntimeHandlerError):
                r.invoke("start")
            assert r.invoke("kill")["native_invoked"]
            assert r.invoke("delete")["physical_release_verified"] is False
            assert (path.read_bytes(), path.stat().st_ino) == before
    assert [v for v in installed.first.calls(s["root"]) if v != "state"] == [
        "create",
        "kill",
        "delete",
    ]


@pytest.mark.parametrize(
    "field", ["uid", "gid", "boot_id", "pid", "executable_sha256", "pid-ns", "user-ns"]
)
def test_recovery_requires_explicit_current_same_boot_root_ELF_and_PID_user_view(setup, field):
    s = setup
    with retained(s) as (h, receipt):
        h.authority.close()
        p = recovered(s, receipt)
        new = replace_controller(s)
        if field in {"uid", "gid", "pid"}:
            new = replace(new, **{field: getattr(new, field) + 1})
        elif field == "boot_id":
            new = replace(new, boot_id="99999999-9999-4999-8999-999999999999")
        elif field == "executable_sha256":
            new = replace(new, executable_sha256="f" * 64)
        else:
            ns = list(new.namespaces)
            ns[1 if field == "pid-ns" else 2] = (1, 999)
            new = replace(new, namespaces=tuple(ns))
        with pytest.raises(current.SandboxCurrentError):
            current.InstalledSandboxCurrent(s["installation"], p, recovery_controller=new)
        assert bootstrap.inspect(s["directory"], receipt)["operations"] == {
            "create": "Known",
            "deadline-anchor": "Known",
            "deadline-timer": "Known",
        }


@pytest.mark.parametrize(
    "field",
    [
        "missing",
        "extra",
        "container_id",
        "kind",
        "pod_uid",
        "pod_namespace",
        "runtime",
        "container_record_sha256",
    ],
)
def test_even_TEST_resigned_source_identity_tampering_cannot_rehydrate_owner(setup, field):
    s = setup
    with retained(s) as (h, receipt):
        h.authority.close()
        path = Path(s["directory"], bootstrap.NAME)
        envelope = json.loads(path.read_bytes())
        value = envelope["body"]["sandbox_source_receipt"]
        if field == "missing":
            value.pop("kind")
        elif field == "extra":
            value["approval"] = True
        else:
            value[field] = (
                "f" * 64 if field in {"container_id", "container_record_sha256"} else "different"
            )
        raw = canonical(signed(s["key"], bootstrap.DOMAIN, envelope["body"]))
        path.write_bytes(raw)  # Only this disposable TEST's signed bootstrap.
        import hashlib

        digest = hashlib.sha256(raw).hexdigest()
        with pytest.raises(bootstrap.RuntimeBootstrapError):
            recovered(s, digest)
        assert path.read_bytes() == raw


def test_recovery_only_mode_cannot_be_used_for_new_admission_or_authority(setup):
    s = setup
    with retained(s) as (h, receipt):
        history = h.authority.journal.bundle()
        h.authority.close()
        replace_controller(s)
        p = recovered(s, receipt)
        with (
            pytest.raises(bootstrap.RuntimeBootstrapError),
            restart(s, receipt, preparation=p, recovery_only=False),
        ):
            pytest.fail("recovered metadata became admission")
        with pytest.raises(ValueError):
            RuntimeDispatchAuthority(
                s["directory"],
                s["target"],
                h.custody_sha256,
                s["key"],
                current_reader=lambda *_: s["state"][0],
                sandbox_preparation=p,
                sandbox_recovery_only=False,
                create=False,
            )
        with restart(s, receipt, preparation=p) as (r, _reader, _p):
            assert r.authority.journal.bundle() == history


@pytest.mark.parametrize("revocation", ["operator", "native-access", "source-and-timer"])
def test_current_revocation_and_lost_admission_remain_separate_in_recovery(h, setup, revocation):
    s = setup
    with retained(s) as (handler, receipt):
        handler.authority.close()
        replace_controller(s)
        with restart(s, receipt) as (r, _reader, _p):
            before = r.authority.journal.bundle()
            if revocation == "operator":
                assert membership(h, target=OPERATOR).status_code == 200
            elif revocation == "native-access":
                s["current_fixture"]["caps"] = 0
            else:
                s["current_fixture"]["live"] = False
                s["kernel_fixture"]["live"] = False
                s["original"].lost = True
            if revocation != "source-and-timer":
                with pytest.raises(RuntimeHandlerError):
                    r.invoke("kill")
                assert r.authority.journal.bundle() == before
            else:
                assert r.invoke("kill")["native_invoked"]
            with pytest.raises(RuntimeHandlerError):
                r.invoke("start")


def test_original_unresolved_Create_never_reexecuted_after_controller_replacement(
    setup, monkeypatch
):
    s = setup
    with retained(s, create=False) as (h, receipt):
        append = h.authority.journal.append

        def lost(kind, *args):
            if kind == "Receipt" and args[1].get("operation") == "create":
                raise OSError("TEST lost native Create receipt")
            return append(kind, *args)

        with monkeypatch.context() as patch:
            patch.setattr(h.authority.journal, "append", lost)
            with pytest.raises(RuntimeHandlerError):
                h.invoke("create")
        history = h.authority.journal.bundle()
        h.authority.close()
        replace_controller(s)
        with restart(s, receipt) as (r, _reader, _p):
            with pytest.raises(RuntimeHandlerError):
                r.invoke("create")
            assert r.authority.journal.bundle() == history
            assert r.authority.journal.state()["operations"]["create"]["exit_code"] is None
    assert installed.first.calls(s["root"]).count("create") == 1


def test_8_recovery_contenders_keep_one_original_journal_owner(setup):
    s = setup
    with retained(s) as (h, receipt):
        history = h.authority.journal.bundle()
        h.authority.close()
        replace_controller(s)
        winners = []

        def attempt(_index):
            p = recovered(s, receipt)
            reader = current.InstalledSandboxCurrent(
                s["installation"], p, recovery_controller=s["current_fixture"]["controller"]
            )
            try:
                result = bootstrap.restore(
                    s["directory"],
                    receipt,
                    current_reader=reader,
                    sandbox_preparation=p,
                    permission_remote=s["remote"],
                    recovery_only=True,
                    clock=lambda: s["now"],
                )
                winners.append((result, reader))
                return True
            except bootstrap.RuntimeBootstrapError:
                reader.close()
                return False

        try:
            with ThreadPoolExecutor(4) as pool:
                assert sum(pool.map(attempt, range(8))) == 1
            assert winners[0][0].handler.authority.journal.bundle() == history
        finally:
            for result, reader in winners:
                result.close()
                reader.close()


def test_legacy_without_retained_source_is_not_fabricated_for_new_recovery(setup):
    s = setup
    with retained(s) as (h, receipt):
        h.authority.close()
        path = Path(s["directory"], bootstrap.NAME)
        value = json.loads(path.read_bytes())["body"]
        value.pop("sandbox_source_receipt")
        raw = canonical(signed(s["key"], bootstrap.DOMAIN, value))
        path.write_bytes(raw)
        import hashlib

        digest = hashlib.sha256(raw).hexdigest()
        assert "sandbox_source_receipt" not in bootstrap.load(s["directory"], digest)[0]
        with pytest.raises(bootstrap.RuntimeBootstrapError):
            recovered(s, digest)
        with installed.restored(s, digest, recovery_only=True) as r:
            assert r.invoke("kill")[
                "native_invoked"
            ]  # Existing retained context remains compatible.
        assert path.read_bytes() == raw


def test_distinct_process_rehydrates_signed_CPU_metadata_without_source_or_HTTP(setup):
    s = setup
    with retained(s) as (h, receipt):
        expected = s["original"].graph.receipt
        h.authority.close()
        code = """import contextlib,hashlib,json,os,sys
from gpu_platform_agent import runtime_bootstrap as boot
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_sandbox_member import SandboxPreparationError
directory,receipt,parent=sys.argv[1:]
body,_,_,_=boot.load(directory,receipt)
policy=body['sandbox_permissions']
def no_HTTP(*_a,**_k):raise AssertionError('TEST attempted source HTTP')
remote=RuntimePermissionRemote(AuthorityRemote(policy['transport_kind'],policy['origin'],
    'TEST-no-credential-used',opener=no_HTTP))
p=boot.recover_sandbox_preparation(directory,receipt,permission_remote=remote,
    creation_lease=lambda _target:contextlib.nullcontext())
assert p.pid==os.getpid()!=int(parent) and p.recovery_only
try:p.current()
except SandboxPreparationError:pass
else:raise AssertionError('TEST restored admission')
print(json.dumps(dict(distinct_process=True,source_HTTP=0,
    receipt_sha256=hashlib.sha256(p.graph.receipt).hexdigest(),native_execution=False)))
"""
        completed = subprocess.run(
            [sys.executable, "-I", "-c", code, s["directory"], receipt, str(os.getpid())],
            capture_output=True,
            check=True,
            timeout=30,
        )
        import hashlib

        value = json.loads(completed.stdout)
        assert value == dict(
            distinct_process=True,
            source_HTTP=0,
            receipt_sha256=hashlib.sha256(expected).hexdigest(),
            native_execution=False,
        )


@pytest.mark.parametrize("bad", ["none", "kind", "origin"])
def test_owned_metadata_cannot_rebase_original_central_origin_or_kind(setup, bad):
    s = setup
    with retained(s) as (h, receipt):
        h.authority.close()
        transport = s["remote"].transport
        origin, kind = transport.server, transport.kind
        try:
            if bad == "kind":
                transport.kind = "release"
            elif bad == "origin":
                transport.server = "http://localhost"
            with pytest.raises(bootstrap.RuntimeBootstrapError):
                bootstrap.recover_sandbox_preparation(
                    s["directory"],
                    receipt,
                    permission_remote=None if bad == "none" else s["remote"],
                    creation_lease=s["original"].creation_lease,
                )
        finally:
            transport.server, transport.kind = origin, kind


@pytest.mark.parametrize("bad", ["mode", "boolean", "controller", "graph"])
def test_recovered_reader_mode_controller_and_source_composition_cannot_be_swapped(setup, bad):
    s = setup
    with retained(s) as (h, receipt):
        h.authority.close()
        replace_controller(s)
        with restart(s, receipt) as (r, reader, p):
            history = r.authority.journal.bundle()
            if bad == "mode":
                p.recovery_only = False
            elif bad == "boolean":
                p.recovery_only = 1
            elif bad == "controller":
                reader.active_controller = s["installation"].controller
            else:
                p.graph = s["original"].graph
            with pytest.raises(RuntimeHandlerError):
                r.invoke("kill")
            assert r.authority.journal.bundle() == history
