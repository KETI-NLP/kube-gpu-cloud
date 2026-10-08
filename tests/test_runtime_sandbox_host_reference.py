"""Real local PG/API/S1/signed bootstrap/flocks; Root/OS/native TEST only.

No pilot installation, GPU, whole-owner GPU graph or physical return acceptance.
"""

import copy
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_runtime_sandbox_current as installed
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_sandbox_host_reference as reference
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_provision import ProvisionError
from gpu_platform_agent.runtime_sandbox_host_recovery import OwnedSandboxHost, restore_owned_sandbox
from gpu_platform_evidence import digest
from runtime_gpu_reference_fixture import retained as s1_retained
from test_administration import OPERATOR, membership

elf = installed.elf
base = installed.base
setup = installed.setup
placement_case = installed.placement_case
registry_case = installed.registry_case
sandbox = installed.sandbox


@pytest.fixture
def original(setup, tmp_path):
    s = setup
    installation = s["installation"]
    j, plan = s1_retained(
        tmp_path, s["target"].scope, installation.controller, init=installation.manager.original
    )
    creator = identity(j.host_read()["operations"]["creator"]["response"]["controller"])
    s["native_current"].close()
    s["current_fixture"]["controller"] = creator
    s["installation"] = replace(installation, controller=creator)
    s["native_current"] = installed.current.InstalledSandboxCurrent(
        s["installation"], s["original"]
    )
    s["kwargs"]["current_reader"] = s["native_current"]
    # Explicit TEST projection of retained original runtime. Concrete CPU/S1
    # publication and native journal code are real, not this host positive.
    runtime = object.__new__(OriginalGPUHostRuntime)
    runtime.host = SimpleNamespace(journal=j, plan=plan)
    runtime.current = lambda: None
    port = reference.OriginalSandboxHostReferenceCapture(runtime, s["original"])
    s["kwargs"]["host_reference"] = port
    s["s1"], s["plan"], s["port"] = j, plan, port
    try:
        yield s
    finally:
        j.close()


def publish(s):
    with installed.first.caller(s) as (original, scope):
        h, receipt = installed.create(s, original, scope)
    return h, receipt, reference.verify_reference(s["s1"], s["plan"])


def actor(s):
    new = replace(
        s["installation"].controller, start_ticks=s["installation"].controller.start_ticks + 1
    )
    s["current_fixture"]["controller"] = new  # Explicit approved TEST incarnation.
    s["original"].lost = True
    s["process_fixture"]["live"] = False
    return new


def test_original_factory_persists_same_reference_before_any_deadline_or_native(original):
    s = original
    before = s["s1"].host_read()
    h, receipt, ref = publish(s)
    assert ref["bootstrap_sha256"] == receipt and ref == reference.capture(h, receipt)
    assert ref["directory"] == s["directory"]
    assert not h.authority.journal.state()["operations"]
    assert not installed.first.calls(s["root"])
    assert s["s1"].host_read()["operations"] == before["operations"] | {
        "sandbox_reference": {"plan": s["plan"].record(), "response": ref}
    }
    head = s["s1"].host_read()
    assert s["s1"].host_sandbox_reference(s["plan"].record(), ref) == "AlreadyRecorded"
    assert s["s1"].host_read() == head


def test_signed_reference_survives_metadata_reader_reopen_no_recapture(original):
    s = original
    h, receipt, ref = publish(s)
    h.authority.close()
    reader = reference.S1InstallJournal(**s["s1"].read_view_args, read_only=True)
    try:
        assert reference.verify_reference(reader, s["plan"]) == ref
        with pytest.raises(ValueError):
            reader.host_sandbox_reference(s["plan"].record(), ref)
        with restore_owned_sandbox(
            reader, s["plan"], actor(s), permission_remote=s["remote"], clock=lambda: s["now"]
        ) as recovered:
            assert recovered.reference["bootstrap_sha256"] == receipt
    finally:
        reader.close()


@pytest.mark.parametrize("stage", ["before-append", "after-append", "after-commit"])
def test_publication_failure_no_native_or_second_claim_and_committed_reference_retained(
    original, monkeypatch, stage
):
    s = original
    j = s["s1"]
    old_append, old_record = j._append, j.host_sandbox_reference

    def append(value, head):
        if stage == "after-append":
            old_append(value, head)
        raise OSError("TEST durable write interruption")

    def reply_lost(plan, ref):
        old_record(plan, ref)
        raise OSError("TEST durable acknowledgement lost")

    with monkeypatch.context() as m:
        if stage == "after-commit":
            m.setattr(j, "host_sandbox_reference", reply_lost)
        else:
            m.setattr(j, "_append", append)
        with installed.first.caller(s) as (original, scope):
            with pytest.raises(ProvisionError):
                installed.create(s, original, scope)
    assert not installed.first.calls(s["root"])
    assert (Path(s["directory"]) / bootstrap.NAME).exists()
    assert (s["bundle"] / "initial-custody.json").exists()
    saved = j.host_read()["operations"].get("sandbox_reference")
    assert (saved is not None) == (stage == "after-commit")
    with installed.first.caller(s) as (original, scope):
        with pytest.raises(ProvisionError):
            installed.create(s, original, scope)  # Original one-shot claim remains.
    assert not installed.first.calls(s["root"])
    if saved is not None:
        with restore_owned_sandbox(
            j, s["plan"], actor(s), permission_remote=s["remote"], clock=lambda: s["now"]
        ) as recovered:
            assert not recovered.runtime.handler.authority.journal.state()["operations"]


@pytest.mark.parametrize(
    "field",
    [
        "directory",
        "bootstrap_sha256",
        "public_key",
        "plan_sha256",
        "creator_sha256",
        "binding",
        "extra",
    ],
)
def test_same_store_conflicting_reference_never_rebinds_original(original, field):
    s = original
    h, _receipt, ref = publish(s)
    before = s["s1"].host_read()
    changed = copy.deepcopy(ref)
    if field == "directory":
        changed[field] += "/different"
    elif field == "binding":
        changed[field]["custody_sha256"] = "f" * 64
    else:
        changed[field] = "f" * 64
    with pytest.raises(ValueError):
        s["s1"].host_sandbox_reference(s["plan"].record(), changed)
    assert s["s1"].host_read() == before
    assert not h.authority.journal.state()["operations"]


def test_24_same_reference_threads_append_once_not_native(original):
    s = original
    h, _receipt, ref = publish(s)
    before = s["s1"].host_read()
    with ThreadPoolExecutor(max_workers=8) as pool:
        answers = list(
            pool.map(lambda _: s["s1"].host_sandbox_reference(s["plan"].record(), ref), range(24))
        )
    assert answers == ["AlreadyRecorded"] * 24
    assert s["s1"].host_read() == before
    assert not h.authority.journal.state()["operations"]


def test_original_owner_lock_prevents_replacement_then_owned_restart_keeps_signed_bytes(original):
    s = original
    h, receipt, ref = publish(s)
    installed.deadline.install(h)
    h.invoke("create")
    path = Path(s["directory"], bootstrap.NAME)
    raw, inode = path.read_bytes(), path.stat().st_ino
    history = h.authority.journal.bundle()
    new = actor(s)
    with pytest.raises(ValueError):
        with restore_owned_sandbox(
            s["s1"], s["plan"], new, permission_remote=s["remote"], clock=lambda: s["now"]
        ):
            pytest.fail("Original dispatch flock still held")
    h.authority.close()
    with restore_owned_sandbox(
        s["s1"], s["plan"], new, permission_remote=s["remote"], clock=lambda: s["now"]
    ) as r:
        r.runtime.handler.installer.run = s["run"]
        with pytest.raises(ValueError):
            OwnedSandboxHost(
                r.journal,
                r.plan,
                r.actor,
                r.reader,
                bootstrap.RestoredRuntime(object()),
                r.reference,
                r.snapshot,
            )
        assert r.reference == ref and r.runtime.handler.authority.journal.bundle() == history
        assert not r.runtime.handler.invoke("create")["native_invoked"]  # Known metadata ONLY.
        for op in ("create", "start", "device-deny", "deadline-anchor"):
            with pytest.raises(ValueError):
                r.invoke(op)
        with pytest.raises(RuntimeHandlerError):
            r.runtime.handler.invoke("start")
        assert r.invoke("kill")["native_invoked"]
        assert r.invoke("delete")["physical_release_verified"] is False
        assert (path.read_bytes(), path.stat().st_ino) == (raw, inode)
    assert r.closed and r.runtime.handler.authority.closed
    with pytest.raises(ValueError):
        r.current()
    assert (
        s["s1"].host_read()["operations"]["sandbox_reference"]["response"]["bootstrap_sha256"]
        == receipt
    )


def test_restart_uses_no_new_source_preparation_or_runtime_creator(original, monkeypatch):
    s = original
    h, _receipt, _ref = publish(s)
    h.authority.close()

    def unexpected(*_a, **_kw):
        pytest.fail("Owned tried first admission/source or original runtime")

    monkeypatch.setattr(s["remote"], "prepare_member", unexpected)
    monkeypatch.setattr(s["port"].runtime, "current", unexpected)
    with restore_owned_sandbox(
        s["s1"], s["plan"], actor(s), permission_remote=s["remote"], clock=lambda: s["now"]
    ) as r:
        assert r.runtime.handler.authority.sandbox_preparation.recovery_only
        with pytest.raises(ValueError):
            r.runtime.handler.authority.sandbox_preparation.creation_lease(s["target"].member)
        r.current()


def test_current_central_revocation_still_denies_owned_effect(original, h):
    s = original
    handler, _receipt, _ref = publish(s)
    handler.authority.close()
    with restore_owned_sandbox(
        s["s1"], s["plan"], actor(s), permission_remote=s["remote"], clock=lambda: s["now"]
    ) as r:
        assert membership(h, target=OPERATOR).status_code == 200
        with pytest.raises(RuntimeHandlerError):
            r.invoke("kill")
        assert not installed.first.calls(s["root"])


def test_unknown_create_receipt_survives_replacement_without_reexecution(original, monkeypatch):
    s = original
    h, _receipt, _ref = publish(s)
    installed.deadline.install(h)
    append = h.authority.journal.append

    def lost(kind, *args):
        if kind == "Receipt" and args[-1].get("operation") == "create":
            raise OSError("TEST original native receipt loss")
        return append(kind, *args)

    with monkeypatch.context() as m:
        m.setattr(h.authority.journal, "append", lost)
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
    history = h.authority.journal.bundle()
    h.authority.close()
    with restore_owned_sandbox(
        s["s1"], s["plan"], actor(s), permission_remote=s["remote"], clock=lambda: s["now"]
    ) as r:
        r.runtime.handler.installer.run = s["run"]
        with pytest.raises(RuntimeHandlerError):
            r.runtime.handler.invoke("create")
        assert r.runtime.handler.authority.journal.bundle() == history
        assert (
            r.runtime.handler.authority.journal.state()["operations"]["create"]["exit_code"] is None
        )
        assert r.invoke("delete")["native_invoked"]
    assert installed.first.calls(s["root"]).count("create") == 1


@pytest.mark.parametrize("damage", ["missing", "bytes", "key", "directory"])
def test_missing_replaced_original_bytes_do_not_discover_or_recapture(original, damage, tmp_path):
    s = original
    h, _receipt, _ref = publish(s)
    h.authority.close()
    path = Path(s["directory"], bootstrap.NAME)
    if damage == "missing":
        path.rename(path.with_suffix(".retained-TEST"))
    elif damage == "bytes":
        path.write_bytes(path.read_bytes() + b" ")  # Disposable TEST signed bytes only.
    elif damage == "key":
        Path(s["kwargs"]["key_file"]).write_bytes(b"x" * 32)
    else:
        Path(s["directory"]).rename(tmp_path / "moved-original-TEST")
        Path(s["directory"]).mkdir(mode=0o700)
    with pytest.raises(ValueError):
        with restore_owned_sandbox(
            s["s1"], s["plan"], actor(s), permission_remote=s["remote"], clock=lambda: s["now"]
        ):
            pytest.fail("Missing/replaced custody admitted")
    assert not installed.first.calls(s["root"])


def test_legacy_missing_S1_reference_not_retroactively_adopted(original):
    s = original
    s["kwargs"].pop("host_reference")  # Explicit legacy factory remains supported.
    with installed.first.caller(s) as (original, scope):
        h, _receipt = installed.create(s, original, scope)
    h.authority.close()
    with pytest.raises(ValueError):
        with restore_owned_sandbox(
            s["s1"], s["plan"], actor(s), permission_remote=s["remote"], clock=lambda: s["now"]
        ):
            pytest.fail("Legacy file was automatically adopted")
    assert "sandbox_reference" not in s["s1"].host_read()["operations"]


@pytest.mark.parametrize("change", ["actor", "snapshot", "reference", "reader"])
def test_recovery_session_tampering_denied_before_native(original, change):
    s = original
    h, _receipt, _ref = publish(s)
    h.authority.close()
    with restore_owned_sandbox(
        s["s1"], s["plan"], actor(s), permission_remote=s["remote"], clock=lambda: s["now"]
    ) as r:
        if change == "actor":
            r.actor = replace(r.actor, start_ticks=r.actor.start_ticks + 1)
        elif change == "snapshot":
            r.snapshot["operations"].pop("sandbox_reference")
        elif change == "reference":
            r.reference["bootstrap_sha256"] = digest("different")
        else:
            r.reader = object()
        with pytest.raises(ValueError):
            r.invoke("kill")
        assert not installed.first.calls(s["root"])


def test_untyped_reference_callback_rejected_before_one_shot_claim(original):
    s = original
    s["kwargs"]["host_reference"] = lambda *_: True
    with installed.first.caller(s) as (original, scope):
        with pytest.raises(ProvisionError):
            installed.create(s, original, scope)
    installed.first.unclaimed(s)


def test_foreign_caller_denied_before_host_reference_current_IO(original, monkeypatch):
    s = original
    monkeypatch.setattr(
        s["port"],
        "current",
        lambda *_: pytest.fail("Host I/O before authenticated original caller"),
    )
    with pytest.raises(ProvisionError):
        installed.first.create(s, s["installation"].controller, object())
    installed.first.unclaimed(s)
