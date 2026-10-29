"""Real original S1/signatures/locks; Root/host/native/permission positives TEST.

No actual allocation/fence/physical return, live pilot or settlement acceptance.
An interrupted original factory registered references but never closed its list.
"""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import test_runtime_host_owned_command as cli
from gpu_platform_agent import runtime_host_owned_command as command
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_evidence import canonical, digest

target = cli.target
elf = cli.elf
native_setup = cli.native_setup
native_os = cli.native_os
head = cli.head
handler_setup = cli.handler_setup
gpu_setup = cli.gpu_setup
image_native = cli.image_native
inputs = cli.inputs
prepared = cli.prepared
setup = cli.setup
retained = cli.retained
joint = cli.joint
declared = cli.declared


@pytest.fixture(autouse=True)
def original_factory_interrupted_before_cutoff(monkeypatch):
    def leave_open(s, refs):
        journal, plan = s["s"]["s1"], s["s"]["host_plan"]
        for ref in refs:
            journal.host_gpu_reference(plan.record(), ref)
        s["root_ref"], s["member_refs"] = refs[0], refs
        return s

    monkeypatch.setattr(cli.original.gpu, "close_inventory", leave_open)


def test_official_inspection_reports_open_original_inventory_without_permission_IO(declared, capfd):
    d = declared
    before = d["s"]["s"]["s1"].host_read()
    assert before["operations"]["gpu_references"]["response"]["closed"] is False
    code, out, err = cli.call(d, "--inspect-owned", capfd)
    assert code == 0 and not err
    result = json.loads(out)
    assert result["inventory_closed"] is False and result["snapshot_sha256"] == digest(before)
    assert not result["current_owned_verified"] and not result["physical_release_verified"]
    assert not d["port"]["calls"] and d["s"]["s"]["s1"].host_read() == before


def test_official_cleanup_closes_same_original_list_without_original_parent(declared, capfd):
    d = declared
    journal = d["s"]["s"]["s1"]
    before, private = journal.host_read(), Path(d["path"]).read_bytes()
    assert not before["operations"]["gpu_references"]["response"]["closed"]
    code, out, err = cli.call(d, "--cleanup-owned", capfd)
    assert code == 0 and not err
    result = json.loads(out)
    assert result["original_app_cleanup_recorded"] and result["current_owned_verified"]
    assert (
        result["inventory_closed"] is True
        and result["inventory_cutoff"]["status"] == "AdmissionClosed"
    )
    assert result["inventory_cutoff"]["previous_snapshot_sha256"] == digest(before)
    assert result["snapshot_sha256"] == digest(journal.host_read())
    assert not result["physical_release_verified"] and not result["settlement_authorized"]
    assert Path(d["path"]).read_bytes() == private  # Never rewrite the approved expected hash.


def close_count(journal):
    return sum(
        json.loads(row[0])["phase"] == "HostGPUReferencesClosed"
        for row in journal.c.execute("SELECT body FROM events ORDER BY seq")
    )


@pytest.mark.parametrize("joint", [None, "borrower"], indirect=True)
def test_original_input_replay_no_second_cutoff_or_native_effect(declared, capfd):
    d = declared
    journal = d["s"]["s"]["s1"]
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 0
    after = journal.host_read()
    code, out, err = cli.call(d, "--cleanup-owned", capfd)
    assert code == 0 and not err
    result = json.loads(out)
    assert result["inventory_cutoff"]["status"] == "AlreadyRecorded"
    assert not result["cleanup"]["sandbox_results"]
    assert not result["cleanup"]["gpu"]["member_results"]
    assert journal.host_read() == after and close_count(journal) == 1


def test_committed_cutoff_response_loss_reopens_only_exact_successor(declared, capfd, monkeypatch):
    d = declared
    journal = d["s"]["s"]["s1"]
    real = S1InstallJournal.host_gpu_reference

    def lost(self, plan, reference=None, **kwargs):
        result = real(self, plan, reference, **kwargs)
        if reference is None:
            raise OSError("TEST committed cutoff reply lost")
        return result

    with monkeypatch.context() as m:
        m.setattr(S1InstallJournal, "host_gpu_reference", lost)
        assert cli.call(d, "--cleanup-owned", capfd)[0] == 1
    assert close_count(journal) == 1 and not d["port"]["calls"]
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 0
    assert close_count(journal) == 1


@pytest.mark.parametrize("loss", ["exit", "SIGKILL"])
def test_actual_metadata_writer_process_loss_preserves_committed_cutoff(declared, capfd, loss):
    d = declared
    journal, plan = d["s"]["s"]["s1"], d["s"]["s"]["host_plan"]
    snapshot = journal.host_read()
    # This actual child is only an original TEST SQLite writer, NOT a Root
    # actor or native/GPU producer. It loses its response after durable commit.
    script = """
import json, os, signal, sys
from contextlib import closing
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
q=json.load(sys.stdin)
with closing(S1InstallJournal(**q['journal'],existing_only=True)) as j:
    assert j.host_gpu_reference(q['plan'],expected_inventory_sha256=q['inventory'],
        expected_head=q['head']) == 'AdmissionClosed'
if sys.argv[1]=='SIGKILL': os.kill(os.getpid(),signal.SIGKILL)
os._exit(23)
"""
    child = subprocess.run(
        [sys.executable, "-B", "-c", script, loss],
        input=canonical(
            dict(
                journal=journal.read_view_args,
                plan=plan.record(),
                inventory=digest(snapshot["operations"]["gpu_references"]["response"]),
                head=snapshot["event_head"],
            )
        ),
        capture_output=True,
        timeout=30,
    )
    assert child.returncode == (23 if loss == "exit" else -9)
    assert child.stdout == child.stderr == b""
    assert close_count(journal) == 1
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 0
    assert close_count(journal) == 1


@pytest.mark.parametrize("bad", ["hash", "origin", "actor", "bootstrap", "mode"])
def test_invalid_approved_scope_never_closes_inventory(declared, capfd, bad):
    d = declared
    journal = d["s"]["s"]["s1"]
    before = journal.host_read()
    if bad == "hash":
        d["value"]["expected_snapshot_sha256"] = "a" * 64
    elif bad == "origin":
        d["value"]["permissions"]["origin"] = "http://127.0.0.2"
    elif bad == "actor":
        d["value"]["actor"]["pid"] += 1
    elif bad == "bootstrap":
        root = before["operations"]["gpu_references"]["response"]["root"]
        raw = Path(root["directory"]) / "runtime-bootstrap.json"
        raw.write_bytes(raw.read_bytes() + b" ")  # Own TEST signed bytes only.
    d["write"]()
    if bad == "mode":
        Path(d["path"]).chmod(0o644)
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 1
    assert journal.host_read() == before and not d["port"]["calls"]


@pytest.mark.parametrize("bit", ["permission", "ownership"])
def test_deny_only_cutoff_not_central_native_permission(declared, capfd, bit):
    d = declared
    journal = d["s"]["s"]["s1"]
    d["port"][bit] = False
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 1
    assert close_count(journal) == 1
    with cli.original.restore(d["s"]) as owner:
        assert (
            "deadline-stop-timer"
            not in owner.gpu.root_node.handler.authority.journal.state()["operations"]
        )
        assert (
            "deadline-stop-timer"
            not in owner.sandbox.runtime.handler.authority.journal.state()["operations"]
        )
    d["port"][bit] = True
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 0


def test_original_live_signed_writer_lock_denies_effect_after_cutoff(declared, capfd):
    from gpu_platform_agent import runtime_bootstrap as bootstrap
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal
    from gpu_platform_evidence import runtime_dispatch

    d = declared
    journal = d["s"]["s"]["s1"]
    ref = journal.host_read()["operations"]["gpu_references"]["response"]["root"]
    _, key, _, _ = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
    with SignedDispatchJournal(
        ref["directory"], ref["binding"], key, contract=runtime_dispatch, create=False
    ) as writer:
        before = writer.bundle()
        assert cli.call(d, "--cleanup-owned", capfd)[0] == 1
        assert writer.bundle() == before and not d["port"]["calls"]
    assert close_count(journal) == 1
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 0


def test_noncleanup_still_requires_closed_original_inventory(declared, capfd):
    d = declared
    journal = d["s"]["s"]["s1"]
    before = journal.host_read()
    assert cli.call(d, "--check-owned", capfd)[0] == 1
    assert journal.host_read() == before and not d["port"]["calls"]


def test_approved_input_changed_during_writer_verification_no_cutoff(declared, capfd, monkeypatch):
    from gpu_platform_agent import runtime_gpu_host_references as references

    d = declared
    journal = d["s"]["s"]["s1"]
    before = journal.host_read()
    real = references.verify_inventory

    def changed(reader, plan):
        answer = real(reader, plan)
        if not reader.read_only:
            path = Path(d["path"])
            path.write_bytes(path.read_bytes() + b" ")  # Own TEST declaration only.
        return answer

    monkeypatch.setattr(references, "verify_inventory", changed)
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 1
    assert journal.host_read() == before and not d["port"]["calls"]


def daemon_stop_intent(journal, plan):
    request = journal.host_read()["operations"]["daemon"]["request"]
    return journal.host_daemon_event(plan.record(), request, "HostDaemonStopIntent")


def test_unrelated_head_race_rejects_before_cutoff_preserves_Unknown(declared, capfd, monkeypatch):
    d = declared
    journal, plan = d["s"]["s"]["s1"], d["s"]["s"]["host_plan"]
    real = S1InstallJournal.host_gpu_reference

    def race(self, record, reference=None, **kwargs):
        if reference is None:
            daemon_stop_intent(journal, plan)  # Same inventory, different real S1 history.
        return real(self, record, reference, **kwargs)

    with monkeypatch.context() as m:
        m.setattr(S1InstallJournal, "host_gpu_reference", race)
        assert cli.call(d, "--cleanup-owned", capfd)[0] == 1
    after = journal.host_read()
    assert close_count(journal) == 0 and not d["port"]["calls"]
    assert not after["operations"]["gpu_references"]["response"]["closed"]
    assert after["operations"]["daemon"]["stop_requested"]
    assert not after["operations"]["daemon"]["exited"]
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 1
    assert journal.host_read() == after


def test_old_input_not_adopted_after_unrelated_history_following_cutoff(declared, capfd):
    d = declared
    journal, plan = d["s"]["s"]["s1"], d["s"]["s"]["host_plan"]
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 0
    daemon_stop_intent(journal, plan)
    after = journal.host_read()
    d["port"]["calls"].clear()
    assert cli.call(d, "--cleanup-owned", capfd)[0] == 1
    assert journal.host_read() == after and not d["port"]["calls"]


def test_unknown_native_create_remains_unknown_after_original_cutoff(declared, capfd):
    from gpu_platform_evidence.runtime_dispatch import operation_id

    d = declared
    journal, plan = d["s"]["s"]["s1"], d["s"]["s"]["host_plan"]
    # Seed an existing native Dispatch through its actual signed contract before
    # opening the reference inventory; this is TEST data, not GPU authority.
    from gpu_platform_agent.runtime_gpu_host_references import close_original_inventory

    before = journal.host_read()
    close_original_inventory(
        journal, plan, before, digest(before), current=lambda: None
    )  # TEST guard.
    with cli.original.restore(d["s"]) as owner:
        h = owner.sandbox.runtime.handler
        native = h.authority.journal
        native.append(
            "Dispatch",
            operation_id(native.binding, "create"),
            dict(operation="create", target_sha256=h.native.target.sha256),
        )
    code, out, err = cli.call(d, "--cleanup-owned", capfd)
    result = json.loads(out)
    assert code == 2 and not err and not result["original_app_cleanup_recorded"]
    assert result["cleanup"]["sandbox_receipt"]["unresolved_operations"] == ["create"]
    assert result["inventory_cutoff"]["status"] == "AlreadyRecorded"
    assert close_count(journal) == 1 and not result["settlement_authorized"]


def test_competing_independent_commands_cutoff_and_native_effect_once(declared):
    d = declared

    def cleanup(_):
        try:
            return command.execute("--cleanup-owned", d["path"])
        except (ValueError, OSError):
            return None  # Original CAS/flock loser, never a cleanup receipt.

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(cleanup, range(2)))
    results.append(command.execute("--cleanup-owned", d["path"]))
    assert close_count(d["s"]["s"]["s1"]) == 1
    assert all(r["original_app_cleanup_recorded"] for r in results if r is not None)
    assert sum(len(r["cleanup"]["gpu"]["member_results"]) for r in results if r) == 3
    assert sum(len(r["cleanup"]["sandbox_results"]) for r in results if r) == 2
