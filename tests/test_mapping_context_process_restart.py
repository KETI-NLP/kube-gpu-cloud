"""LOCAL actual exec/SIGKILL/TLS/API/PG; original kernel/OCI/S1 inputs are TEST.

Kill only our relay child after an actual central COMMIT, before its HTTP reply.
Fresh official CLI processes receive no signing key, capture or held-user object.
This does not recover a live sensor, prove physical return or settle GPU usage.
"""

# ruff: noqa: F401,F811
import hashlib
import json
import os
import signal
import subprocess
import sys
import threading
from copy import deepcopy
from uuid import uuid4

import pytest
import test_native_process_observation_delivery as provenance
from conftest import query
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive
from gpu_platform.application.scheduler import Scheduler
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.runtime_gsp_observation import (
    OriginalGSPObservationPublisher,
    projection_rows,
)
from gpu_platform_evidence import canonical, digest, gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from gpu_platform_evidence.observation import verify as verify_envelope
from test_credit_execution import setup as credit_setup
from test_mapping_context_child_s1_delivery import (
    assert_ancestry,
    child_tables,
    child_window,
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    linked,
    native_os,
    native_setup,
    prepared,
    retain,
    setup,
    target,
    window,
)
from test_observation_archive import export, verify
from test_observation_remote import tls_origin
from test_observation_review import current, revoke
from test_quota_accounting import prepared as credit_prepared
from test_runtime_gsp_observation import box_for

pytestmark = [
    pytest.mark.parametrize("window", [wire.VMA_CONTEXT_MODE], indirect=True),
    pytest.mark.parametrize("installed", [False, True], indirect=True),
]


@pytest.mark.parametrize("recovery", ["two-relays", "revoked", "bad-CA"])
def test_S1_middle_fragment_COMMIT_process_death_keyless_TLS_restart(
    child_window, h, submit, tmp_path, tls_origin, recovery, monkeypatch
):
    s, capture = child_window, child_window["history"]
    recorder = capture.recorder
    box = box_for((recorder,), tmp_path)
    url, ca, transport = tls_origin
    pin = hashlib.sha256(ca.read_bytes()).hexdigest()
    children = []
    committed, release_response, handler_done = (threading.Event() for _ in range(3))
    requests, lost_posts, remote_errors = [], [], []
    try:
        publisher = OriginalGSPObservationPublisher(recorder, box)
        publisher.bind(
            dict(server=url, ca_sha256=pin), expected_head=recorder.journal.state()["head"]
        )
        raw = retain(s)
        assert_ancestry(capture, capture.last_user_task_view, 1)
        capture.close(reason="Planned", expected_head=recorder.journal.state()["head"])
        bundle = recorder.journal.bundle()
        sid = capture.scope.capture_epoch
        rows = projection_rows(bundle, recorder.target.pod_uid, box.registered)[sid]
        native_raw = next(r for r in bundle["records"] if r["body"]["kind"] == "GSPDiagnosticRaw")
        fragments = [
            r["sequence"]
            for r in rows
            if r["projection"][0].get("record_fragment", {}).get("record_sha256")
            == digest(native_raw)
        ]
        assert len(fragments) > 2
        middle = fragments[len(fragments) // 2]
        assert fragments[0] < middle < fragments[-1]
        s |= dict(box=box, recorder=recorder)
        obs = provenance.register(h, s, "scoped-token")
        registration, directory = deepcopy(box.registered), box.directory
        credit_setup(h)
        assert Scheduler(h.db.uow, h.runtime).admit(
            credit_prepared(h, submit, "process-restart-credit")
        )
        tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
        before = {t: query(h, f"SELECT * FROM control.{t} ORDER BY 1") for t in tables}
        assert before["credit_holds"][0]["initial_microcredits"] > 0
        store = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
        h.db.archive_store = store
        publisher.copy()
        saved = box.c.execute(
            "SELECT session,seq,raw,envelope FROM batches ORDER BY session,seq"
        ).fetchall()
        box.close()  # Parent holds neither SQLite connection nor inherited writer in exec children.
        s["port"]["live"] = False
        monkeypatch.setattr(capture, "_sample", lambda: pytest.fail("relay cannot resample"))

        def api(method, path, payload):
            response = h.client.request(
                method, path, json=payload, headers={"Authorization": "Bearer " + obs[2]}
            )
            batch = verify_envelope(payload, registration) if method == "POST" else None
            requests.append(
                (
                    method,
                    path,
                    batch["session_id"] if batch else None,
                    batch["sequence"] if batch else None,
                )
            )
            if batch and (batch["session_id"], batch["sequence"]) == (sid, middle):
                lost_posts.append(response.status_code)
                if len(lost_posts) == 1:
                    if response.status_code != 200:
                        remote_errors.append(response.status_code)
                    committed.set()  # Actual API transaction has completed, no reply/ACK yet.
                    if not release_response.wait(30):
                        remote_errors.append("TEST response barrier timed out")
                    handler_done.set()
                    return 0, None  # Drop only this TEST transport reply; never edit a receipt.
            return response.status_code, response.json()

        transport["TEST_protocol"] = api
        conf, token = tmp_path / "relay-registration.json", tmp_path / "relay.token"
        conf.write_bytes(canonical(registration))
        token.write_text(obs[2])
        conf.chmod(0o600)
        token.chmod(0o600)
        # Public registration and source transport credential only, never native/source signing keys.
        argv = [
            sys.executable,
            "-B",
            "-m",
            "gpu_platform_agent.observation_outbox",
            "flush",
            "--directory",
            str(directory),
            "--registration",
            str(conf),
            "--url",
            url,
            "--token-file",
            str(token),
            "--ca-file",
            str(ca),
            "--ca-sha256",
            pin,
            "--connect-address",
            "127.0.0.1",
            "--verify-archives",  # This acceptance requires CURRENT archive read-back, not metadata ACK alone.
        ]
        environment = {
            k: v
            for k, v in os.environ.items()
            if k in {"PATH", "HOME", "LANG", "LC_ALL", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE"}
        }

        def launch(command):
            child = subprocess.Popen(
                command,
                env=environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                close_fds=True,
            )
            children.append(child)
            return child

        def finish(child):
            out, err = child.communicate(timeout=45)
            assert child.returncode == 0, err
            return json.loads(out)

        first = launch(argv)
        assert committed.wait(30), first.poll()
        assert not remote_errors and lost_posts == [200] and first.poll() is None
        first.kill()  # Exact Popen child, not a host service, observer, kernel or PG process.
        first.communicate(timeout=10)
        assert first.returncode == -signal.SIGKILL
        release_response.set()
        assert handler_done.wait(10)
        receipt_before = query(
            h,
            "SELECT * FROM control.observation_batches WHERE session_id=%s ORDER BY sequence",
            (sid,),
        )
        assert len(receipt_before) == middle
        assert "raw" not in gsp_observation.prefix(rows[:middle], registration)

        def local():
            with_box = ObservationOutbox(directory, registration, existing_only=True)
            try:
                assert with_box.private_key is None
                assert (
                    with_box.c.execute(
                        "SELECT session,seq,raw,envelope FROM batches ORDER BY session,seq"
                    ).fetchall()
                    == saved
                )
                return with_box.status(), with_box.c.execute(
                    "SELECT session,seq,receipt FROM acks ORDER BY session,seq"
                ).fetchall()
            finally:
                with_box.close()

        status, acknowledgements = local()
        assert not status["quarantined"] and (sid, middle) not in {
            (row[0], row[1]) for row in acknowledgements
        }
        assert set(p.name for p in directory.iterdir()) == {"observation.sqlite"}
        if recovery == "revoked":
            revoke(h, obs)
            denied = launch(argv)
            out, err = denied.communicate(timeout=45)
            assert denied.returncode != 0 and b"Observation HTTP 401" in err and not out
            assert local() == (status, acknowledgements)
            assert (
                query(
                    h,
                    "SELECT * FROM control.observation_batches WHERE session_id=%s ORDER BY sequence",
                    (sid,),
                )
                == receipt_before
            )
            assert current(h, sid).json()["state"] == "RevokedOrSuperseded"
        else:
            if recovery == "archive-unavailable":
                proof = verify(h, (obs, rows, store), middle)
                original = store.root / proof["object_hash"]
                moved = tmp_path / "TEST-temporarily-unavailable-middle-Raw-archive"
                original.rename(moved)  # Only this fresh fixture's known archive object.
                try:
                    count = len(requests)
                    denied = launch(argv)
                    out, err = denied.communicate(timeout=45)
                    assert denied.returncode != 0 and b"Observation HTTP 503" in err and not out
                    assert local() == (status, acknowledgements)
                    assert not any(method == "POST" for method, *_ in requests[count:])
                    assert (
                        query(
                            h,
                            "SELECT * FROM control.observation_batches WHERE session_id=%s ORDER BY sequence",
                            (sid,),
                        )
                        == receipt_before
                    )
                    assert {
                        t: query(h, f"SELECT * FROM control.{t} ORDER BY 1") for t in tables
                    } == before
                finally:
                    moved.rename(original)  # Restore the same original bytes, not a new object.
            if recovery == "bad-CA":
                bad = list(argv)
                bad[bad.index("--ca-sha256") + 1] = "f" * 64
                count = len(requests)
                rejected = launch(bad)
                out, err = rejected.communicate(timeout=45)
                assert rejected.returncode != 0 and b"InvalidPinnedObservationCA" in err and not out
                assert len(requests) == count and local() == (status, acknowledgements)
            # Two fresh execs race on the same retained SQLite, never inherit the dead relay.
            second, third = launch(argv), launch(argv)
            results = [finish(second), finish(third)]
            assert len({c.pid for c in children}) == len(children)
            assert all(
                not r["quarantined"] and not r["accounting_eligible"] and not r["execution_enabled"]
                for r in results
            )
            assert sum(r["delivered"] for r in results) == len(saved) - len(acknowledgements)
            assert all(r["acknowledged"] == len(saved) for r in results)
            assert local()[0]["acknowledged"] == len(saved) and lost_posts == [200]
            assert (
                query(
                    h,
                    "SELECT * FROM control.observation_batches WHERE session_id=%s ORDER BY sequence",
                    (sid,),
                )[:middle]
                == receipt_before
            )
            restored = []
            for row in rows:
                assert verify(h, (obs, rows, store), row["sequence"])["state"] == "ArchiveVerified"
                answer = export(h, (obs, rows, store), row["sequence"])
                assert answer.status_code == 200
                restored.append(answer.json()["envelope"]["body"]["batch"])
            assert restored == rows
            recovered = gsp_observation.prefix(restored, registration)
            assert canonical(recovered["raw"]) == canonical(raw)
            assert recovered["end"]["reason"] == "Planned"
            verified = finish(launch(argv))  # Archive read-back was required from the first relay.
            assert verified["delivered"] == 0 and verified["acknowledged"] == len(saved)
            assert lost_posts == [200] and local()[0]["acknowledged"] == len(saved)
        assert recorder.journal.bundle() == bundle
        assert not recorder.journal.state()["release_verified"]
        assert {t: query(h, f"SELECT * FROM control.{t} ORDER BY 1") for t in tables} == before
        assert not remote_errors and set(transport["sni"]) == {"observation.pilot.test"}
        assert all(host == url.removeprefix("https://") for _, _, host in transport["requests"])
    finally:
        release_response.set()
        for child in children:
            if child.poll() is None:
                child.kill()
            child.communicate(timeout=10)
        box.close()
