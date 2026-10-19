"""GPU original Create/Start custody; current/OS/child identity are TEST ports.

The native ELF and signed journal are real local I/O, not a real GPU launch,
original pilot S1, FD lineage, physical return or central settlement acceptance.
"""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_oci_deadline as deadline_fixture
import test_scoped_runc as native_fixture
from gpu_platform_agent import runtime_sandbox_process as p
from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.scoped_runc import DirectoryPin, ScopedRunc
from gpu_platform_evidence import runtime_dispatch as contract
from gpu_platform_evidence import runtime_gpu_process as gpu_contract
from runtime_sandbox_process_fixture import configure_process, state_output
from test_workload_compiler import NOW

target = deadline_fixture.target
scope = deadline_fixture.scope
elf = native_fixture.elf


@pytest.fixture
def setup(scope, elf, tmp_path, monkeypatch):
    from gpu_platform_evidence import generate

    deadline, raw = scope
    root, bundle = tmp_path / "runtime", tmp_path / "bundle"
    root.mkdir(mode=0o700)
    bundle.mkdir(mode=0o700)
    (bundle / "config.json").write_bytes(raw)
    (bundle / "config.json").chmod(0o600)
    with elf.open("rb") as stream:
        binary_sha256 = hashlib.sha256(stream.read()).hexdigest()
    native = ScopedRunc(
        deadline.plan.target,
        authority=object(),
        binary=str(elf),
        binary_sha256=binary_sha256,
        root=str(root),
        root_pin=DirectoryPin.capture(str(root)),
        bundle=str(bundle),
        bundle_pin=DirectoryPin.capture(str(bundle)),
        oci_deadline=deadline,
    )
    t = native.target
    s = dict(
        target=t,
        adapter=native,
        root=root,
        bundle=bundle,
        key=generate()[0],
        state=[guard.CurrentRuntime(t.sha256, t.scope, True, True, True, True, True, False)],
    )
    configure_process(s, monkeypatch)
    s["authority"] = RuntimeDispatchAuthority(
        tmp_path / "journal",
        t,
        native.custody_sha256,
        s["key"],
        current_reader=lambda *_: s["state"][0],
        create=True,
    )
    native.authority = s["authority"]
    s["reader"] = p.OriginalNativeCurrentReader(s["authority"], native, clock=lambda: NOW)
    try:
        yield s
    finally:
        native.authority.close()


def invoke(s, operation):
    return s["adapter"].invoke(operation, clock=lambda: NOW)


def reopen(s, *, reader=True):
    old = s["adapter"].authority
    old.close()
    authority = RuntimeDispatchAuthority(
        old.journal.directory,
        s["target"],
        s["adapter"].custody_sha256,
        s["key"],
        current_reader=lambda *_: s["state"][0],
    )
    s["adapter"].authority = s["authority"] = authority
    if reader:
        s["reader"] = p.OriginalNativeCurrentReader(authority, s["adapter"], clock=lambda: NOW)
    return authority


def test_original_gpu_create_capture_before_receipt_and_start_under_same_custody(setup):
    s = setup
    assert invoke(s, "create")["native_invoked"]
    state = s["authority"].journal.state()
    raw = state["gpu_process"]
    assert "sandbox_process" not in state
    assert raw == s["reader"].custody.original.record()
    assert raw["profile"] == gpu_contract.PROFILE
    assert p.GPUProcessSnapshot.from_record(raw).record() == raw
    assert state["operations"]["create"]["process_identity_profile"] == gpu_contract.PROFILE
    assert [r["body"]["kind"] for r in s["authority"].journal.bundle()["records"]] == [
        "Dispatch",
        "GPUProcess",
        "Receipt",
    ]
    assert invoke(s, "start")["native_invoked"]
    assert all(
        state[k] is False for k in ("release_verified", "execution_enabled", "accounting_eligible")
    )
    assert len(s["process_fixture"]["handles"]) == 2


@pytest.mark.parametrize(
    "changed", ["pid", "start", "boot", "uid", "gid", "namespace", "group", "exit", "stopped"]
)
def test_pid_reuse_move_exit_or_namespace_replacement_denies_start_not_cleanup(setup, changed):
    s = setup
    invoke(s, "create")
    f = s["process_fixture"]
    if changed == "pid":
        state_output(s, pid=201)
    elif changed == "stopped":
        state_output(s, status="stopped", pid=0)
    elif changed == "exit":
        f["live"] = False
    elif changed == "group":
        f["group"] = replace(f["group"], inode=99)
    else:
        field, value = {
            "start": ("start_ticks", 322),
            "boot": ("boot_id", "11111111-1111-4111-8111-111111111111"),
            "uid": ("uid", 1),
            "gid": ("gid", 1),
            "namespace": ("namespaces", ((2, 3),) * 7),
        }[changed]
        f["process"] = replace(f["process"], **{field: value})
    before = s["authority"].journal.bundle()
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "start")
    assert s["authority"].journal.bundle() == before
    assert invoke(s, "kill")["native_invoked"]
    assert [c for c in native_fixture.calls(s["root"]) if c != "state"] == ["create", "kill"]


@pytest.mark.parametrize("phase", ["GPUProcess", "Receipt"])
@pytest.mark.parametrize("committed", [False, True])
def test_lost_original_publication_or_result_restarts_without_genesis_or_retry(
    setup, monkeypatch, phase, committed
):
    s = setup
    append = s["authority"].journal.append

    def loss(kind, *args):
        if kind == phase:
            if committed:
                append(kind, *args)
            raise OSError("TEST commit reply lost")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(s["authority"].journal, "append", loss)
        with pytest.raises(guard.RuntimeGuardError):
            invoke(s, "create")
    before = s["authority"].journal.bundle()
    with reopen(s):
        if phase == "Receipt" and committed:
            assert not invoke(s, "create")["native_invoked"]
            assert invoke(s, "start")["native_invoked"]
        else:
            with pytest.raises(guard.RuntimeGuardError):
                invoke(s, "create")
            with pytest.raises(guard.RuntimeGuardError):
                invoke(s, "start")
            assert s["authority"].journal.bundle() == before
        assert invoke(s, "delete")["native_invoked"]
    assert native_fixture.calls(s["root"]).count("create") == 1


def test_restore_reuses_signed_original_and_known_receipts_survive_process_exit(setup):
    s = setup
    invoke(s, "create")
    raw = s["authority"].journal.state()["gpu_process"]
    with reopen(s):
        assert invoke(s, "start")["native_invoked"]
        assert s["reader"].custody.original.record() == raw
        s["process_fixture"]["live"] = False
        assert not invoke(s, "create")["native_invoked"]
        assert not invoke(s, "start")["native_invoked"]


@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "allocation_current",
        "source_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_process_pin_cannot_supply_allocation_source_current_permissions_or_fence(setup, field):
    s = setup
    invoke(s, "create")
    s["state"][0] = replace(s["state"][0], **{field: field == "launch_fenced"})
    before = s["authority"].journal.bundle()
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "start")
    assert s["authority"].journal.bundle() == before
    assert "start" not in native_fixture.calls(s["root"])


def test_32_competitors_one_original_create_and_one_pair_of_handles(setup):
    s = setup
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: invoke(s, "create"), range(32)))
    assert sum(r["native_invoked"] for r in results) == 1
    assert native_fixture.calls(s["root"]).count("create") == 1
    assert len(s["process_fixture"]["handles"]) == 2


def test_no_successful_original_completion_no_state_adoption(setup):
    s = setup
    with s["authority"].lease(s["target"], "create") as lease:
        lease.intent()
        with pytest.raises(p.SandboxProcessError):
            s["reader"].after_create()
    assert "gpu_process" not in s["authority"].journal.state()
    assert s["process_fixture"]["handles"] == []
    assert native_fixture.calls(s["root"]) == []


def test_gpu_marker_cannot_drop_reader_and_original_raw_cannot_be_cpu_record(setup):
    s = setup
    invoke(s, "create")
    raw = s["authority"].journal.state()["gpu_process"]
    with pytest.raises(ValueError):
        p.SandboxProcessSnapshot.from_record(raw)
    with pytest.raises(ValueError):
        s["authority"].journal.append(
            "SandboxProcess", contract.process_record_id(s["authority"].journal.binding, raw), raw
        )
    with reopen(s, reader=False):
        with pytest.raises(ValueError):
            invoke(s, "start")


@pytest.mark.parametrize("changed", ["uid", "gid", "root", "path"])
def test_first_create_must_pin_approved_user_and_original_oci_group(setup, changed):
    s = setup
    f = s["process_fixture"]
    if changed == "root":
        f["process"] = replace(f["process"], uid=0, gid=0)
    elif changed == "path":
        f["process"] = replace(f["process"], cgroup="/elsewhere")
    else:
        f["process"] = replace(f["process"], **{changed: getattr(f["process"], changed) + 1})
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "create")
    assert "gpu_process" not in s["authority"].journal.state()
    assert s["authority"].journal.state()["operations"]["create"]["exit_code"] is None
    assert invoke(s, "delete")["native_invoked"]


@pytest.mark.parametrize("stage", ["native-failure", "state-failure", "post-capture"])
def test_failure_or_revocation_before_raw_commit_never_reports_create_success(
    setup, monkeypatch, stage
):
    s = setup
    if stage == "native-failure":
        (s["root"] / "behavior").write_text("exit7")
        assert invoke(s, "create")["native_exit_code"] == 7
    else:
        if stage == "state-failure":
            state_output(s, status="running")
        else:
            inspect = p.SandboxProcessCustody.inspect

            def revoke(held, state=None):
                inspect(held, state)
                if state is not None:
                    s["state"][0] = replace(s["state"][0], permission_current=False)

            monkeypatch.setattr(p.SandboxProcessCustody, "inspect", revoke)
        with pytest.raises(guard.RuntimeGuardError):
            invoke(s, "create")
        assert s["authority"].journal.state()["operations"]["create"]["exit_code"] is None
    assert "gpu_process" not in s["authority"].journal.state()
    s["authority"].close()
    assert all(h.closed for h in s["process_fixture"]["handles"])


def test_legacy_unmarked_known_create_not_backfilled_and_new_start_denied(setup):
    s = setup
    # Explicit historical journal fixture, not an actual native effect.
    s["authority"].journal.append(
        "Dispatch",
        contract.operation_id(s["authority"].journal.binding, "create"),
        dict(operation="create", target_sha256=s["target"].sha256),
    )
    s["authority"].journal.append(
        "Receipt",
        contract.operation_id(s["authority"].journal.binding, "create"),
        dict(operation="create", exit_code=0),
    )
    before = s["authority"].journal.bundle()
    assert not invoke(s, "create")["native_invoked"]
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "start")
    assert s["authority"].journal.bundle() == before
    assert invoke(s, "kill")["native_invoked"]
    assert s["process_fixture"]["handles"] == []
