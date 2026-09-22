"""Synthetic scan replay proves review portability, never image acceptance."""

import copy

import pytest
from test_nri_s1_cve_prerequisites import fixture

from scripts import replay_nri_s1_cve_review as replay


def evidence():
    old_report, old_sbom, vendor, catalog = fixture()
    new_report = copy.deepcopy(old_report)
    new_sbom = copy.deepcopy(old_sbom)
    new_report["source"]["target"].update(
        {"imageID": "rebuilt-id", "manifestDigest": "sha256:rebuilt"}
    )
    new_sbom["metadata"]["component"].update({"bom-ref": "rebuilt-id", "version": "sha256:rebuilt"})
    return old_report, old_sbom, new_report, new_sbom, vendor, catalog


def test_identical_scanner_content_replays_pending_review_only():
    result = replay.replay_review(*evidence(), "a" * 64, "b" * 64)
    assert result["critical_high_ids"] == 1
    assert result["old_image_manifest_digest"] == "sha256:synthetic"
    assert result["new_image_manifest_digest"] == "sha256:rebuilt"
    assert result["scan_matches_equal"] is True
    assert result["review_content_replayed"] is True
    assert result["runtime_reachability"] == "unproven"
    assert result["vulnerability_acceptance"] is False
    assert result["install_authorized"] is False


@pytest.mark.parametrize(
    "change,error",
    [
        ("catalog_hash", "S1ReviewCatalogSourceMismatch"),
        ("new_match", "S1ReviewMatchesChanged"),
        ("new_db", "S1ReviewDBChanged"),
        ("new_distro", "S1ReviewDistroChanged"),
        ("new_package", "S1ReviewPackagesChanged"),
        ("new_license", "S1ReviewPackagesChanged"),
        ("new_source", "S1ReviewPackagesChanged"),
        ("new_ignored", "S1GrypeMatchesInvalid"),
    ],
)
def test_replay_fails_closed_on_scan_or_package_drift(change, error):
    old_report, old_sbom, new_report, new_sbom, vendor, catalog = evidence()
    if change == "catalog_hash":
        catalog["report_sha256"] = "c" * 64
    elif change == "new_match":
        new_report["matches"][0]["vulnerability"]["description"] = "altered crafted data"
    elif change == "new_db":
        new_report["descriptor"]["db"]["status"]["schemaVersion"] = "v7"
    elif change == "new_distro":
        new_report["distro"]["version"] = "13"
    elif change == "new_package":
        new_sbom["components"][-1]["version"] = "0.2.0"
    elif change == "new_license":
        new_sbom["components"][-1]["licenses"] = [{"license": {"id": "MIT"}}]
    elif change == "new_source":
        new_sbom["components"][0]["properties"].append(
            {"name": "syft:metadata:source", "value": "other"}
        )
    else:
        new_report["ignoredMatches"] = [new_report["matches"][0]]
    with pytest.raises(ValueError, match=error):
        replay.replay_review(
            old_report,
            old_sbom,
            new_report,
            new_sbom,
            vendor,
            catalog,
            "a" * 64,
            "b" * 64,
        )
