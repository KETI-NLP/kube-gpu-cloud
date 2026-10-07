"""Closed receipt validation, independent of native admission or fixtures."""

from copy import deepcopy

import pytest
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_boundary as contract


def payload():
    original = {
        "profile": contract.PIN_PROFILE,
        "pin_destination": {"directory_pin": {"device": 17}},
    }
    link = {"TEST": "original signed link record"}
    value = {
        "attempt_sha256": digest(original),
        "link_sha256": digest(link),
        "file_pin": dict(
            device=17, inode=19, owner=0, mode=0o100600, links=1, size=0, mtime_ns=21, ctime_ns=22
        ),
    }
    return value, original, link


def test_closed_pin_receipt_validates_and_remains_non_authority():
    value, original, link = payload()
    before = deepcopy(value)
    contract.pinned(value, original, link)
    assert value == before
    value["physical_release_verified"] = True
    with pytest.raises(ValueError):
        contract.pinned(value, original, link)


@pytest.mark.parametrize(
    "field", ["device", "inode", "owner", "mode", "links", "size", "mtime_ns", "ctime_ns"]
)
def test_bool_not_an_integer_receipt(field):
    value, original, link = payload()
    value["file_pin"][field] = True
    with pytest.raises(ValueError):
        contract.pinned(value, original, link)


@pytest.mark.parametrize(
    "field,bad",
    [
        ("device", 18),
        ("inode", 0),
        ("owner", 1),
        ("mode", 0o100644),
        ("links", 2),
        ("size", 1),
        ("ctime_ns", -1),
        ("mtime_ns", -1),
    ],
)
def test_wrong_shape_and_identity_bounds(field, bad):
    value, original, link = payload()
    value["file_pin"][field] = bad
    with pytest.raises(ValueError):
        contract.pinned(value, original, link)


@pytest.mark.parametrize("field", ["attempt_sha256", "link_sha256"])
def test_receipt_bound_to_exact_original_intent_and_link(field):
    value, original, link = payload()
    value[field] = "f" * 64
    with pytest.raises(ValueError):
        contract.pinned(value, original, link)


@pytest.mark.parametrize("profile", [contract.PROFILE, contract.LINK_PROFILE])
def test_no_legacy_or_volatile_link_retrofit(profile):
    value, original, link = payload()
    original["profile"] = profile
    value["attempt_sha256"] = digest(original)
    with pytest.raises(ValueError):
        contract.pinned(value, original, link)
