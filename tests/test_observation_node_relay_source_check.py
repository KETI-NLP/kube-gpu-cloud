"""Read-only source checking with signed fixtures and a fresh /tmp PostgreSQL API."""

# ruff: noqa: F811
import base64
import copy
import hashlib
import json
import sqlite3
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform_evidence import canonical, digest
from test_observation_archive import archived, verify  # noqa: F401
from test_observation_archive_outbox import ArchiveRemote
from test_observation_ingest import obs  # noqa: F401
from test_prepare_observation_node_relay import local, plan, private_file  # noqa: F401

from scripts import check_observation_node_relay_source as source
from scripts.prepare_observation_node_relay import PLAN, render


class Remote:
    def __init__(self, local):
        directory, registered, target = local
        self.calls = []
        self.protocol = {
            "protocol": "observation-archive-v1",
            "enabled": True,
            "receipt_contract": "unchanged-v1",
            "local_gc": False,
            "accounting_eligible": False,
            "execution_enabled": False,
        }
        self.catalog = {
            "items": [
                {"session_id": target["session_id"], "maximum_sequence": target["retained_batches"]}
            ]
        }
        self.session = {
            "session_id": target["session_id"],
            "source_id": registered["registration"]["source_id"],
            "epoch": registered["registration"]["epoch"],
            "current_registration": True,
            "head_sequence": target["retained_batches"],
            "head_hash": target["head_hash"],
            "maximum_sequence": target["retained_batches"],
            "state": "Gap",
            "received_at": "2026-10-03T00:00:00Z",
            "accounting_eligible": False,
            "execution_enabled": False,
        }
        self.receipts, self.archives = {}, {}
        store = str(uuid4())
        with sqlite3.connect(
            (directory / "observation.sqlite").as_uri() + "?mode=ro", uri=True
        ) as c:
            for seq, raw, env in c.execute("SELECT seq,raw,envelope FROM batches ORDER BY seq"):
                raw, env = json.loads(raw), json.loads(env)
                receipt = {
                    **{
                        k: env["body"][k]
                        for k in (
                            "source_id",
                            "epoch",
                            "registration_revision",
                            "registration_digest",
                            "batch_hash",
                        )
                    },
                    "id": str(uuid4()),
                    "session_id": raw["session_id"],
                    "sequence": seq,
                    "envelope_hash": digest(env),
                    "head_sequence": seq,
                    "head_hash": digest(raw),
                    "decision": "Accepted",
                    "accounting_eligible": False,
                    "execution_enabled": False,
                }
                bundle = {
                    "schema": "observation-archive-v1",
                    "registration": registered,
                    "raw": raw,
                    "envelope": env,
                    "receipt": receipt,
                }
                self.receipts[seq] = receipt
                self.archives[seq] = {
                    "descriptor": {
                        "protocol": "observation-archive-v1",
                        "session_id": raw["session_id"],
                        "sequence": seq,
                        "receipt": receipt,
                        "state": "ArchiveVerified",
                        "archive_id": str(uuid4()),
                        "store_id": store,
                        "object_hash": digest(bundle),
                        "object_bytes": len(canonical(bundle)),
                        "hot_present": True,
                        "purged_at": None,
                        "accounting_eligible": False,
                        "execution_enabled": False,
                    },
                    "bundle": bundle,
                }

    def archive_protocol(self):
        self.calls.append("protocol")
        return copy.deepcopy(self.protocol)

    def list_sessions(self):
        self.calls.append("catalog")
        return copy.deepcopy(self.catalog)

    def get_session(self, sid):
        self.calls.append(("session", sid))
        return copy.deepcopy(self.session)

    def get_receipt(self, sid, seq):
        self.calls.append(("receipt", sid, seq))
        return copy.deepcopy(self.receipts[seq])

    def get_archive(self, sid, seq):
        self.calls.append(("archive", sid, seq))
        return copy.deepcopy(self.archives[seq])


def test_signed_readback_is_only_source_snapshot_and_never_writes(local):
    remote, value = Remote(local), plan(local)
    before = (local[0] / "observation.sqlite").read_bytes()
    report = source.inspect(remote, value)
    assert report["verified_receipts"] == report["verified_archives"] == 4
    assert report["source_get_requests"] == len(remote.calls) == 14
    assert report["session_state"] == "Gap" and report["gap_is_not_continuity"]
    for key in (
        "node_original_outbox_read_or_written",
        "closed_writer_scope_verified",
        "source_private_key_read",
        "accounting_eligible",
        "physical_release_verified",
        "execution_enabled",
    ):
        assert report[key] is False
    assert report["submitted"] == 0
    assert source.inspect(remote, value) == report
    assert (local[0] / "observation.sqlite").read_bytes() == before
    assert "fixture-sensitive-token" not in canonical(report).decode()
    assert base64.b64encode(b"fixture-sensitive-token").decode() not in canonical(report).decode()


@pytest.mark.parametrize(
    "fault",
    [
        "protocol-disabled",
        "protocol-authority",
        "catalog-missing",
        "catalog-extra",
        "catalog-duplicate",
        "session-missing",
        "session-revoked",
        "session-epoch",
        "session-source",
        "session-head",
        "session-bool",
        "session-conflict",
        "session-authority",
        "receipt-missing",
        "receipt-epoch",
        "receipt-revision-bool",
        "receipt-sequence-bool",
        "receipt-conflict",
        "receipt-authority",
        "archive-missing",
        "archive-hot",
        "archive-purged",
        "archive-authority",
        "archive-bytes-bool",
        "archive-digest",
        "archive-registration",
        "archive-registration-bool",
        "archive-signature",
        "archive-envelope",
        "archive-receipt",
        "archive-store",
        "archive-id",
        "archive-extra",
    ],
)
def test_drift_missing_and_authority_fail_without_ack_or_upload(local, fault):
    remote, value = Remote(local), plan(local)
    before = (local[0] / "observation.sqlite").read_bytes()
    receipt = remote.receipts[1]
    descriptor, bundle = remote.archives[1]["descriptor"], remote.archives[1]["bundle"]
    if fault == "protocol-disabled":
        remote.protocol["enabled"] = False
    elif fault == "protocol-authority":
        remote.protocol["accounting_eligible"] = True
    elif fault == "catalog-missing":
        remote.catalog["items"] = []
    elif fault == "catalog-extra":
        remote.catalog["items"].append({"session_id": str(uuid4()), "maximum_sequence": 1})
    elif fault == "catalog-duplicate":
        remote.catalog["items"] *= 2
    elif fault == "session-missing":
        remote.session = None
    elif fault == "session-revoked":
        remote.session["current_registration"] = False
    elif fault == "session-epoch":
        remote.session["epoch"] = str(uuid4())
    elif fault == "session-source":
        remote.session["source_id"] = str(uuid4())
    elif fault == "session-head":
        remote.session["head_hash"] = "a" * 64
    elif fault == "session-bool":
        remote.session["head_sequence"] = True
    elif fault == "session-conflict":
        remote.session["state"] = "Conflict"
    elif fault == "session-authority":
        remote.session["execution_enabled"] = True
    elif fault == "receipt-missing":
        remote.receipts[1] = None
    elif fault == "receipt-epoch":
        receipt["epoch"] = str(uuid4())
    elif fault == "receipt-revision-bool":
        receipt["registration_revision"] = True
    elif fault == "receipt-sequence-bool":
        receipt["sequence"] = True
    elif fault == "receipt-conflict":
        receipt["decision"] = "Conflict"
    elif fault == "receipt-authority":
        receipt["accounting_eligible"] = True
    elif fault == "archive-missing":
        remote.archives[1] = None
    elif fault == "archive-hot":
        descriptor["state"] = "Hot"
    elif fault == "archive-purged":
        descriptor["purged_at"] = "2026-10-03T00:00:00Z"
    elif fault == "archive-authority":
        descriptor["execution_enabled"] = True
    elif fault == "archive-bytes-bool":
        descriptor["object_bytes"] = True
    elif fault == "archive-digest":
        descriptor["object_hash"] = "a" * 64
    elif fault == "archive-registration":
        bundle["registration"] = {}
    elif fault == "archive-registration-bool":
        bundle["registration"] = copy.deepcopy(bundle["registration"])
        bundle["registration"]["registration"]["revision"] = True
    elif fault == "archive-signature":
        bundle["envelope"]["signature"] = "0" * 128
    elif fault == "archive-envelope":
        bundle["raw"]["previous_hash"] = "a" * 64
    elif fault == "archive-receipt":
        bundle["receipt"] = {}
    elif fault == "archive-store":
        descriptor["store_id"] = str(uuid4())
    elif fault == "archive-id":
        descriptor["archive_id"] = "invalid"
    elif fault == "archive-extra":
        bundle["private-key"] = "should-not-be-accepted"
    with pytest.raises((ValueError, TypeError, KeyError)):
        source.inspect(remote, value)
    assert (local[0] / "observation.sqlite").read_bytes() == before


@pytest.mark.parametrize("kind", ["protocol", "catalog", "session"])
def test_revocation_or_head_change_during_readback_rejects_snapshot(local, kind):
    remote, value = Remote(local), plan(local)
    original = remote.get_archive

    def change(sid, seq):
        response = original(sid, seq)
        if seq == 4:
            if kind == "protocol":
                remote.protocol["enabled"] = False
            elif kind == "catalog":
                remote.catalog["items"] = []
            else:
                remote.session["current_registration"] = False
        return response

    remote.get_archive = change
    with pytest.raises(ValueError):
        source.inspect(remote, value)


def test_cli_rejects_private_plan_errors_without_secret_or_remote(
    monkeypatch, local, tmp_path, capsys
):
    directory = tmp_path / "private-plan"
    directory.mkdir(mode=0o700)
    private_file(directory / PLAN, canonical(plan(local)))
    monkeypatch.setattr(
        source, "ObservationRemote", lambda *a, **k: pytest.fail("network before plan validation")
    )
    assert (
        source.main(
            [
                "--directory",
                str(directory),
                "--plan-sha256",
                "0" * 64,
                "--ca-file",
                str(tmp_path / "ca"),
            ]
        )
        == 1
    )
    output = capsys.readouterr()
    assert not output.out
    assert json.loads(output.err) == {"error": "NodeRelaySourceCheckFailed"}


def test_fresh_postgres_archive_currentness_readback_preserves_all_tables(h, archived):
    registered = archived[0][1]
    bodies = archived[1][:3]
    for seq in range(1, 4):
        verify(h, archived, seq)
    target = {
        **registered["registration"]["scope"],
        "namespace": "gpu-platform-pilot-release-v0235",
        "namespace_uid": str(uuid4()),
        "node": "workstation1",
        "expected_subject": "operator",
        "api_selector": {"app.kubernetes.io/component": "api"},
        "outbox_sha256": "a" * 64,
        "session_id": bodies[0]["session_id"],
        "retained_batches": 3,
        "head_hash": digest(bodies[-1]),
    }
    ca = b"fixture-only-not-TLS"
    value = render(
        target, registered, archived[0][2], ca, hashlib.sha256(ca).hexdigest(), str(uuid4())
    )
    tables = query(
        h, "SELECT tablename FROM pg_tables WHERE schemaname='control' ORDER BY tablename"
    )
    before = {
        r["tablename"]: query(h, 'SELECT * FROM control."' + r["tablename"] + '"') for r in tables
    }
    report = source.inspect(ArchiveRemote(h, archived[0]), value)
    assert report["verified_archives"] == report["verified_receipts"] == 3
    assert before == {
        r["tablename"]: query(h, 'SELECT * FROM control."' + r["tablename"] + '"') for r in tables
    }


@pytest.mark.parametrize("fault", [None, "remote-error", "plan-race", "ca-constructor"])
def test_cli_fixed_origin_private_token_safe_errors_and_plan_recheck(
    monkeypatch, local, tmp_path, capsys, fault
):
    value, remote = plan(local), Remote(local)
    directory = tmp_path / "private-plan"
    directory.mkdir(mode=0o700)
    file = private_file(directory / PLAN, canonical(value))
    ca = tmp_path / "ca.pem"
    captured = []

    def factory(origin, token, **kwargs):
        captured.append((origin, token, kwargs))
        if fault == "ca-constructor":
            raise ValueError("fixture-sensitive-token CA content must not be echoed")
        if fault == "remote-error":

            def fail():
                raise RuntimeError("fixture-sensitive-token API body must not be echoed")

            remote.archive_protocol = fail
        if fault == "plan-race":
            original = remote.get_archive

            def change(sid, seq):
                response = original(sid, seq)
                if seq == 4:
                    private_file(file, b"{}")
                return response

            remote.get_archive = change
        return remote

    monkeypatch.setattr(source, "ObservationRemote", factory)
    result = source.main(
        [
            "--directory",
            str(directory),
            "--plan-sha256",
            value["plan_sha256"],
            "--ca-file",
            str(ca),
            "--connect-address",
            "127.0.0.1",
        ]
    )
    output = capsys.readouterr()
    assert result == int(fault is not None)
    assert captured == [
        (
            "https://gpu-platform-api.gpu-platform-pilot-release-v0235.svc.cluster.local:8443",
            "fixture-sensitive-token",
            {
                "ca_file": ca,
                "ca_sha256": value["input_sha256"]["api-ca.pem"],
                "connect_address": "127.0.0.1",
            },
        )
    ]
    if fault is None:
        assert not output.err
        assert json.loads(output.out)["verified_archives"] == 4
    else:
        assert not output.out
        assert json.loads(output.err) == {"error": "NodeRelaySourceCheckFailed"}
    assert "fixture-sensitive-token" not in output.out + output.err
