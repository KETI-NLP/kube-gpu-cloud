"""Build a review queue from pinned S1 scan evidence, never an approval decision."""

import argparse
import json
from collections import Counter, defaultdict

from scripts.verify_nri_s1_grype_scan import hash_private_db, verify
from scripts.verify_nri_s1_syft_sbom import read_private_json

REVIEW_LEVELS = {"Critical", "High"}
FIX_STATES = {"fixed", "not-fixed", "wont-fix", "unknown"}
FIRST_PARTY = {
    "gpu-platform-agent",
    "gpu-platform-contracts",
    "gpu-platform-evidence",
    "gpu-platform-training-sdk",
}


def build_queue(report, sbom):
    """Reject invalid evidence and preserve every high-priority row for human review."""
    scan = verify(report, sbom)
    target = report["source"]["target"]
    metadata = sbom.get("metadata")
    source_component = metadata.get("component") if isinstance(metadata, dict) else None
    if (
        not isinstance(source_component, dict)
        or source_component.get("name") != "/image.tar"
        or target.get("imageID") != source_component.get("bom-ref")
        or target.get("manifestDigest") != source_component.get("version")
        or not str(target.get("manifestDigest", "")).startswith("sha256:")
    ):
        raise ValueError("S1TriageSourceMismatch")
    groups = defaultdict(list)
    seen = set()
    for match in report["matches"]:
        vuln = match["vulnerability"]
        if vuln["severity"] not in REVIEW_LEVELS:
            continue
        artifact = match["artifact"]
        key = (vuln["id"], artifact["type"], artifact["name"], artifact["version"])
        if key in seen:
            raise ValueError("S1TriageDuplicateMatch")
        seen.add(key)
        state = vuln["fix"]["state"] or "unknown"
        fixed_versions = vuln["fix"].get("versions", [])
        kinds = sorted({detail["type"] for detail in match["matchDetails"]})
        if (
            state not in FIX_STATES
            or len(kinds) != 1
            or not isinstance(fixed_versions, list)
            or any(not isinstance(version, str) for version in fixed_versions)
        ):
            raise ValueError("S1TriageMatchUnsupported")
        namespace = vuln.get("namespace")
        if not isinstance(namespace, str) or not namespace:
            raise ValueError("S1TriageNamespaceMissing")
        if (kinds[0] == "cpe-match") != (namespace == "nvd:cpe"):
            raise ValueError("S1TriageMatcherNamespaceMismatch")
        groups[vuln["id"]].append(
            {
                "package_type": artifact["type"],
                "package": artifact["name"],
                "installed": artifact["version"],
                "severity": vuln["severity"],
                "namespace": namespace,
                "match_type": kinds[0],
                "fix_state_in_db": state,
                "fixed_versions_in_db": fixed_versions,
                "review_state": "pending",
            }
        )
    queue = []
    for vuln_id, rows in sorted(groups.items()):
        if len({row["severity"] for row in rows}) != 1:
            raise ValueError("S1TriageSeverityConflict")
        queue.append(
            {
                "id": vuln_id,
                "severity": rows[0]["severity"],
                "rows": sorted(rows, key=lambda row: (row["package_type"], row["package"])),
                "review_state": "pending",
            }
        )
    if sum(len(item["rows"]) for item in queue) != sum(
        scan["severity_rows"].get(level, 0) for level in REVIEW_LEVELS
    ):
        raise ValueError("S1TriageCoverageMismatch")
    present = set()
    license_missing = set()
    for component in sbom["components"]:
        name = component.get("name")
        kinds = [
            row.get("value")
            for row in component.get("properties", [])
            if isinstance(row, dict) and row.get("name") == "syft:package:type"
        ]
        if name in FIRST_PARTY and kinds == ["python"]:
            if name in present:
                raise ValueError("S1TriageFirstPartyDuplicate")
            present.add(name)
            if not component.get("licenses"):
                license_missing.add(name)
    if present != FIRST_PARTY:
        raise ValueError("S1TriageFirstPartyMissing")
    methods = Counter(row["match_type"] for item in queue for row in item["rows"])
    states = Counter(row["fix_state_in_db"] for item in queue for row in item["rows"])
    return {
        "scanner_version": scan["scanner_version"],
        "db_schema": scan["db_schema"],
        "db_built": scan["db_built"],
        "scan_time": scan["scan_time"],
        "critical_high_rows": sum(len(item["rows"]) for item in queue),
        "critical_high_ids": len(queue),
        "match_type_rows": dict(sorted(methods.items())),
        "fix_state_rows": dict(sorted(states.items())),
        "first_party_license_metadata_missing": sorted(license_missing),
        "queue": queue,
        "all_reviews_pending": True,
        "vulnerability_acceptance": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build pinned S1 vulnerability review queue")
    for name in ("report", "sbom", "db"):
        parser.add_argument("--" + name, required=True)
        parser.add_argument("--" + name + "-sha256", required=True)
    args = parser.parse_args(argv)
    report = read_private_json(args.report, args.report_sha256)
    sbom = read_private_json(args.sbom, args.sbom_sha256)
    db_bytes = hash_private_db(args.db, args.db_sha256)
    result = build_queue(report, sbom)
    result["db_bytes_verified"] = db_bytes
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
