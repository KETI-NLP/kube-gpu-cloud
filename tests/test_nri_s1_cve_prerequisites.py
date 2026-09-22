"""Synthetic prerequisite catalog remains pending even with a matched anchor."""

import copy
from datetime import UTC, datetime

import pytest
from test_nri_s1_vulnerability_triage import evidence

from scripts import verify_nri_s1_cve_prerequisites as audit


def fixture():
    report, sbom = evidence()
    report["matches"][0]["vulnerability"]["description"] = (
        "Synthetic library API requires crafted data as input."
    )
    vendor = {
        "observed_at_utc": datetime.now(UTC).isoformat(),
        "rows": [
            {
                "id": "CVE-2026-86145",
                "source_package": "libpcre2-8-0",
                "vendor_status": "vulnerable",
                "scope_conflict": False,
            }
        ],
    }
    catalog = {
        "report_sha256": "a" * 64,
        "rows": [
            {
                "id": "CVE-2026-86145",
                "input_class": "library_api_input",
                "description_anchor": "crafted data",
            }
        ],
    }
    return report, sbom, vendor, catalog


def test_complete_anchored_prerequisite_never_grants_runtime_or_install_authority():
    result = audit.verify_prerequisites(*fixture())
    assert result["critical_high_ids"] == 1
    assert result["input_class_ids"] == {"library_api_input": 1}
    assert result["reviewed"][0]["runtime_reachability"] == "unproven"
    assert result["reviewed"][0]["review_state"] == "pending"
    assert result["all_runtime_reachability_unproven"] is True
    assert result["vulnerability_acceptance"] is False
    assert result["install_authorized"] is False


@pytest.mark.parametrize(
    "change,error",
    [
        ("missing", "S1PrerequisiteCoverageMismatch"),
        ("duplicate", "S1PrerequisiteCoverageMismatch"),
        ("unknown", "S1PrerequisiteCoverageMismatch"),
        ("anchor", "S1PrerequisiteAnchorMismatch"),
        ("description", "S1PrerequisiteAnchorMismatch"),
        ("class", "S1PrerequisiteRowInvalid"),
        ("waiver", "S1PrerequisiteRowInvalid"),
        ("vendor", "S1VendorStatusInvalid"),
    ],
)
def test_incomplete_or_tampered_catalog_fails_closed(change, error):
    report, sbom, vendor, catalog = copy.deepcopy(fixture())
    if change == "missing":
        catalog["rows"] = []
    elif change == "duplicate":
        catalog["rows"].append(copy.deepcopy(catalog["rows"][0]))
    elif change == "unknown":
        catalog["rows"][0]["id"] = "CVE-unknown"
    elif change == "anchor":
        catalog["rows"][0]["description_anchor"] = "unseen function"
    elif change == "description":
        report["matches"][0]["vulnerability"]["description"] = "changed"
    elif change == "class":
        catalog["rows"][0]["input_class"] = "waived"
    elif change == "waiver":
        catalog["rows"][0]["not_affected"] = True
    else:
        vendor["rows"][0]["vendor_status"] = "fixed"
    with pytest.raises(ValueError, match=error):
        audit.verify_prerequisites(report, sbom, vendor, catalog)
