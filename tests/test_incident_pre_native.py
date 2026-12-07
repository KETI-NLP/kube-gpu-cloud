"""Real leases/S1/signed journal; immutable, host and CUDA are explicit TEST ports."""

# ruff: noqa: F811
import copy
import hashlib
import os
import runpy
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from cryptography.exceptions import InvalidSignature
from gpu_platform_agent import incident_pre_native as native
from gpu_platform_agent import incident_s1_write_fence as fence
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_contracts.incident_pre_native import PROFILE, READ_PROFILE
from gpu_platform_evidence import digest, generate
from gpu_platform_evidence import incident_driver as old_driver
from gpu_platform_evidence import incident_pre_native as contract
from gpu_platform_evidence.boundary_events import signed
from gpu_platform_evidence.node_observation import public_key
from test_incident_driver_probe import Library, cuda
from test_incident_maintenance import snapshot
from test_incident_native_retirement import prepared as prepared
from test_incident_s1_write_fence import case as case


@pytest.mark.parametrize("namespace", ["mnt", "pid", "user"])
def test_probe_job_rejects_foreign_namespace_before_opening_credentials(monkeypatch, namespace):
    entry = Path(__file__).resolve().parents[1] / "deploy/runtime-recovery/files/probe_original.py"
    probe_original = runpy.run_path(str(entry))["probe_original"]
    monkeypatch.setattr(
        os.path, "samefile", lambda left, right: left.rsplit("/", 1)[1] != namespace
    )
    monkeypatch.setitem(probe_original.__globals__, "read_key", lambda *a, **kw: pytest.fail())
    fields = "deploymentId incidentId server address caPath caSHA keyPath tokenPath".split()
    with pytest.raises(ValueError, match=f"IncidentProbeRequiresHostNamespace:{namespace}"):
        probe_original(dict.fromkeys(fields, "/var/lib/gpu-platform/test"), {}, b"")


def witness(base):
    original = base["original"]
    marker = dict(
        profile="incident-pre-native-admission-retirement/v1",
        **{
            k: base[k]
            for k in (
                "incident_id",
                "request_sha256",
                "plan_sha256",
                "custody_id",
                "custody_sha256",
                "cluster_uid",
                "node_uid",
                "boot_id",
            )
        },
        central_retirement_sha256=base["retirement_sha256"],
        **{
            k: original[k]
            for k in (
                "native_attempt_id",
                "S1_header_sha256",
                "S1_head",
                "S1_metadata_sha256",
                "S1_metadata_bytes",
                "bootstrap_ready_sha256",
            )
        },
        original_directory="/var/lib/gpu-platform/TEST/" + original["native_attempt_id"],
        original_directory_pin=dict(device=1, inode=2, owner=0, mode=0o40700),
        new_host_intents_denied=True,
        **native.retirement.pending_authority(),
    )
    receipt = dict(
        profile="incident-original-S1-write-fence/v1",
        marker_sha256=digest(marker),
        original_file=dict(dev=1, ino=3, uid=0, gid=0, mode=0o100600, nlink=1),
        filesystem=0xEF53,
        previous_flags=0x80000,
        desired_flags=0x80010,
        write_open_errno=1,
        read_lease_verified=True,
        kernel_S1_writes_denied=True,
        original_S1_bytes_and_history_preserved=True,
        **native.retirement.pending_authority(),
    )
    return dict(marker=marker, receipt=receipt)


def binding(base, library_sha="a" * 64):
    host = snapshot(dict(before_boot_id=base["boot_id"], devices=base["device_uuids"]))
    triplet = {"amd64": "x86_64", "arm64": "aarch64"}[base["original"]["node"]["architecture"]]
    return dict(
        **base,
        host=host,
        library="/usr/lib/" + triplet + "-linux-gnu/libcuda.so.580.0",
        library_sha256=library_sha,
    )


def bundle(scope, key, observed=None):
    records = []
    payloads = [
        observed or witness(scope),
        dict(nonce=str(uuid4())),
        cuda.exercise(
            Library(contract.driver_binding(scope)), contract.driver_binding(scope), lambda: None
        ),
    ]
    for number, (kind, payload) in enumerate(
        zip(
            ("PreNativeFenceObserved", "PreNativeProbeDispatch", "PreNativeProbeCompleted"),
            payloads,
            strict=True,
        ),
        1,
    ):
        body = dict(
            sequence=number,
            previous_hash=digest(records[-1]) if records else "0" * 64,
            scope_hash=digest(scope),
            observed_ns=number,
            kind=kind,
            operation_id=None,
            payload=payload,
            payload_sha256=digest(payload),
            accounting_eligible=False,
            release_verified=False,
            execution_enabled=False,
        )
        records.append(signed(key, contract.JOURNAL, body))
    return contract.envelope(scope, key, records)


@pytest.fixture
def producer(case, monkeypatch, tmp_path):
    original = case.original
    fence.seal(case.journal, original.remote, original.ready)
    view = original.view
    request = view["incident"]["incident"]
    custody = view["custody"]["custody"]
    key, _ = generate()
    scope = dict(
        profile=PROFILE,
        incident_id=request["id"],
        request_sha256=digest(request),
        plan_sha256=request["plan_sha256"],
        custody_id=custody["id"],
        custody_sha256=custody["custody_sha256"],
        retirement_sha256=digest(view["incident"]["execution_retirement"]),
        quarantine_sha256=digest(view["incident"]["launch_quarantine"]),
        cluster_uid=case.journal.header["cluster_uid"],
        node_uid=case.journal.header["node_uid"],
        boot_id=case.journal.header["boot_id"],
        original=custody["custody"]["nodes"][0],
        source_id=str(uuid4()),
        source_epoch=str(uuid4()),
        source_revision=10,
        source_registration_sha256="f" * 64,
        public_key=public_key(key),
        device_uuids=["GPU-" + str(uuid4())],
    )
    test_library = tmp_path / "TEST-libcuda-ELF"
    test_library.write_bytes(Path("/usr/bin/true").read_bytes())
    test_library.chmod(0o600)
    scope = binding(scope, hashlib.sha256(test_library.read_bytes()).hexdigest())
    remote = native.PreNativeProbeRemote(
        AuthorityRemote("release", "http://127.0.0.1", "TEST-source"), str(uuid4())
    )
    current = dict(
        profile=READ_PROFILE, inputs=[dict(scope={k: scope[k] for k in contract.BASE.split()})]
    )
    monkeypatch.setattr(remote, "view", lambda: copy.deepcopy(current))
    monkeypatch.setattr(native.host, "snapshot_devices", lambda _: copy.deepcopy(scope["host"]))
    monkeypatch.setattr(native, "persistent_store", lambda journal: journal._paths_current())
    monkeypatch.setattr(native, "device_access", lambda _: None)
    # TEST root-owned library projection; retain actual FD byte hashing.
    monkeypatch.setattr(
        native,
        "_library_sha256",
        lambda fd: hashlib.sha256(os.pread(fd, 128 * 1024**2, 0)).hexdigest(),
    )
    real_opened = native.opened

    @contextmanager
    def opened(path, **kwargs):
        with real_opened(str(test_library) if path == scope["library"] else path, **kwargs) as fd:
            yield fd

    monkeypatch.setattr(native, "opened", opened)
    calls = []

    def child(fd, scope):
        calls.append("TEST CUDA child")
        return cuda.exercise(
            Library(contract.driver_binding(scope)), contract.driver_binding(scope), lambda: None
        )

    monkeypatch.setattr(native, "run_child", child)
    return SimpleNamespace(
        case=case,
        binding=scope,
        key=key,
        remote=remote,
        view=current,
        calls=calls,
        directory=tmp_path / "probe",
    )


def run(f, create=False):
    return native.probe(
        f.directory,
        f.binding,
        f.key,
        f.remote,
        f.case.journal,
        f.case.original.ready,
        create=create,
    )


def state(f):
    with SignedDispatchJournal(f.directory, f.binding, f.key, contract=contract) as j:
        return j.state()


def test_real_original_S1_and_signed_prospective_cycle_resume_no_second_GPU_call(producer):
    f = producer
    before = f.case.original.raw
    saved = run(f, True)
    checked = contract.replay(saved, f.binding, public_key(f.key))
    assert checked["sequence"] == 3 and checked["fence"] and checked["probe"]
    assert all(
        checked[k] is False
        for k in ("accounting_eligible", "release_verified", "execution_enabled")
    )
    assert run(f) == saved and len(f.calls) == 1
    assert (f.case.original.directory / "s1-install.sqlite").read_bytes() == before


@pytest.mark.parametrize("phase", [1, 2, 3])
def test_revocation_before_or_after_effect_never_completes_unknown_or_retries(
    producer, monkeypatch, phase
):
    f = producer
    n = 0

    def view():
        nonlocal n
        n += 1
        if n == phase:
            raise ValueError("TEST revoked")
        return copy.deepcopy(f.view)

    monkeypatch.setattr(f.remote, "view", view)
    with pytest.raises(ValueError, match="TEST revoked"):
        run(f, True)
    assert state(f)["sequence"] == {1: 0, 2: 1, 3: 2}[phase]
    monkeypatch.setattr(f.remote, "view", lambda: copy.deepcopy(f.view))
    if phase == 3:
        with pytest.raises(ValueError, match="PreNativeProbeOutcomeUnknown"):
            run(f)
        assert len(f.calls) == 1
    else:
        assert run(f)["records"] and len(f.calls) == 1


@pytest.mark.parametrize("when", ["dispatch-reply", "completed-reply"])
def test_lost_durable_reply_preserves_exact_stage_and_never_reissues_GPU(
    producer, monkeypatch, when
):
    f = producer
    append = SignedDispatchJournal.append

    def lost(self, kind, *a, **kw):
        value = append(self, kind, *a, **kw)
        if (
            kind
            == {
                "dispatch-reply": "PreNativeProbeDispatch",
                "completed-reply": "PreNativeProbeCompleted",
            }[when]
        ):
            raise RuntimeError("TEST lost durable reply")
        return value

    with monkeypatch.context() as p:
        p.setattr(SignedDispatchJournal, "append", lost)
        with pytest.raises(RuntimeError):
            run(f, True)
    if when == "dispatch-reply":
        with pytest.raises(ValueError, match="OutcomeUnknown"):
            run(f)
        assert not f.calls
    else:
        assert len(run(f)["records"]) == 3 and len(f.calls) == 1


@pytest.mark.parametrize(
    "fault", ["writer", "flag", "ready", "host", "source", "library", "marker"]
)
def test_current_original_drift_rejects_before_GPU_and_preserves_raw(producer, monkeypatch, fault):
    f = producer
    writer = None
    if fault == "writer":
        writer = os.open(f.case.original.directory / "s1-install.sqlite", os.O_RDWR)
    elif fault == "flag":
        f.case.model.flags &= ~0x10
    elif fault == "ready":
        f.binding["original"]["bootstrap_ready_sha256"] = "e" * 64
        f.view["inputs"][0]["scope"]["original"]["bootstrap_ready_sha256"] = "e" * 64
    elif fault == "host":
        monkeypatch.setattr(native.host, "snapshot_devices", lambda _: {})
    elif fault == "source":
        f.view["inputs"][0]["scope"]["source_revision"] += 1
    elif fault == "library":
        f.binding["library_sha256"] = "c" * 64
    else:
        (f.case.original.directory / native.retirement.NAME).write_bytes(b"{}")
    try:
        with pytest.raises((ValueError, KeyError)):
            run(f, True)
    finally:
        if writer is not None:
            os.close(writer)
    assert (
        not f.calls
        and (f.case.original.directory / "s1-install.sqlite").read_bytes() == f.case.original.raw
    )


@pytest.mark.parametrize(
    "fault",
    [
        "EPERM",
        "flags",
        "owner",
        "head",
        "node",
        "marker-authority",
        "receipt-authority",
        "probe-status",
        "probe-pattern",
        "host-boot",
        "host-device",
        "signature",
        "record-order",
        "old-profile",
        "architecture",
    ],
)
def test_signed_or_resigned_wrong_witness_or_CUDA_never_parses_as_authority(producer, fault):
    f = producer
    b = copy.deepcopy(f.binding)
    v = native.observe(f.case.journal, b, f.case.original.ready)
    if fault == "EPERM":
        v["receipt"]["write_open_errno"] = 11
    elif fault == "flags":
        v["receipt"]["desired_flags"] = 0
    elif fault == "owner":
        v["receipt"]["original_file"]["uid"] += 1
    elif fault == "head":
        v["marker"]["S1_head"] = "a" * 64
    elif fault == "node":
        v["marker"]["node_uid"] = str(uuid4())
    elif fault == "marker-authority":
        v["marker"]["fencing_verified"] = True
    elif fault == "receipt-authority":
        v["receipt"]["device_reaccepted"] = True
    elif fault == "host-boot":
        b["host"]["boot_id"] = str(uuid4())
    elif fault == "host-device":
        b["host"]["devices"][0]["uuid"] = "GPU-" + str(uuid4())
    elif fault == "old-profile":
        b["profile"] = old_driver.PROFILE
    elif fault == "architecture":
        b["original"]["node"]["architecture"] = "arm64"
    try:
        saved = bundle(b, f.key, v)
    except ValueError:
        assert fault in {"host-device"}
        return
    if fault.startswith("probe-"):
        body = saved["records"][2]["body"]
        if fault == "probe-status":
            body["payload"]["devices"][0]["calls"][0]["status"] = 1
        else:
            body["payload"]["devices"][0]["pattern_sha256"] = "e" * 64
        body["payload_sha256"] = digest(body["payload"])
        saved["records"][2] = signed(f.key, contract.JOURNAL, body)
    elif fault == "signature":
        saved["records"][0]["body"]["observed_ns"] = 999
    elif fault == "record-order":
        saved["records"].reverse()
    with pytest.raises((ValueError, KeyError, InvalidSignature)):
        contract.replay(saved, b, public_key(f.key))


def test_legacy_driver_profile_cannot_consume_new_same_boot_journal(producer):
    f = producer
    saved = run(f, True)
    with pytest.raises(ValueError):
        old_driver.replay(saved, f.binding, public_key(f.key))


def test_cli_help_has_source_transport_original_files_and_no_reset():
    out = subprocess.run(
        [sys.executable, "-B", "-m", "gpu_platform_agent.incident_pre_native", "--help"],
        capture_output=True,
        timeout=20,
    )
    assert (
        out.returncode == 0 and b"--original-ready" in out.stdout and b"--token-file" in out.stdout
    )
    assert b"--reset" not in out.stdout


@pytest.mark.parametrize("fault", ["child-timeout", "invalid-result"])
def test_uncertain_or_invalid_child_keeps_dispatch_and_never_retries(producer, monkeypatch, fault):
    f = producer
    child = native.run_child

    def fail(fd, scope):
        if fault == "child-timeout":
            raise subprocess.TimeoutExpired("TEST child", 45)
        value = child(fd, scope)
        value["devices"][0]["pattern_sha256"] = "e" * 64
        return value

    monkeypatch.setattr(native, "run_child", fail)
    with pytest.raises((ValueError, subprocess.TimeoutExpired)):
        run(f, True)
    assert state(f)["sequence"] == 2
    with pytest.raises(ValueError, match="OutcomeUnknown"):
        run(f)
    assert len(f.calls) == (fault == "invalid-result")
