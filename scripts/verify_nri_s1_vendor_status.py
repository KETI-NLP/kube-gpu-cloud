"""Cross-check a dated vendor-status transcription against the pinned S1 queue.

This does not independently fetch advisories or authorize vulnerability waivers.
"""

import argparse
import json
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

from scripts.triage_nri_s1_vulnerabilities import build_queue
from scripts.verify_nri_s1_grype_scan import hash_private_db
from scripts.verify_nri_s1_syft_sbom import read_private_json

DEBIAN_STATES = {
    "vulnerable",
    "vulnerable (no DSA)",
    "vulnerable (no DSA, postponed)",
}
PYTHON_STATE = "affected in CPython advisory"
SCOPE_CONFLICTS = {"CVE-2026-13221", "CVE-2026-19499", "CVE-2026-85091"}
PYTHON_ADVISORY = (
    "https://mail.python.org/archives/list/security-announce%40python.org/"
    "thread/EFJWGAZJA56AKSBR2WHMHQZO7RRLZPRH/"
)


def source_packages(sbom):
    """Use Syft's dpkg source metadata; a missing field means package == source."""
    packages = {}
    for component in sbom["components"]:
        properties = component.get("properties", [])
        kinds = [
            row.get("value")
            for row in properties
            if isinstance(row, dict) and row.get("name") == "syft:package:type"
        ]
        if len(kinds) != 1 or kinds[0] not in {"deb", "binary"}:
            continue
        sources = [
            row.get("value")
            for row in properties
            if isinstance(row, dict) and row.get("name") == "syft:metadata:source"
        ]
        if len(sources) > 1 or (sources and (not isinstance(sources[0], str) or not sources[0])):
            raise ValueError("S1VendorSourceMetadataInvalid")
        key = (kinds[0], component.get("name"), component.get("version"))
        source = sources[0] if sources else component["name"]
        if key in packages and packages[key] != source:
            raise ValueError("S1VendorPackageDuplicate")
        packages[key] = source
    return packages


def verify_snapshot(queue, sbom, snapshot):
    """Require one dated, unresolved, source-mapped vendor row for each CVE."""
    if not isinstance(snapshot, dict) or set(snapshot) != {"observed_at_utc", "rows"}:
        raise ValueError("S1VendorSnapshotInvalid")
    try:
        observed = datetime.fromisoformat(snapshot["observed_at_utc"].replace("Z", "+00:00"))
    except (TypeError, AttributeError, ValueError) as exc:
        raise ValueError("S1VendorTimeInvalid") from exc
    if observed.tzinfo is None or observed > datetime.now(UTC) + timedelta(minutes=5):
        raise ValueError("S1VendorTimeInvalid")
    rows = snapshot["rows"]
    if not isinstance(rows, list) or len(rows) != queue["critical_high_ids"]:
        raise ValueError("S1VendorCoverageMismatch")
    packages = source_packages(sbom)
    by_id = {item["id"]: item for item in queue["queue"]}
    seen = set()
    reviewed = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {
            "id",
            "source_package",
            "vendor_status",
            "scope_conflict",
        }:
            raise ValueError("S1VendorRowInvalid")
        if any(
            not isinstance(row[key], str) or not row[key]
            for key in ("id", "source_package", "vendor_status")
        ):
            raise ValueError("S1VendorRowInvalid")
        vuln_id = row["id"]
        if vuln_id in seen or vuln_id not in by_id:
            raise ValueError("S1VendorCoverageMismatch")
        seen.add(vuln_id)
        item = by_id[vuln_id]
        sources = {
            packages[(entry["package_type"], entry["package"], entry["installed"])]
            for entry in item["rows"]
        }
        if sources != {row["source_package"]}:
            raise ValueError("S1VendorSourceMismatch")
        is_python = sources == {"python"} and item["rows"][0]["match_type"] == "cpe-match"
        if (is_python and row["vendor_status"] != PYTHON_STATE) or (
            not is_python and row["vendor_status"] not in DEBIAN_STATES
        ):
            raise ValueError("S1VendorStatusInvalid")
        if type(row["scope_conflict"]) is not bool or row["scope_conflict"] != (
            vuln_id in SCOPE_CONFLICTS
        ):
            raise ValueError("S1VendorScopeConflictUntracked")
        reviewed.append(
            {
                **row,
                "reference": (
                    PYTHON_ADVISORY
                    if is_python
                    else "https://security-tracker.debian.org/tracker/" + vuln_id
                ),
                "review_state": "pending",
            }
        )
    if seen != set(by_id):
        raise ValueError("S1VendorCoverageMismatch")
    return {
        "observed_at_utc": snapshot["observed_at_utc"],
        "critical_high_ids": len(reviewed),
        "vendor_status_ids": dict(
            sorted(Counter(row["vendor_status"] for row in reviewed).items())
        ),
        "scope_conflict_ids": sorted(row["id"] for row in reviewed if row["scope_conflict"]),
        "reviewed": sorted(reviewed, key=lambda row: row["id"]),
        "all_reviews_pending": True,
        "vulnerability_acceptance": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verify dated S1 vendor-status transcription")
    for name in ("report", "sbom", "db"):
        parser.add_argument("--" + name, required=True)
        parser.add_argument("--" + name + "-sha256", required=True)
    parser.add_argument("--snapshot", type=Path, required=True)
    args = parser.parse_args(argv)
    report = read_private_json(args.report, args.report_sha256)
    sbom = read_private_json(args.sbom, args.sbom_sha256)
    db_bytes = hash_private_db(args.db, args.db_sha256)
    with args.snapshot.open(encoding="utf-8") as stream:
        snapshot = json.load(stream)
    result = verify_snapshot(build_queue(report, sbom), sbom, snapshot)
    result["db_bytes_verified"] = db_bytes
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
