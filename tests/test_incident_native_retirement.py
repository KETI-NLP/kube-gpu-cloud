"""Real local S1/sidecar/fsync/CAS. Central/host declarations are TEST, no GPU."""

import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, Event
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import incident_native_retirement as module
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs
from gpu_platform_evidence import canonical, digest
from test_incident_custody import custody_case as custody_case
from test_incident_custody import manifest
from test_runtime_first_bootstrap_journal import case
from test_runtime_gpu_host_bootstrap import plan
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case

from scripts.runtime_first_bootstrap_journal import FirstBootstrapJournal


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    startup, parent, pin = case(tmp_path)
    startup["journal"]["host_bootstrap"]["target"]["boot_id"] = (
        Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    )
    original = FirstBootstrapJournal(startup, pin, lambda: None)
    directory = Path(original.args["directory"])
    header = original.reader.header
    raw = (directory / "s1-install.sqlite").read_bytes()
    target = dict(
        cluster_uid=header["cluster_uid"],
        group_id=str(uuid4()),
        attempt_id=str(uuid4()),
        nodes=[dict(name="workstation1", uid=header["node_uid"], architecture="amd64", rank=0)],
    )
    custody = manifest(target)
    ready = dict(
        event="NativeExecutionBootstrapRetained",
        no_runtime_attempt=True,
        originals=dict(
            bootstrap_journal=original.receipt(),
            prepared_template={"TEST": "no native effect"},
            prepared_template_sha256=digest({"TEST": "no native effect"}),
        ),
    )
    raw_ready = canonical(ready)
    node = custody["nodes"][0]
    node.update(
        boot_id=header["boot_id"],
        native_attempt_id=header["attempt_id"],
        bootstrap_ready_sha256=hashlib.sha256(raw_ready).hexdigest(),
        prepared_template_sha256=ready["originals"]["prepared_template_sha256"],
        S1_metadata_sha256=hashlib.sha256(raw).hexdigest(),
        S1_metadata_bytes=len(raw),
        S1_header_sha256=digest(header),
        S1_head=original.receipt()["event_head"],
    )
    request = dict(id=str(uuid4()), state="AwaitingFencing", plan_sha256="a" * 64, target=target)
    retired = dict(
        retired=True,
        incident_id=request["id"],
        incident_request_sha256=digest(request),
        group_id=target["group_id"],
        attempt_id=target["attempt_id"],
        native_fence_verified=False,
    )
    receipt = dict(
        id=str(uuid4()),
        incident_id=request["id"],
        request_sha256=digest(request),
        plan_sha256=request["plan_sha256"],
        custody=custody,
        custody_sha256=digest(custody),
        historical_reference_only=True,
        artifact_bytes_verified=False,
        **module.pending_authority(),
    )
    view = dict(
        incident=dict(
            incident=request,
            incident_current=True,
            execution_retirement=retired,
            launch_quarantine=dict(blocked=True),
            plan_sha256=request["plan_sha256"],
        ),
        custody=dict(
            custody=receipt, target_snapshot_current=True, plan_sha256=request["plan_sha256"]
        ),
    )
    remote = module.RetirementRemote(
        AuthorityRemote("release", "http://127.0.0.1", "TEST-operator"), str(uuid4())
    )
    calls = []

    def current():
        calls.append("current")
        return copy.deepcopy(view)

    monkeypatch.setattr(remote, "view", current)
    writer = S1InstallJournal(**_journal_inputs(startup), existing_only=True)
    try:
        yield SimpleNamespace(
            startup=startup,
            original=original,
            writer=writer,
            directory=directory,
            raw=raw,
            ready=raw_ready,
            view=view,
            remote=remote,
            calls=calls,
        )
    finally:
        writer.close()
        original.close()


def test_same_original_denial_is_durable_replay_and_never_return_authority(prepared):
    s = prepared
    before = s.writer.host_status()
    result = module.retire(s.writer, s.remote, s.ready)
    assert result["created"] and result["marker"]["new_host_intents_denied"]
    assert not any(result[k] for k in module.pending_authority())
    assert s.calls == ["current"] * 3
    assert (s.directory / "s1-install.sqlite").read_bytes() == s.raw
    assert s.writer.host_status() == before
    assert (s.directory / module.NAME).stat().st_mode == 0o100600
    assert module.status(s.original.reader)["marker"] == result["marker"]
    for operation in (
        s.writer.require_host_launch_allowed,
        lambda: s.writer.begin_host_install(plan(s.writer).record(), "parent"),
        lambda: s.original.current(require_empty=True),
    ):
        with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
            operation()
    replay = module.retire(s.writer, s.remote, s.ready)
    assert replay == {**result, "created": False}
    assert s.calls == ["current"] * 6
    assert (s.directory / "s1-install.sqlite").read_bytes() == s.raw
    assert s.writer.host_status() == before
    # Historical/cleanup reads remain available; empty history is NOT termination.
    assert s.original.current()["operations"] == {}
    assert not module.status(s.original.reader)["physical_return_verified"]


@pytest.mark.parametrize(
    "fault",
    [
        "incident-current",
        "custody-current",
        "not-retired",
        "quarantine",
        "request",
        "plan",
        "custody-hash",
        "node",
        "native-attempt",
        "boot",
        "S1-hash",
        "S1-size",
        "header",
        "head",
        "ready",
        "template",
        "not-pre-native",
        "directory",
        "directory-pin",
    ],
)
def test_foreign_stale_or_incomplete_scope_cannot_publish(prepared, fault):
    s = prepared
    v = s.view
    node = v["custody"]["custody"]["custody"]["nodes"][0]
    if fault == "incident-current":
        v["incident"]["incident_current"] = False
    elif fault == "custody-current":
        v["custody"]["target_snapshot_current"] = False
    elif fault == "not-retired":
        v["incident"]["execution_retirement"]["retired"] = False
    elif fault == "quarantine":
        v["incident"]["launch_quarantine"]["blocked"] = False
    elif fault == "request":
        v["custody"]["custody"]["request_sha256"] = "b" * 64
    elif fault == "plan":
        v["custody"]["plan_sha256"] = "b" * 64
    elif fault == "custody-hash":
        v["custody"]["custody"]["custody_sha256"] = "b" * 64
    elif fault == "node":
        node["node"]["uid"] = str(uuid4())
    elif fault == "native-attempt":
        node["native_attempt_id"] = str(uuid4())
    elif fault == "boot":
        node["boot_id"] = str(uuid4())
    elif fault == "S1-hash":
        node["S1_metadata_sha256"] = "b" * 64
    elif fault == "S1-size":
        node["S1_metadata_bytes"] += 1
    elif fault == "header":
        node["S1_header_sha256"] = "b" * 64
    elif fault == "head":
        node["S1_head"] = "b" * 64
    elif fault == "not-pre-native":
        node["terminal"]["no_runtime_attempt"] = False
    elif fault == "ready":
        node["bootstrap_ready_sha256"] = "b" * 64
    else:
        ready = json.loads(s.ready)
        if fault == "template":
            ready["originals"]["prepared_template"] = {"TEST": "changed"}
        elif fault == "directory":
            ready["originals"]["bootstrap_journal"]["directory"] += "-foreign"
        else:
            ready["originals"]["bootstrap_journal"]["directory_pin"]["inode"] += 1
        s.ready = canonical(ready)
        node["bootstrap_ready_sha256"] = hashlib.sha256(s.ready).hexdigest()
    if fault != "custody-hash":
        v["custody"]["custody"]["custody_sha256"] = digest(v["custody"]["custody"]["custody"])
    with pytest.raises((ValueError, KeyError, ProtocolError)):
        module.retire(s.writer, s.remote, s.ready)
    assert not (s.directory / module.NAME).exists()
    assert (s.directory / "s1-install.sqlite").read_bytes() == s.raw
    s.writer.require_host_launch_allowed()


def test_first_intent_wins_retirement_rejects_without_erasing_unknown(prepared):
    s = prepared
    s.writer.begin_host_install(plan(s.writer).record(), "parent")
    before = s.writer.host_status()
    assert before["unknown_request_outcome"]
    with pytest.raises(ValueError):
        module.retire(s.writer, s.remote, s.ready)
    assert s.writer.host_status() == before and not (s.directory / module.NAME).exists()


@pytest.mark.parametrize("contents", [b"", b"{", b'{"profile":"foreign"}', b"{}"])
def test_partial_or_foreign_marker_denies_and_is_never_repaired(prepared, contents):
    s = prepared
    p = s.directory / module.NAME
    p.write_bytes(contents)
    p.chmod(0o600)
    with pytest.raises((ValueError, KeyError, ProtocolError)):
        module.retire(s.writer, s.remote, s.ready)
    with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
        s.writer.begin_host_install(plan(s.writer).record(), "parent")
    assert p.read_bytes() == contents and (s.directory / "s1-install.sqlite").read_bytes() == s.raw


@pytest.mark.parametrize("kind", ["symlink", "hardlink", "directory"])
def test_nonregular_marker_is_failclosed_not_followed_or_removed(prepared, tmp_path, kind):
    s = prepared
    other = tmp_path / "TEST-other"
    other.write_bytes(b"TEST preserved")
    p = s.directory / module.NAME
    if kind == "symlink":
        p.symlink_to(other)
    elif kind == "hardlink":
        os.link(other, p)
    else:
        p.mkdir()
    with pytest.raises((ValueError, OSError, KeyError)):
        module.retire(s.writer, s.remote, s.ready)
    with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
        s.writer.require_host_launch_allowed()
    assert other.read_bytes() == b"TEST preserved"


@pytest.mark.parametrize("phase", [1, 2, 3])
def test_revocation_before_or_after_publication_never_unretires(prepared, monkeypatch, phase):
    s = prepared
    n = 0

    def revoked():
        nonlocal n
        n += 1
        if n == phase:
            raise RuntimeError("TEST current administrator revoked")
        return copy.deepcopy(s.view)

    monkeypatch.setattr(s.remote, "view", revoked)
    with pytest.raises(RuntimeError):
        module.retire(s.writer, s.remote, s.ready)
    assert (s.directory / module.NAME).exists() is (phase == 3)
    assert (s.directory / "s1-install.sqlite").read_bytes() == s.raw
    if phase == 3:
        with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
            s.writer.require_host_launch_allowed()


@pytest.mark.parametrize("kind", ["short-write", "write-failure", "file-fsync", "parent-fsync"])
def test_publication_failures_preserve_raw_and_deny_without_false_success(
    prepared, monkeypatch, kind
):
    s = prepared
    write, fsync = os.write, os.fsync

    def writer(fd, raw):
        if kind == "write-failure":
            raise OSError("TEST write failure")
        return write(fd, raw[:11])

    def sync(fd):
        if kind == "file-fsync" and not os.path.isdir(f"/proc/self/fd/{fd}"):
            raise OSError("TEST sync failure")
        if kind == "parent-fsync" and os.path.isdir(f"/proc/self/fd/{fd}"):
            raise OSError("TEST parent sync failure")
        return fsync(fd)

    if kind in {"short-write", "write-failure"}:
        monkeypatch.setattr(module.os, "write", writer)
    else:
        monkeypatch.setattr(module.os, "fsync", sync)
    if kind == "short-write":
        assert module.retire(s.writer, s.remote, s.ready)["created"]
    else:
        with pytest.raises(OSError):
            module.retire(s.writer, s.remote, s.ready)
    assert (s.directory / "s1-install.sqlite").read_bytes() == s.raw
    with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
        s.writer.require_host_launch_allowed()


def test_parallel_retirement_is_one_marker_and_other_thread_reader_denies(prepared):
    s = prepared
    barrier = Barrier(2)

    def publish():
        j = S1InstallJournal(**_journal_inputs(s.startup), existing_only=True)
        try:
            barrier.wait(timeout=10)
            return module.retire(j, s.remote, s.ready)
        finally:
            j.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        values = list(pool.map(lambda _: publish(), range(2)))
    assert sorted(v["created"] for v in values) == [False, True]
    assert values[0]["marker_sha256"] == values[1]["marker_sha256"]
    with ThreadPoolExecutor(max_workers=1) as pool:
        with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
            pool.submit(s.original.reader.require_host_launch_allowed).result()
        assert pool.submit(s.original.reader.host_read).result()["operations"] == {}
    assert (s.directory / "s1-install.sqlite").read_bytes() == s.raw


def test_retirement_and_first_intent_serialize_on_existing_S1_writer(prepared, monkeypatch):
    s = prepared
    locked, release = Event(), Event()
    count = 0

    def current():
        nonlocal count
        count += 1
        if count == 2:
            locked.set()
            assert release.wait(10)
        return copy.deepcopy(s.view)

    monkeypatch.setattr(s.remote, "view", current)

    def publish():
        j = S1InstallJournal(**_journal_inputs(s.startup), existing_only=True)
        try:
            return module.retire(j, s.remote, s.ready)
        finally:
            j.close()

    def launch():
        j = S1InstallJournal(**_journal_inputs(s.startup), existing_only=True)
        try:
            return j.begin_host_install(plan(j).record(), "parent")
        finally:
            j.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        published = pool.submit(publish)
        assert locked.wait(10)
        launched = pool.submit(launch)
        release.set()
        assert published.result(10)["created"]
        with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
            launched.result(10)
    assert (s.directory / "s1-install.sqlite").read_bytes() == s.raw


def test_restarted_existing_store_replays_denial_not_new_native_or_history(prepared):
    s = prepared
    first = module.retire(s.writer, s.remote, s.ready)
    j = S1InstallJournal(**_journal_inputs(s.startup), existing_only=True)
    try:
        assert module.retire(j, s.remote, s.ready) == {**first, "created": False}
        with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
            j.begin_host_install(plan(j).record(), "parent")
    finally:
        j.close()
    assert s.writer.host_status()["operations"] == {}


def test_missing_replaced_or_copied_store_never_publishes_original_denial(prepared, tmp_path):
    s = prepared
    copydir = tmp_path / "TEST-copy"
    copydir.mkdir(mode=0o700)
    shutil.copy2(s.directory / "s1-install.sqlite", copydir / "s1-install.sqlite")
    args = _journal_inputs(s.startup) | dict(directory=str(copydir))
    j = S1InstallJournal(**args, existing_only=True)
    try:
        with pytest.raises(ValueError):
            module.retire(j, s.remote, s.ready)
    finally:
        j.close()
    assert not (s.directory / module.NAME).exists() and not (copydir / module.NAME).exists()
    old = s.directory / "s1-install.sqlite"
    old.rename(s.directory / "TEST-retained.sqlite")
    old.write_bytes(s.raw)
    old.chmod(0o600)
    with pytest.raises(ValueError):
        module.retire(s.writer, s.remote, s.ready)
    assert not (s.directory / module.NAME).exists()


def test_real_API_current_cut_local_denial_and_replay_do_not_touch_central_accounting(
    h, custody_case, tmp_path
):
    from test_runtime_allocation_head_api import APITransport
    from test_serving_incidents import accounting

    row, _, revision, service, target_plan, body = custody_case
    startup, _, pin = case(tmp_path)
    target = startup["journal"]["host_bootstrap"]["target"]
    first = target_plan["target"]["nodes"][0]
    target.update(
        cluster_uid=target_plan["target"]["cluster_uid"],
        node_uid=first["uid"],
        node=first["name"],
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )
    original = FirstBootstrapJournal(startup, pin, lambda: None)
    j = S1InstallJournal(**_journal_inputs(startup), existing_only=True)
    try:
        raw = (j.directory / "s1-install.sqlite").read_bytes()
        template = {"TEST": "no native or GPU calls"}
        ready = canonical(
            dict(
                event="NativeExecutionBootstrapRetained",
                no_runtime_attempt=True,
                originals=dict(
                    bootstrap_journal=original.receipt(),
                    prepared_template=template,
                    prepared_template_sha256=digest(template),
                ),
            )
        )
        node = body["custody"]["nodes"][0]
        node.update(
            boot_id=target["boot_id"],
            native_attempt_id=j.header["attempt_id"],
            bootstrap_ready_sha256=hashlib.sha256(ready).hexdigest(),
            prepared_template_sha256=digest(template),
            S1_metadata_sha256=hashlib.sha256(raw).hexdigest(),
            S1_metadata_bytes=len(raw),
            S1_header_sha256=digest(j.header),
            S1_head=original.receipt()["event_head"],
        )
        service.retain(h.operator, row["id"], body, revision, "TEST-native-custody")
        before = accounting(h)
        transport = APITransport(h.client)
        remote = module.RetirementRemote(
            AuthorityRemote("release", "http://127.0.0.1", h.operator, opener=transport), row["id"]
        )
        result = module.retire(j, remote, ready)
        assert result["created"] and len(transport.calls) == 6
        assert all(method == "GET" for method, _ in transport.calls)
        assert module.retire(j, remote, ready) == {**result, "created": False}
        assert len(transport.calls) == 12 and accounting(h) == before
        forbidden = module.RetirementRemote(
            AuthorityRemote("release", "http://127.0.0.1", h.bob, opener=transport), row["id"]
        )
        with pytest.raises(RuntimeError):
            module.retire(j, forbidden, ready)
        assert accounting(h) == before and (j.directory / "s1-install.sqlite").read_bytes() == raw
        from gpu_platform.application.serving_incident_resolution import (
            ServingIncidentResolutionService,
        )
        from gpu_platform.domain.models import Problem

        with pytest.raises(Problem):
            ServingIncidentResolutionService(h.db.uow, None).read(h.operator, row["id"])
        with pytest.raises(ValueError, match="IncidentNativeAdmissionRetired"):
            j.begin_host_install(plan(j).record(), "parent")
    finally:
        j.close()
        original.close()


def test_fixed_remote_cannot_change_destination_or_turn_get_into_mutation():
    import io

    calls = []

    class Transport:
        def open(self, request, timeout):
            calls.append((request.get_method(), request.full_url, request.data))
            return io.BytesIO(b"{}")

    transport = AuthorityRemote("release", "http://127.0.0.1", "TEST-operator", opener=Transport())
    remote = module.RetirementRemote(transport, str(uuid4()))
    assert remote.view() == dict(incident={}, custody={})
    assert len(calls) == 2 and all(method == "GET" and body is None for method, _, body in calls)
    transport.token = "TEST-replaced"
    with pytest.raises(ValueError):
        remote.view()
    assert len(calls) == 2


def test_official_module_exposes_retire_and_readonly_status_without_effects():
    answer = subprocess.run(
        [sys.executable, "-B", "-m", "gpu_platform_agent.incident_native_retirement", "--help"],
        capture_output=True,
        timeout=15,
    )
    assert answer.returncode == 0 and b"retire" in answer.stdout and b"status" in answer.stdout
