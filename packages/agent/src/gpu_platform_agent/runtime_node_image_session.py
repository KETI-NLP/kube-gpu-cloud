"""Measure the two installed OCI archives once for a reviewed node attempt."""

import hashlib
import json
import sqlite3
from contextlib import ExitStack, closing
from datetime import datetime
from pathlib import Path

from gpu_platform_evidence import canonical

from gpu_platform_agent.runtime_prepared_images import PreparedExecutionImages, image_inputs


def _reviewed_identity(report):
    start = report["start_input"]
    preparation = report["preparation"]
    if (
        start["state"] != "StartInputVerified"
        or start["session_opened"] is not False
        or preparation["attempt_id"] != start["attempt_id"]
        or preparation["system_pod_create"] is not False
    ):
        raise ValueError("reviewed node preparation rejected")
    node = {
        k: report[k]
        for k in (
            "deployment_id",
            "scope_id",
            "cluster_uid",
            "workload_namespace_uid",
            "node",
            "node_uid",
            "boot_id",
            "architecture",
            "service_account",
            "service_account_uid",
            "reporter_pod_uid",
        )
    }
    placement = {
        k: preparation[k]
        for k in (
            "runtime_class_uid",
            "handler",
            "issued_at",
            "expires_at",
            "attempt_id",
        )
    }
    return canonical({"node": node, "placement": placement, "start": start})


def prepare_reviewed_start(database, selection, report, clock, current_report, *, serve=None):
    """Return only the start request committed by this authenticated node Pod."""
    identity = _reviewed_identity(report)

    def current():
        fresh = current_report()
        if _reviewed_identity(fresh) != identity:
            raise ValueError("reviewed node preparation identity changed")
        return fresh["start_input"]

    with ExitStack() as lifetime:
        _, request, check_images = _prepare(
            database,
            selection,
            report,
            clock,
            current,
            identity,
            child_lifetime=lifetime if serve is not None else None,
        )
        start = json.loads(request)
        if serve is not None:
            if check_images is None:
                raise ValueError("original preparation process is no longer available")

            def read():
                check_images()
                wire = read_reviewed_original_start(database, start, clock, current_report)
                check_images()
                return json.loads(wire)

            serve(read)
        return start


def prepare_once(database, selection, report, clock, verify):
    receipt, _, _ = _prepare(database, selection, report, clock, verify, None)
    return receipt


def _prepare(database, selection, report, clock, verify, reviewed_identity, *, child_lifetime=None):
    start = report["start_input"]
    attempt = start["attempt_id"]
    selected = image_inputs(selection)
    if any(v["architecture"] != report["architecture"] for v in selected.values()):
        raise ValueError("node preparation architecture changed")
    node = {
        k: report[k]
        for k in (
            "deployment_id",
            "scope_id",
            "cluster_uid",
            "workload_namespace_uid",
            "node_uid",
            "boot_id",
            "service_account_uid",
            "architecture",
        )
    }
    # The original approved Pod owns a production measurement. A replacement
    # must not attach its UID to a receipt created by a different process.
    if "reporter_pod_uid" in report:
        node["reporter_pod_uid"] = report["reporter_pod_uid"]
    details = {"node": node, "approval": start, "images": selected}
    if reviewed_identity is not None:
        details["reviewed_identity_sha256"] = hashlib.sha256(reviewed_identity).hexdigest()
    binding = canonical(details)

    def current():
        if (
            start["state"] != "StartInputVerified"
            or start["session_opened"] is not False
            or verify() != start
            or clock() >= datetime.fromisoformat(start["valid_until"])
        ):
            raise ValueError("node preparation approval changed")

    current()
    with closing(sqlite3.connect(database, isolation_level="IMMEDIATE")) as db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute(
            "CREATE TABLE IF NOT EXISTS preparation "
            "(attempt TEXT PRIMARY KEY, binding BLOB NOT NULL, receipt BLOB)"
        )
        if "reporter_pod_uid" in node:
            db.execute(
                "CREATE TABLE IF NOT EXISTS original_start "
                "(attempt TEXT PRIMARY KEY, request BLOB NOT NULL)"
            )
        # Commit the claim before image IO. An interrupted verifier cannot be rerun
        # by a replacement Pod, even when no measurement bytes were committed.
        with db:
            won = db.execute(
                "INSERT INTO preparation(attempt, binding) VALUES(?, ?) "
                "ON CONFLICT(attempt) DO NOTHING",
                (attempt, binding),
            ).rowcount
            original_binding, receipt = db.execute(
                "SELECT binding, receipt FROM preparation WHERE attempt=?", (attempt,)
            ).fetchone()
        if original_binding != binding:
            raise ValueError("node preparation attempt already bound")
        check_images = None
        if won:
            current()
            if child_lifetime is None:
                receipt = canonical(PreparedExecutionImages(selected).measurements())
            else:
                from gpu_platform_agent.runtime_kubelet_images import PreparedKubeletChild

                child = PreparedKubeletChild(selected)
                child_lifetime.callback(child.close)
                child.prepare(report_images=True)
                receipt = child.original_measurements()
                check_images = child.check_images
            current()
            with db:
                db.execute("UPDATE preparation SET receipt=? WHERE attempt=?", (receipt, attempt))
                if "reporter_pod_uid" in node:
                    db.execute(
                        "INSERT INTO original_start(attempt, request) VALUES (?, ?)",
                        (attempt, canonical(original_start(report, receipt))),
                    )
        elif receipt is None:
            raise ValueError("node preparation incomplete")
        wire = None
        if "reporter_pod_uid" in node:
            wire = read_original_start(
                database,
                original_start(report, receipt),
                clock,
                verify,
                reviewed_identity=reviewed_identity,
            )
        else:
            current()
        return receipt, wire, check_images


def original_start(report, receipt):
    start = report["start_input"]
    return {
        "action": "StartOriginalSession",
        **{
            key: report[key]
            for key in ("deployment_id", "cluster_uid", "scope_id", "node_uid", "boot_id")
        },
        "namespace_uid": report["workload_namespace_uid"],
        "sender_pod_uid": report["reporter_pod_uid"],
        **{key: start[key] for key in ("attempt_id", "review_uid", "request_uid", "valid_until")},
        "prepared_images_sha256": hashlib.sha256(receipt).hexdigest(),
    }


def read_reviewed_original_start(database, request, clock, current_report):
    """Reopen the committed node request with the current projected Pod identity."""
    report = current_report()
    identity = _reviewed_identity(report)

    def approval():
        fresh = current_report()
        if identity != _reviewed_identity(fresh):
            raise ValueError("reviewed node preparation identity changed")
        return fresh["start_input"]

    return read_original_start(database, request, clock, approval, reviewed_identity=identity)


def read_original_start(database, request, clock, verify, *, reviewed_identity=None):
    """Read the exact committed request while this Pod's start approval is current."""
    wire = canonical(request)

    def current():
        approval = verify()
        if (
            approval["state"] != "StartInputVerified"
            or approval["session_opened"] is not False
            or any(
                approval[k] != request[k]
                for k in ("attempt_id", "request_uid", "review_uid", "valid_until")
            )
            or clock() >= datetime.fromisoformat(request["valid_until"])
        ):
            raise ValueError("original start approval changed")

    current()
    uri = Path(database).absolute().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        row = db.execute(
            "SELECT original_start.request, preparation.receipt, preparation.binding FROM original_start "
            "JOIN preparation USING (attempt) WHERE attempt=?",
            (request["attempt_id"],),
        ).fetchone()
    if (
        row is None
        or row[0] != wire
        or hashlib.sha256(row[1]).hexdigest() != request["prepared_images_sha256"]
        or (
            reviewed_identity is not None
            and json.loads(row[2]).get("reviewed_identity_sha256")
            != hashlib.sha256(reviewed_identity).hexdigest()
        )
    ):
        raise ValueError("original start request changed")
    current()
    return row[0]
