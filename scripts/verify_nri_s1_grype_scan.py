"""Audit a pinned, offline Grype report without treating matches as deployment approval."""

import argparse
import hashlib
import json
import os
import re
import stat
from collections import Counter
from datetime import UTC, datetime, timedelta

from scripts.verify_nri_s1_syft_sbom import read_private_json

SCANNER_VERSION = "0.119.0"
DB_SCHEMA = "v6.1.9"
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
SEVERITIES = {"Critical", "High", "Medium", "Low", "Negligible", "Unknown"}
MATCH_TYPES = {"exact-direct-match", "exact-indirect-match", "cpe-match"}
BUILTIN_IGNORES = {
    ("kernel-headers", "rpm", "exact-indirect-match"),
    ("linux(-.*)?-headers-.*", "deb", "exact-indirect-match"),
    ("linux-libc-dev", "deb", "exact-indirect-match"),
    ("linux-kbuild-.*", "deb", "exact-indirect-match"),
}


def hash_private_db(path, expected_sha256):
    """Hash the exact owner-only DB file, rejecting replacement and size drift."""
    if SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("S1GrypeDBHashInvalid")
    info = os.lstat(path)
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != os.geteuid()
        or info.st_nlink != 1
        or info.st_mode & 0o077
        or not 0 < info.st_size <= 4 * 1024**3
    ):
        raise ValueError("S1GrypeDBFileInvalid")
    digest = hashlib.sha256()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        if (opened.st_dev, opened.st_ino, opened.st_size) != (
            info.st_dev,
            info.st_ino,
            info.st_size,
        ):
            raise ValueError("S1GrypeDBFileChanged")
        while block := stream.read(1024 * 1024):
            digest.update(block)
        if os.fstat(stream.fileno()).st_size != info.st_size:
            raise ValueError("S1GrypeDBFileChanged")
    if digest.hexdigest() != expected_sha256:
        raise ValueError("S1GrypeDBHashMismatch")
    return info.st_size


def verify(report, sbom):
    """Validate source/config/DB and summarize unfiltered matches by independent dimensions."""
    if not isinstance(sbom, dict) or sbom.get("bomFormat") != "CycloneDX":
        raise ValueError("S1GrypeSBOMInvalid")
    components = sbom.get("components")
    if not isinstance(components, list):
        raise ValueError("S1GrypeSBOMInvalid")
    packages = set()
    for component in components:
        if not isinstance(component, dict):
            raise ValueError("S1GrypeSBOMInvalid")
        kinds = [
            row.get("value")
            for row in component.get("properties", [])
            if isinstance(row, dict) and row.get("name") == "syft:package:type"
        ]
        if len(kinds) == 1 and kinds[0] in {"deb", "python", "binary"}:
            packages.add((kinds[0], component.get("name"), component.get("version")))
    if not packages or not isinstance(report, dict):
        raise ValueError("S1GrypeDocumentInvalid")
    descriptor = report.get("descriptor")
    if not isinstance(descriptor, dict) or (descriptor.get("name"), descriptor.get("version")) != (
        "grype",
        SCANNER_VERSION,
    ):
        raise ValueError("S1GrypeDocumentInvalid")
    config = descriptor.get("configuration")
    if not isinstance(config, dict) or not isinstance(config.get("db"), dict):
        raise ValueError("S1GrypeConfigurationInvalid")
    db_config = config["db"]
    if (
        config.get("check-for-app-update") is not False
        or db_config.get("auto-update") is not False
        or db_config.get("validate-by-hash-on-start") is not True
        or db_config.get("validate-age") is not True
        or config.get("only-fixed") is not False
        or config.get("only-notfixed") is not False
        or config.get("exclude") != []
        or config.get("vex-documents") not in (None, [])
        or config.get("vex-add") not in (None, [])
        or config.get("ignore-wontfix") not in (None, "")
        or config.get("output") != ["json"]
    ):
        raise ValueError("S1GrypeConfigurationInvalid")
    # Grype ships four built-in header-package ignores; no project-specific ignore is allowed.
    ignores = config.get("ignore")
    if (
        not isinstance(ignores, list)
        or len(ignores) != 4
        or {
            (
                row.get("package", {}).get("name"),
                row.get("package", {}).get("type"),
                row.get("match-type"),
            )
            for row in ignores
            if isinstance(row, dict) and isinstance(row.get("package"), dict)
        }
        != BUILTIN_IGNORES
        or any(
            row.get("vulnerability") != ""
            or row.get("reason") != ""
            or row.get("namespace") != ""
            or row.get("fix-state") != ""
            or row["package"].get("version") != ""
            for row in ignores
        )
    ):
        raise ValueError("S1GrypeConfigurationInvalid")
    if report.get("source", {}).get("target", {}).get("userInput") != "/image.tar":
        raise ValueError("S1GrypeSourceInvalid")
    if report.get("distro", {}).get("name") != "debian":
        raise ValueError("S1GrypeSourceInvalid")
    db = descriptor.get("db", {}).get("status", {})
    if not isinstance(db, dict) or (
        db.get("schemaVersion") != DB_SCHEMA
        or db.get("valid") is not True
        or not str(db.get("from", "")).startswith("https://grype.anchore.io/databases/v6/")
        or db.get("path") != "/cache/6/vulnerability.db"
    ):
        raise ValueError("S1GrypeDBStatusInvalid")
    try:
        built = datetime.fromisoformat(db["built"].replace("Z", "+00:00"))
        scanned = datetime.fromisoformat(descriptor["timestamp"].replace("Z", "+00:00"))
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("S1GrypeDBTimeInvalid") from exc
    if (
        built.tzinfo is None
        or scanned.tzinfo is None
        or built > scanned
        or scanned - built > timedelta(days=5)
        or scanned > datetime.now(UTC) + timedelta(minutes=5)
    ):
        raise ValueError("S1GrypeDBTimeInvalid")
    matches = report.get("matches")
    if (
        not isinstance(matches, list)
        or not matches
        or report.get("ignoredMatches") not in (None, [])
    ):
        raise ValueError("S1GrypeMatchesInvalid")
    severity: Counter[str] = Counter()
    fix_state: Counter[str] = Counter()
    match_types: Counter[str] = Counter()
    unique_ids = set()
    unique_packages = set()
    fixed_high_critical = []
    for match in matches:
        if not isinstance(match, dict):
            raise ValueError("S1GrypeMatchInvalid")
        artifact = match.get("artifact", {})
        vuln = match.get("vulnerability", {})
        details = match.get("matchDetails")
        if (
            not isinstance(artifact, dict)
            or not isinstance(vuln, dict)
            or not isinstance(details, list)
        ):
            raise ValueError("S1GrypeMatchInvalid")
        triple = (artifact.get("type"), artifact.get("name"), artifact.get("version"))
        if triple not in packages:
            raise ValueError("S1GrypeArtifactNotInSBOM")
        vuln_id = vuln.get("id")
        level = vuln.get("severity")
        fix = vuln.get("fix")
        if (
            not isinstance(vuln_id, str)
            or not vuln_id
            or level not in SEVERITIES
            or not isinstance(fix, dict)
            or not isinstance(fix.get("state"), str)
            or not details
        ):
            raise ValueError("S1GrypeMatchInvalid")
        for detail in details:
            kind = detail.get("type") if isinstance(detail, dict) else None
            if kind not in MATCH_TYPES:
                raise ValueError("S1GrypeMatchInvalid")
            match_types[kind] += 1
        severity[level] += 1
        fix_state[fix["state"] or "unknown"] += 1
        unique_ids.add(vuln_id)
        unique_packages.add(triple)
        if level in {"High", "Critical"} and fix["state"] == "fixed":
            fixed_high_critical.append(
                {
                    "id": vuln_id,
                    "package": artifact["name"],
                    "severity": level,
                    "installed": artifact["version"],
                    "fixed_versions": fix.get("versions", []),
                }
            )
    return {
        "scanner_version": SCANNER_VERSION,
        "db_schema": DB_SCHEMA,
        "db_built": db["built"],
        "scan_time": descriptor["timestamp"],
        "distro": report["distro"],
        "match_rows": len(matches),
        "unique_vulnerability_ids": len(unique_ids),
        "matched_package_triples": len(unique_packages),
        "severity_rows": dict(sorted(severity.items())),
        "fix_state_rows": dict(sorted(fix_state.items())),
        "match_detail_types": dict(sorted(match_types.items())),
        "fixed_high_critical_rows": fixed_high_critical,
        "vulnerability_acceptance": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Audit pinned offline S1 Grype report")
    for name in ("report", "sbom", "db"):
        parser.add_argument("--" + name, required=True)
        parser.add_argument("--" + name + "-sha256", required=True)
    args = parser.parse_args(argv)
    report = read_private_json(args.report, args.report_sha256)
    sbom = read_private_json(args.sbom, args.sbom_sha256)
    db_bytes = hash_private_db(args.db, args.db_sha256)
    result = verify(report, sbom)
    result["db_bytes_verified"] = db_bytes
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
