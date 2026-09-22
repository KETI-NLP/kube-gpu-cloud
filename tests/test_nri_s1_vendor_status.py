"""Synthetic vendor snapshot failures never yield an S1 deployment decision."""

import copy
from datetime import UTC, datetime, timedelta

import pytest
from test_nri_s1_vulnerability_triage import evidence

from scripts import verify_nri_s1_vendor_status as vendor
from scripts.triage_nri_s1_vulnerabilities import build_queue


def fixture():
    report, sbom = evidence()
    sbom["components"][0]["properties"].append({"name": "syft:metadata:source", "value": "pcre2"})
    snapshot = {
        "observed_at_utc": datetime.now(UTC).isoformat(),
        "rows": [
            {
                "id": "CVE-2026-86145",
                "source_package": "pcre2",
                "vendor_status": "vulnerable (no DSA)",
                "scope_conflict": False,
            }
        ],
    }
    return build_queue(report, sbom), sbom, snapshot


def test_source_mapped_status_is_pending_not_a_waiver():
    queue, sbom, snapshot = fixture()
    result = vendor.verify_snapshot(queue, sbom, snapshot)
    assert result["critical_high_ids"] == 1
    assert result["vendor_status_ids"] == {"vulnerable (no DSA)": 1}
    assert result["reviewed"][0]["reference"] == (
        "https://security-tracker.debian.org/tracker/CVE-2026-86145"
    )
    assert result["reviewed"][0]["review_state"] == "pending"
    assert result["vulnerability_acceptance"] is False
    assert result["install_authorized"] is False


@pytest.mark.parametrize(
    "change,error",
    [
        ("missing", "S1VendorCoverageMismatch"),
        ("duplicate", "S1VendorCoverageMismatch"),
        ("unknown_id", "S1VendorCoverageMismatch"),
        ("wrong_source", "S1VendorSourceMismatch"),
        ("fixed", "S1VendorStatusInvalid"),
        ("waiver_field", "S1VendorRowInvalid"),
        ("future", "S1VendorTimeInvalid"),
        ("conflict", "S1VendorScopeConflictUntracked"),
        ("source_metadata", "S1VendorSourceMetadataInvalid"),
        ("source_duplicate", "S1VendorPackageDuplicate"),
        ("non_string", "S1VendorRowInvalid"),
    ],
)
def test_status_drift_fails_closed(change, error):
    queue, sbom, snapshot = fixture()
    snapshot = copy.deepcopy(snapshot)
    if change == "missing":
        snapshot["rows"] = []
    elif change == "duplicate":
        snapshot["rows"].append(copy.deepcopy(snapshot["rows"][0]))
        queue["critical_high_ids"] += 1
    elif change == "unknown_id":
        snapshot["rows"][0]["id"] = "CVE-unknown"
    elif change == "wrong_source":
        snapshot["rows"][0]["source_package"] = "libpcre2-8-0"
    elif change == "fixed":
        snapshot["rows"][0]["vendor_status"] = "fixed"
    elif change == "waiver_field":
        snapshot["rows"][0]["waived"] = True
    elif change == "future":
        snapshot["observed_at_utc"] = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    elif change == "conflict":
        snapshot["rows"][0]["scope_conflict"] = True
    elif change == "source_metadata":
        sbom["components"][0]["properties"][-1]["value"] = ""
    elif change == "source_duplicate":
        duplicate = copy.deepcopy(sbom["components"][0])
        duplicate["properties"][-1]["value"] = "different"
        sbom["components"].append(duplicate)
    else:
        snapshot["rows"][0]["source_package"] = []
    with pytest.raises(ValueError, match=error):
        vendor.verify_snapshot(queue, sbom, snapshot)
