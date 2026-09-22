"""Synthetic Grype input rejects report, DB, and SBOM drift without live authority."""

import copy
import hashlib
from datetime import UTC, datetime

import pytest

from scripts import verify_nri_s1_grype_scan as audit


def fixture():
    now = datetime.now(UTC).isoformat()
    sbom = {
        "bomFormat": "CycloneDX",
        "components": [
            {
                "name": "libpcre2-8-0",
                "version": "10.42-1",
                "properties": [{"name": "syft:package:type", "value": "deb"}],
            }
        ],
    }
    report = {
        "descriptor": {
            "name": "grype",
            "version": audit.SCANNER_VERSION,
            "timestamp": now,
            "configuration": {
                "check-for-app-update": False,
                "db": {
                    "auto-update": False,
                    "validate-by-hash-on-start": True,
                    "validate-age": True,
                },
                "only-fixed": False,
                "only-notfixed": False,
                "exclude": [],
                "ignore": [
                    {
                        "package": {"name": name, "type": kind, "version": ""},
                        "match-type": match_type,
                        "vulnerability": "",
                        "reason": "",
                        "namespace": "",
                        "fix-state": "",
                    }
                    for name, kind, match_type in sorted(audit.BUILTIN_IGNORES)
                ],
                "output": ["json"],
            },
            "db": {
                "status": {
                    "schemaVersion": audit.DB_SCHEMA,
                    "valid": True,
                    "from": "https://grype.anchore.io/databases/v6/test",
                    "path": "/cache/6/vulnerability.db",
                    "built": now,
                }
            },
        },
        "source": {"target": {"userInput": "/image.tar"}},
        "distro": {"name": "debian", "version": "12.15"},
        "matches": [
            {
                "artifact": {"type": "deb", "name": "libpcre2-8-0", "version": "10.42-1"},
                "vulnerability": {
                    "id": "CVE-2026-86145",
                    "severity": "High",
                    "fix": {"state": "fixed", "versions": ["10.42-1+deb12u1"]},
                },
                "matchDetails": [{"type": "exact-indirect-match"}],
            }
        ],
    }
    return report, sbom


def test_valid_summary_is_not_vulnerability_acceptance():
    report, sbom = fixture()
    result = audit.verify(report, sbom)
    assert result["match_rows"] == 1
    assert result["severity_rows"] == {"High": 1}
    assert result["fixed_high_critical_rows"][0]["package"] == "libpcre2-8-0"
    assert result["vulnerability_acceptance"] is False
    assert result["install_authorized"] is False


@pytest.mark.parametrize(
    "change,reason",
    [
        ("scanner", "S1GrypeDocumentInvalid"),
        ("app_update", "S1GrypeConfigurationInvalid"),
        ("db_update", "S1GrypeConfigurationInvalid"),
        ("filter", "S1GrypeConfigurationInvalid"),
        ("extra_ignore", "S1GrypeConfigurationInvalid"),
        ("custom_ignore", "S1GrypeConfigurationInvalid"),
        ("source", "S1GrypeSourceInvalid"),
        ("db_valid", "S1GrypeDBStatusInvalid"),
        ("db_old", "S1GrypeDBTimeInvalid"),
        ("artifact", "S1GrypeArtifactNotInSBOM"),
        ("ignored", "S1GrypeMatchesInvalid"),
        ("match_type", "S1GrypeMatchInvalid"),
    ],
)
def test_drift_fails_closed(change, reason):
    report, sbom = fixture()
    report = copy.deepcopy(report)
    if change == "scanner":
        report["descriptor"]["version"] = "untrusted"
    elif change == "app_update":
        report["descriptor"]["configuration"]["check-for-app-update"] = True
    elif change == "db_update":
        report["descriptor"]["configuration"]["db"]["auto-update"] = True
    elif change == "filter":
        report["descriptor"]["configuration"]["only-fixed"] = True
    elif change == "extra_ignore":
        report["descriptor"]["configuration"]["ignore"].append({"new": True})
    elif change == "custom_ignore":
        report["descriptor"]["configuration"]["ignore"][0]["vulnerability"] = "CVE-1"
    elif change == "source":
        report["source"]["target"]["userInput"] = "wrong"
    elif change == "db_valid":
        report["descriptor"]["db"]["status"]["valid"] = False
    elif change == "db_old":
        report["descriptor"]["db"]["status"]["built"] = "2020-01-01T00:00:00Z"
    elif change == "artifact":
        report["matches"][0]["artifact"]["version"] = "changed"
    elif change == "ignored":
        report["ignoredMatches"] = [{"suppressed": True}]
    else:
        report["matches"][0]["matchDetails"][0]["type"] = "invented"
    with pytest.raises(ValueError, match=reason):
        audit.verify(report, sbom)


def test_private_db_hash_and_mode_guard(tmp_path):
    path = tmp_path / "db"
    path.write_bytes(b"synthetic DB")
    path.chmod(0o600)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert audit.hash_private_db(path, digest) == len(b"synthetic DB")
    with pytest.raises(ValueError, match="S1GrypeDBHashMismatch"):
        audit.hash_private_db(path, "0" * 64)
    path.chmod(0o644)
    with pytest.raises(ValueError, match="S1GrypeDBFileInvalid"):
        audit.hash_private_db(path, digest)
    link = tmp_path / "link"
    link.symlink_to(path)
    with pytest.raises(ValueError, match="S1GrypeDBFileInvalid"):
        audit.hash_private_db(link, digest)
