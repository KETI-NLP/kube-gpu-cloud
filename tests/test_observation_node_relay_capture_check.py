"""Retained lifecycle/read-only managed capture scope; never exclusive host/GPU proof."""

import copy
import hashlib
import json
import os
import sqlite3
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_nri_s1_live_session_lifecycle import (
    API as CaptureAPI,
)
from test_nri_s1_live_session_lifecycle import (
    SUBJECT,
    create_session,
    create_to_stage,
    delete_all,
    observe_stage,
    session_terminal,
    setup,
    stage_terminal,
)
from test_observation_node_relay_lifecycle import native_client
from test_prepare_observation_node_relay import private_file

from scripts import check_observation_node_relay_capture as check
from scripts import nri_s1_live_session_lifecycle as capture
from scripts.prepare_observation_node_relay import PLAN, render


@pytest.fixture
def captured(tmp_path):
    target_file, source, options, plan, directory, journal = setup(tmp_path)
    api = CaptureAPI(journal.target)
    create_to_stage(api, journal)
    stage_terminal(api, journal)
    observe_stage(api, journal)
    create_session(api, journal)
    session_terminal(api, journal)
    key = (journal.target["system_namespace"], journal.plan[6]["metadata"]["name"], "observer")
    report = json.loads(api.logs[key])
    report.update(
        state="Gap",
        gap_reason="LocalClose",
        sequence=3,
        observation_end="DurationElapsed",
        duration_seconds=30,
    )
    api.logs[key] = json.dumps(report)
    capture.observe_session(
        api, journal, expected_subject=SUBJECT, expected_event_head=journal.snapshot()["event_head"]
    )
    delete_all(api, journal)
    path = directory / "receipt.json"
    receipt, checksum = journal.write_receipt(path)
    target = copy.deepcopy(journal.target)
    registered = json.loads((source["directory"] / "registration.json").read_bytes())
    journal.close()
    relay_target = {
        **registered["registration"]["scope"],
        "namespace": "gpu-platform-pilot-release-v0235",
        "namespace_uid": str(uuid4()),
        "node": target["node"],
        "expected_subject": SUBJECT,
        "api_selector": {"app.kubernetes.io/component": "api"},
        "outbox_sha256": "a" * 64,
        "retained_batches": 3,
        "session_id": receipt["snapshot"]["session_terminal"]["session_id"],
        "head_hash": receipt["snapshot"]["session_terminal"]["raw_head"],
    }
    ca = b"fixture-CA-no-native-TLS"
    relay = render(
        relay_target,
        registered,
        "fixture-capture-token",
        ca,
        hashlib.sha256(ca).hexdigest(),
        str(uuid4()),
    )
    relay_dir = tmp_path / "relay"
    relay_dir.mkdir(mode=0o700)
    private_file(relay_dir / PLAN, canonical(relay))
    return path, receipt, checksum, target, relay, options["target_file"], relay_dir, plan, source


class API:
    def __init__(self):
        self.calls, self.rows = [], {}
        self.pods = {"apiVersion": "v1", "kind": "PodList", "metadata": {}, "items": []}
        self.current_ok = True
        self.read_count = 0
        self.changed_after_first_pass = False

    def current(self, target, item, verb, *, creation=False):
        self.calls.append(("current", target["namespace"], item["kind"], verb, creation))
        if not self.current_ok:
            raise ValueError("FixtureCurrentChanged")

    def optional(self, item):
        self.calls.append(("get", item["kind"], item["metadata"]["name"]))
        if self.changed_after_first_pass and self.read_count:
            return {"metadata": {"uid": str(uuid4())}}
        return self.rows.get(item["metadata"]["name"])

    def get(self, path):
        self.calls.append(("list", path))
        self.read_count += 1
        return copy.deepcopy(self.pods)

    def close(self):
        self.calls.append(("close",))


def test_retained_read_view_reuses_event_validation_without_manifests_or_key(captured, monkeypatch):
    path, receipt, sha, *rest = captured
    before = (path.parent / "live-session-lifecycle.sqlite").read_bytes()
    monkeypatch.setattr(
        capture, "_load_plan", lambda *a, **k: pytest.fail("must not load Secret/key")
    )
    for item in rest[-2].iterdir():
        item.rename(item.with_suffix(".retained"))
    first = capture.LiveSessionLifecycleJournal.verify_retained_receipt(path, sha)
    second = capture.LiveSessionLifecycleJournal.verify_retained_receipt(path, sha)
    assert first == second == receipt
    assert (path.parent / "live-session-lifecycle.sqlite").read_bytes() == before


def test_bound_capture_and_current_absence_do_not_grant_host_or_gpu_authority(captured):
    path, receipt, sha, target, relay, *_ = captured
    verified = capture.LiveSessionLifecycleJournal.verify_retained_receipt(path, sha)
    api = API()
    result = check.inspect(api, relay, verified, target)
    assert result["managed_capture_api_scope_clear"] and result["retained_bounded_capture_verified"]
    assert result["known_writer_identities_absent"] == 3 and result["source_pod_lists_empty"] == 2
    assert result["capture_image_id"] != result["relay_image_id"]  # distinct historical purpose
    for key in (
        "exclusive_host_writer_verified",
        "original_node_outbox_read_or_written",
        "source_private_key_read",
        "socket_restore_verified",
        "write_authorization_granted",
        "gap_removed",
        "execution_enabled",
        "accounting_eligible",
        "physical_release_verified",
    ):
        assert result[key] is False
    assert len([c for c in api.calls if c[0] == "get"]) == 6


@pytest.mark.parametrize(
    "fault",
    [
        "receipt-sha",
        "file-public",
        "file-symlink",
        "file-hardlink",
        "snapshot",
        "event",
        "scope",
        "trigger",
    ],
)
def test_retained_receipt_or_journal_drift_is_rejected(captured, fault):
    path, receipt, sha, *_ = captured
    db = path.parent / "live-session-lifecycle.sqlite"
    if fault == "receipt-sha":
        sha = "0" * 64
    elif fault == "file-public":
        path.chmod(0o644)
    elif fault == "file-symlink":
        destination = path.with_suffix(".old")
        path.rename(destination)
        path.symlink_to(destination)
    elif fault == "file-hardlink":
        os.link(path, path.with_suffix(".hard"))
    elif fault == "snapshot":
        receipt["snapshot"]["created_count"] = 8
        private_file(path, canonical(receipt))
        sha = digest(receipt)
    else:
        with sqlite3.connect(db) as c:
            if fault == "event":
                trigger = c.execute(
                    "SELECT sql FROM sqlite_schema WHERE name='event_update'"
                ).fetchone()[0]
                c.execute("DROP TRIGGER event_update")
                c.execute("UPDATE events SET event_hash=? WHERE seq=1", ("f" * 64,))
                c.execute(trigger)
            elif fault == "scope":
                trigger = c.execute(
                    "SELECT sql FROM sqlite_schema WHERE name='scope_update'"
                ).fetchone()[0]
                c.execute("DROP TRIGGER scope_update")
                c.execute("UPDATE scope SET body='{}'")
                c.execute(trigger)
            else:
                c.execute("DROP TRIGGER event_delete")
    with pytest.raises((ValueError, OSError)):
        capture.LiveSessionLifecycleJournal.verify_retained_receipt(path, sha)


@pytest.mark.parametrize(
    "fault",
    [
        "source",
        "registration",
        "subject",
        "target",
        "node",
        "head",
        "session",
        "legacy",
        "duration",
        "duration-bool",
        "sequence-bool",
        "coordinator",
        "observer-restart",
        "observer-exit",
        "capture-image",
        "authority",
        "unknown",
        "cleanup",
        "writer-name",
        "child-name",
    ],
)
def test_capture_identity_terminal_and_cleanup_bounds_are_not_weakened(captured, fault):
    _, receipt, _, target, relay, *_ = captured
    receipt, target = copy.deepcopy(receipt), copy.deepcopy(target)
    header, snapshot = receipt["header"], receipt["snapshot"]
    terminal = snapshot["session_terminal"]
    if fault == "source":
        header["source_id"] = str(uuid4())
    elif fault == "registration":
        header["registration_digest"] = "0" * 64
    elif fault == "subject":
        header["expected_subject"] = "other"
    elif fault == "target":
        header["target_digest"] = "0" * 64
    elif fault == "node":
        target["boot_id"] = str(uuid4())
    elif fault == "head":
        terminal["raw_head"] = "0" * 64
    elif fault == "session":
        terminal["session_id"] = str(uuid4())
    elif fault == "legacy":
        terminal.pop("observation_end_reported")
    elif fault == "duration":
        terminal["observation_duration_seconds_reported"] = 31
    elif fault == "duration-bool":
        terminal["observation_duration_seconds_reported"] = True
    elif fault == "sequence-bool":
        terminal["raw_sequence"] = True
    elif fault == "coordinator":
        terminal["coordinator_restore_reported"] = False
    elif fault == "observer-restart":
        terminal["restart_count"] = 1
    elif fault == "observer-exit":
        terminal["exit_code"] = 143
    elif fault == "capture-image":
        header["image_id"] = relay["image_id"]
    elif fault == "authority":
        snapshot["allocation_or_fence_authority"] = True
    elif fault == "unknown":
        snapshot["unknown_create_outcome"] = True
    elif fault == "cleanup":
        snapshot["api_objects_cleanup_complete"] = False
    elif fault == "writer-name":
        snapshot["created"][5]["name"] = "other-stage"
    elif fault == "child-name":
        snapshot["stage_terminal"]["pod_name"] = "--other"
    api = API()
    with pytest.raises((ValueError, KeyError, TypeError)):
        check.inspect(api, relay, receipt, target)
    assert not api.calls


@pytest.mark.parametrize(
    "fault",
    [
        "job",
        "session",
        "child",
        "other-source-pod",
        "permission",
        "between-passes",
        "continued",
        "wrong-list-kind",
    ],
)
def test_current_writer_or_replacement_forbidden_and_incomplete_lists_block(captured, fault):
    _, receipt, _, target, relay, *_ = captured
    api = API()
    _, writers = check.bind(relay, receipt, target)
    if fault in {"job", "session", "child"}:
        item = writers[{"job": 0, "session": 1, "child": 2}[fault]]
        api.rows[item["metadata"]["name"]] = {
            "metadata": {"uid": str(uuid4())},
            "status": {"phase": "Succeeded"},
        }
    elif fault == "other-source-pod":
        api.pods["items"] = [{"metadata": {"uid": str(uuid4())}}]
    elif fault == "permission":
        api.current_ok = False
    elif fault == "between-passes":
        api.changed_after_first_pass = True
    elif fault == "continued":
        api.pods["metadata"]["continue"] = "more"
    elif fault == "wrong-list-kind":
        api.pods["kind"] = "Status"
    with pytest.raises(ValueError):
        check.inspect(api, relay, receipt, target)
    assert not any(c[0] in {"create", "delete"} for c in api.calls)


def test_native_job_access_review_uses_batch_group_and_exact_system_namespace(captured):
    _, receipt, _, target, relay, *_ = captured
    scope, writers = check.bind(relay, receipt, target)
    client, calls = native_client(scope)
    client.current(scope, writers[0], "get", creation=True)
    request = next(json.loads(body) for args, body in calls if args[0] == "create")
    assert request["spec"]["resourceAttributes"] == {
        "namespace": target["system_namespace"],
        "group": "batch",
        "resource": "jobs",
        "verb": "get",
    }


@pytest.mark.parametrize("fault", [None, "receipt-sha", "plan-race", "remote-error"])
def test_cli_private_bindings_rechecked_and_errors_redacted(captured, monkeypatch, capsys, fault):
    path, receipt, sha, target, relay, target_file, relay_dir, *_ = captured
    api = API()

    def factory(*args):
        if fault == "receipt-sha":
            pytest.fail("remote before receipt verified")
        if fault == "plan-race":
            private_file(relay_dir / PLAN, b"{}")
        if fault == "remote-error":
            raise RuntimeError("fixture-capture-token must not be echoed")
        return api

    monkeypatch.setattr(check, "RelayKubernetes", factory)
    result = check.main(
        [
            "--directory",
            str(relay_dir),
            "--plan-sha256",
            relay["plan_sha256"],
            "--capture-receipt-file",
            str(path),
            "--capture-receipt-sha256",
            ("0" * 64 if fault == "receipt-sha" else sha),
            "--capture-target-file",
            str(target_file),
            "--kubeconfig",
            str(path.parent / "unused-kubeconfig"),
        ]
    )
    output = capsys.readouterr()
    assert result == int(fault is not None)
    assert "fixture-capture-token" not in output.out + output.err
    if fault is None:
        assert json.loads(output.out)["managed_capture_api_scope_clear"]
        assert not output.err
    else:
        assert not output.out and json.loads(output.err) == {"error": "NodeRelayCaptureCheckFailed"}
