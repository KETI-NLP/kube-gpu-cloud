"""TEST original observer/API; real CPU exec parses the bounded reader program."""

# ruff: noqa: F811
import copy
import hashlib
import json
import subprocess
import sys
from types import SimpleNamespace

import pytest
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_evidence import canonical, digest
from test_observation_ingest import batches
from test_observation_outbox import put
from test_runtime_serving_observation_barrier import scenario  # noqa: F401

from scripts import observer_outbox_reader as module


@pytest.fixture
def reader(scenario):
    s = scenario
    reads = next(iter(s.sources.values()))
    receipt = s.receipts[reads.binding["node"]["uid"]]
    calls = []

    def run(args, *, body=None):
        calls.append((args, body))
        if args[0] == "auth":
            return canonical(
                dict(status=dict(userInfo=dict(username=reads.journal.header["expected_subject"])))
            )
        wire = json.loads(body)
        compile(args[-1], "<actual-bounded-read-script>", "exec")
        assert args[0] == "exec" and args[args.index("-c") + 1] in {"observer", "publisher"}
        return canonical(
            dict(
                source_id=reads.registered["registration"]["source_id"],
                epoch=reads.registered["registration"]["epoch"],
                session_id=wire["session"],
                sequence=wire["sequence"],
                head_hash=wire["head_hash"],
                initialized_prefix_current=True,
                synchronized_prefix_current=wire["published"],
                uploaded=0,
                local_ACK_writes=0,
                source_private_key_read=False,
                observer_closed=False,
                accounting_eligible=False,
                execution_enabled=False,
            )
        )

    ca = b"TEST-public-CA"
    kube = SimpleNamespace(subject=reads.journal.header["expected_subject"], _run=run)
    r = module.ObserverOutboxReader(
        kube,
        reads.api,
        reads.journal,
        reads.registered,
        "https://gpu-platform-api.api-pilot.svc.cluster.local:8443",
        "TEST-source-only",
        ca,
        hashlib.sha256(ca).hexdigest(),
    )
    return SimpleNamespace(value=r, calls=calls, reads=reads, receipt=receipt, s=s)


def test_original_ready_current_checks_bracket_read_and_no_key_or_operator_token(reader):
    r = reader
    head = r.reads.journal.snapshot()["event_head"]
    result = r.value.initialized(r.receipt["session_id"], 2, r.receipt["head"])
    assert result["initialized_prefix_current"] and not result["synchronized_prefix_current"]
    assert r.reads.journal.snapshot()["event_head"] == head
    for args, body in r.calls:
        if args[0] == "exec":
            wire = json.loads(body)
            assert (
                "token" not in wire
                and "ca" not in wire
                and "private_key" not in wire
                and wire["ready_digest"]
            )


@pytest.mark.parametrize("fault", ["observer", "subject", "registration", "response", "post-UID"])
def test_original_identity_or_response_drift_never_returns_current_prefix(reader, fault):
    r = reader
    run = r.value.kubernetes._run
    pod = r.reads.api.objects[
        module.lifecycle._path(r.reads.journal.plan[module.lifecycle.SESSION_INDEX])
    ]
    if fault == "observer":
        pod["status"]["containerStatuses"][0]["ready"] = False
    if fault == "registration":
        r.value.registered["registration"]["epoch"] = "00000000-0000-0000-0000-000000000001"
    if fault in ("subject", "response", "post-UID"):

        def modified(args, *, body=None):
            raw = run(args, body=body)
            if fault == "subject" and args[0] == "auth":
                return canonical(dict(status=dict(userInfo=dict(username="foreign"))))
            if fault == "response" and args[0] == "exec":
                out = json.loads(raw)
                out["local_ACK_writes"] = 1
                return canonical(out)
            if fault == "post-UID" and args[0] == "exec":
                pod["metadata"]["uid"] = "00000000-0000-0000-0000-000000000001"
            return raw

        r.value.kubernetes._run = modified
    with pytest.raises(ValueError):
        r.value.initialized(r.receipt["session_id"], 2, r.receipt["head"])
    if fault in ("observer", "subject", "registration"):
        assert not any(args[0] == "exec" for args, _ in r.calls)


def test_exec_script_rejects_absent_ready_file_before_source_network(reader, tmp_path):
    r = reader
    r.value.initialized(r.receipt["session_id"], 2, r.receipt["head"])
    args, body = next((a, b) for a, b in r.calls if a[0] == "exec")
    wire = json.loads(body)
    wire["directory"] = str(tmp_path / "missing" / "outbox")
    # A TEST remote avoids CA parsing/network; real subprocess still performs
    # the original ready-file checks, cleanup and imported image-compatible code.
    wire["code"] += "\nclass ObservationRemote:\n def __init__(self,*args,**kw):pass\n"
    out = subprocess.run(
        [sys.executable, "-I", "-B", "-c", args[-1]], input=canonical(wire), capture_output=True
    )
    assert (
        out.returncode != 0
        and b"FileNotFoundError" in out.stderr
        and not (tmp_path / "missing").exists()
    )


def test_actual_CPU_child_reads_signed_initialization_without_network_or_key(reader, tmp_path):
    r = reader
    r.value.initialized(r.receipt["session_id"], 2, r.receipt["head"])
    args, body = next((a, b) for a, b in r.calls if a[0] == "exec")
    wire = json.loads(body)
    registered = r.reads.registered
    key = (r.reads.journal.options["source_directory"] / "private.key").read_text().strip()
    directory = tmp_path / "original" / "outbox"
    writer = ObservationOutbox(directory, registered, key)
    rows = batches(registered)
    try:
        for row in rows[:2]:
            put(writer, row)
        ready = copy.deepcopy(r.receipt)
        ready.update(session_id=rows[0]["session_id"], head=digest(rows[1]))
        path = directory.parent / "nri-runtime-ready.json"
        path.write_bytes(canonical(ready))
        path.chmod(0o600)
        wire.update(
            directory=str(directory),
            session=ready["session_id"],
            head_hash=ready["head"],
            ready_digest=digest(ready),
        )
        original = hashlib.sha256((directory / "observation.sqlite").read_bytes()).hexdigest()
        out = subprocess.run(
            [sys.executable, "-I", "-B", "-c", args[-1]], input=canonical(wire), capture_output=True
        )
        assert out.returncode == 0, out.stderr
        result = json.loads(out.stdout)
        assert result["initialized_prefix_current"] and not result["synchronized_prefix_current"]
        assert (
            not result["source_private_key_read"]
            and result["uploaded"] == result["local_ACK_writes"] == 0
        )
        assert (
            hashlib.sha256((directory / "observation.sqlite").read_bytes()).hexdigest() == original
            and writer.status()["acknowledged"] == 0
        )
    finally:
        writer.close()
