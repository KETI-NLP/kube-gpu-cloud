"""Anchor every S1 Critical/High attack prerequisite to the pinned raw report.

Scanner text and package presence are not evidence of runtime reachability or a waiver.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from scripts.triage_nri_s1_vulnerabilities import build_queue
from scripts.verify_nri_s1_grype_scan import hash_private_db
from scripts.verify_nri_s1_syft_sbom import read_private_json
from scripts.verify_nri_s1_vendor_status import verify_snapshot

CLASSES = {
    "crafted_archive",
    "crafted_database_or_sql",
    "library_api_input",
    "network_protocol_input",
    "local_command_input",
    "privileged_path_operation",
    "interpreter_input",
}


def verify_prerequisites(report, sbom, vendor, catalog):
    """Require a scoped trigger for each match, leaving all exposure decisions open."""
    queue = build_queue(report, sbom)
    vendor_result = verify_snapshot(queue, sbom, vendor)
    if not isinstance(catalog, dict) or set(catalog) != {"report_sha256", "rows"}:
        raise ValueError("S1PrerequisiteCatalogInvalid")
    rows = catalog["rows"]
    if not isinstance(rows, list) or len(rows) != queue["critical_high_ids"]:
        raise ValueError("S1PrerequisiteCoverageMismatch")
    by_id = {item["id"]: item for item in vendor_result["reviewed"]}
    descriptions = {}
    for match in report["matches"]:
        vuln = match["vulnerability"]
        if vuln["id"] in by_id:
            descriptions.setdefault(vuln["id"], []).append(vuln.get("description"))
    seen = set()
    reviewed = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "input_class", "description_anchor"}:
            raise ValueError("S1PrerequisiteRowInvalid")
        vuln_id, kind, anchor = (row[key] for key in ("id", "input_class", "description_anchor"))
        if not isinstance(vuln_id, str) or vuln_id not in by_id or vuln_id in seen:
            raise ValueError("S1PrerequisiteCoverageMismatch")
        seen.add(vuln_id)
        if (
            not isinstance(kind, str)
            or kind not in CLASSES
            or not isinstance(anchor, str)
            or not 4 <= len(anchor) <= 96
        ):
            raise ValueError("S1PrerequisiteRowInvalid")
        if any(
            not isinstance(desc, str) or anchor.casefold() not in desc.casefold()
            for desc in descriptions[vuln_id]
        ):
            raise ValueError("S1PrerequisiteAnchorMismatch")
        reviewed.append(
            {
                **row,
                "source_package": by_id[vuln_id]["source_package"],
                "vendor_status": by_id[vuln_id]["vendor_status"],
                "scope_conflict": by_id[vuln_id]["scope_conflict"],
                "runtime_reachability": "unproven",
                "review_state": "pending",
            }
        )
    if seen != set(by_id):
        raise ValueError("S1PrerequisiteCoverageMismatch")
    return {
        "critical_high_ids": len(reviewed),
        "input_class_ids": dict(sorted(Counter(row["input_class"] for row in reviewed).items())),
        "scope_conflict_ids": vendor_result["scope_conflict_ids"],
        "reviewed": sorted(reviewed, key=lambda row: row["id"]),
        "all_runtime_reachability_unproven": True,
        "vulnerability_acceptance": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verify pinned S1 CVE prerequisite catalog")
    for name in ("report", "sbom", "db"):
        parser.add_argument("--" + name, required=True)
        parser.add_argument("--" + name + "-sha256", required=True)
    parser.add_argument("--vendor", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    args = parser.parse_args(argv)
    report = read_private_json(args.report, args.report_sha256)
    sbom = read_private_json(args.sbom, args.sbom_sha256)
    db_bytes = hash_private_db(args.db, args.db_sha256)
    with args.vendor.open(encoding="utf-8") as stream:
        vendor = json.load(stream)
    with args.catalog.open(encoding="utf-8") as stream:
        catalog = json.load(stream)
    if not isinstance(catalog, dict) or catalog.get("report_sha256") != args.report_sha256:
        raise ValueError("S1PrerequisiteReportMismatch")
    result = verify_prerequisites(report, sbom, vendor, catalog)
    result["db_bytes_verified"] = db_bytes
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
