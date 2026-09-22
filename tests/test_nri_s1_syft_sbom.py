"""Synthetic Syft documents test package/file drift without claiming live image authority."""

import copy
import json
from hashlib import sha256

import pytest

from scripts import verify_nri_s1_syft_sbom as audit

IMAGE_ID = "sha256:" + "a" * 64
FILE_HASH = sha256(b"payload").hexdigest()


def fixture():
    sbom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.7",
        "metadata": {
            "component": {"name": "/image.tar", "version": "archive-identity-not-image-id"},
            "tools": {
                "components": [
                    {
                        "type": "application",
                        "author": "anchore",
                        "name": "syft",
                        "version": "1.52.0",
                    }
                ]
            },
        },
        "components": [
            {
                "type": "library",
                "name": "dpkg",
                "version": "1.0",
                "licenses": [{"license": {"id": "GPL-2.0-only"}}],
                "properties": [{"name": "syft:package:type", "value": "deb"}],
            },
            {
                "type": "library",
                "name": "test_pkg",
                "version": "2.0",
                "properties": [{"name": "syft:package:type", "value": "python"}],
            },
            {
                "type": "file",
                "name": "/usr/bin/test",
                "hashes": [{"alg": "SHA-256", "content": FILE_HASH}],
            },
        ],
    }
    inventory = {
        "usr/bin/test": {"type": "file", "sha256": "sha256:" + FILE_HASH},
        "usr/bin/unreported": {"type": "file", "sha256": "sha256:" + "b" * 64},
    }
    packages = {
        "image_id": IMAGE_ID,
        "os_packages": [{"name": "dpkg", "version": "1.0", "architecture": "amd64"}],
        "python_packages": [{"name": "test-pkg", "version": "2.0"}],
    }
    return sbom, inventory, packages


def test_package_and_catalogued_file_match_does_not_claim_complete_coverage():
    sbom, inventory, packages = fixture()
    result = audit.verify(sbom, inventory, packages, IMAGE_ID)
    assert result["dpkg_packages_matched"] == 1
    assert result["python_packages_matched"] == 1
    assert result["catalogued_file_hashes_matched"] == 1
    assert result["final_file_hashes_not_catalogued_by_syft"] == 1
    assert result["package_license_rows"] == {"deb": 1, "python": 0}
    assert result["all_package_license_rows_present"] is False
    assert result["all_final_regular_and_hardlink_hashes_covered"] is False
    assert result["complete_oci_os_sbom_verified"] is False
    assert result["sbom_embeds_pinned_image_id"] is False
    assert result["vulnerability_reviewed"] is False
    assert result["install_authorized"] is False


def test_all_regular_hashes_covered_still_does_not_prove_complete_sbom():
    sbom, inventory, packages = fixture()
    del inventory["usr/bin/unreported"]
    result = audit.verify(sbom, inventory, packages, IMAGE_ID)
    assert result["all_final_regular_and_hardlink_hashes_covered"] is True
    assert result["complete_oci_os_sbom_verified"] is False
    assert result["vulnerability_reviewed"] is False


@pytest.mark.parametrize(
    "change,reason",
    [
        ("os_version", "S1SyftOSPackagesMismatch"),
        ("python_version", "S1SyftPythonPackagesMismatch"),
        ("file_hash", "S1SyftFileHashMismatch"),
        ("file_missing", "S1SyftFileHashMismatch"),
        ("duplicate_file", "S1SyftFileInvalid"),
        ("duplicate_package", "S1SyftComponentInvalid"),
        ("tool_version", "S1SyftDocumentInvalid"),
        ("wrong_image", "S1SyftLocalInventoryInvalid"),
    ],
)
def test_mismatched_or_malformed_syft_claims_fail_closed(change, reason):
    sbom, inventory, packages = fixture()
    sbom = copy.deepcopy(sbom)
    if change == "os_version":
        sbom["components"][0]["version"] = "2.0"
    elif change == "python_version":
        sbom["components"][1]["version"] = "3.0"
    elif change == "file_hash":
        sbom["components"][2]["hashes"][0]["content"] = "b" * 64
    elif change == "file_missing":
        sbom["components"][2]["name"] = "/not-present"
    elif change == "duplicate_file":
        sbom["components"].append(copy.deepcopy(sbom["components"][2]))
    elif change == "duplicate_package":
        sbom["components"].append(copy.deepcopy(sbom["components"][0]))
    elif change == "tool_version":
        sbom["metadata"]["tools"]["components"][0]["version"] = "changed"
    else:
        packages["image_id"] = "sha256:" + "b" * 64
    with pytest.raises(ValueError, match=reason):
        audit.verify(sbom, inventory, packages, IMAGE_ID)


def test_private_input_hash_and_symlink_guard(tmp_path):
    path = tmp_path / "artifact.json"
    raw = json.dumps({"data": "synthetic"}).encode()
    path.write_bytes(raw)
    path.chmod(0o600)
    assert audit.read_private_json(path, sha256(raw).hexdigest()) == {"data": "synthetic"}
    with pytest.raises(ValueError, match="S1SyftArtifactHashMismatch"):
        audit.read_private_json(path, "0" * 64)
    path.chmod(0o644)
    with pytest.raises(ValueError, match="S1SyftArtifactFileInvalid"):
        audit.read_private_json(path, sha256(raw).hexdigest())
    link = tmp_path / "link.json"
    link.symlink_to(path)
    with pytest.raises(ValueError, match="S1SyftArtifactFileInvalid"):
        audit.read_private_json(link, sha256(raw).hexdigest())
