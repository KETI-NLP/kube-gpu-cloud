"""Replay a pinned S1 CVE review against a rebuilt image's independent scan.

Only scanner-observation equivalence is portable. Runtime reachability and any
release/installation authority are deliberately outside this contract.
"""

import argparse
import json
from pathlib import Path

from scripts.verify_nri_s1_cve_prerequisites import verify_prerequisites
from scripts.verify_nri_s1_grype_scan import hash_private_db
from scripts.verify_nri_s1_syft_sbom import read_private_json


def _package_records(sbom):
    records = []
    for component in sbom["components"]:
        properties = component.get("properties", [])
        kinds = [
            item.get("value")
            for item in properties
            if isinstance(item, dict) and item.get("name") == "syft:package:type"
        ]
        if len(kinds) != 1 or kinds[0] not in {"deb", "binary", "python"}:
            continue
        sources = [
            item.get("value")
            for item in properties
            if isinstance(item, dict) and item.get("name") == "syft:metadata:source"
        ]
        if len(sources) > 1:
            raise ValueError("S1ReviewPackageMetadataInvalid")
        records.append(
            (
                kinds[0],
                component.get("name"),
                component.get("version"),
                sources[0] if sources else None,
                json.dumps(component.get("licenses", []), sort_keys=True),
            )
        )
    # Syft may emit distinct components with the same package identity. Keep
    # multiplicity, and canonicalize to avoid None/string ordering ambiguity.
    return sorted(json.dumps(record, sort_keys=True) for record in records)


def replay_review(
    old_report,
    old_sbom,
    new_report,
    new_sbom,
    vendor,
    catalog,
    old_report_sha256,
    new_report_sha256,
):
    if catalog.get("report_sha256") != old_report_sha256:
        raise ValueError("S1ReviewCatalogSourceMismatch")
    old = verify_prerequisites(old_report, old_sbom, vendor, catalog)
    if old_report["descriptor"]["db"]["status"] != new_report.get("descriptor", {}).get(
        "db", {}
    ).get("status"):
        raise ValueError("S1ReviewDBChanged")
    if old_report["matches"] != new_report.get("matches"):
        raise ValueError("S1ReviewMatchesChanged")
    if old_report["distro"] != new_report.get("distro"):
        raise ValueError("S1ReviewDistroChanged")
    if _package_records(old_sbom) != _package_records(new_sbom):
        raise ValueError("S1ReviewPackagesChanged")
    replayed_catalog = {**catalog, "report_sha256": new_report_sha256}
    current = verify_prerequisites(new_report, new_sbom, vendor, replayed_catalog)
    if old["reviewed"] != current["reviewed"]:
        raise ValueError("S1ReviewResultChanged")
    return {
        "old_report_sha256": old_report_sha256,
        "new_report_sha256": new_report_sha256,
        "old_image_manifest_digest": old_report["source"]["target"]["manifestDigest"],
        "new_image_manifest_digest": new_report["source"]["target"]["manifestDigest"],
        "critical_high_ids": current["critical_high_ids"],
        "source_package_records_equal": True,
        "scan_matches_equal": True,
        "review_content_replayed": True,
        "runtime_reachability": "unproven",
        "vulnerability_acceptance": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Replay S1 review across pinned scans")
    for side in ("old", "new"):
        for name in ("report", "sbom"):
            parser.add_argument(f"--{side}-{name}", required=True)
            parser.add_argument(f"--{side}-{name}-sha256", required=True)
    parser.add_argument("--db", required=True)
    parser.add_argument("--db-sha256", required=True)
    parser.add_argument("--vendor", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    args = parser.parse_args(argv)
    documents = [
        read_private_json(getattr(args, f"{side}_{name}"), getattr(args, f"{side}_{name}_sha256"))
        for side in ("old", "new")
        for name in ("report", "sbom")
    ]
    db_bytes = hash_private_db(args.db, args.db_sha256)
    vendor = json.loads(args.vendor.read_text(encoding="utf-8"))
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    result = replay_review(
        *documents, vendor, catalog, args.old_report_sha256, args.new_report_sha256
    )
    result["db_bytes_verified"] = db_bytes
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
