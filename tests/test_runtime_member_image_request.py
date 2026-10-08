"""Real verified OCI bytes; central/Kubernetes/native positive ports are TEST."""

from pathlib import Path

import pytest
import test_runtime_member_requests as packets
import test_runtime_sandbox_image as images
from gpu_platform_agent import runtime_member_requests as module
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_cri_wire import message


def case(tmp_path, *, architecture="amd64", multi=False):
    image = images.approved(tmp_path, architecture=architecture, multi=multi)
    c = packets.case(0 if architecture == "amd64" else 1, architecture=architecture)
    record = c["prepared"].record()
    record["template"]["spec"]["containers"][0]["image"] = image.reference
    record["template_sha256"] = digest(record["template"])
    prepared = PreparedRuntimeMember(c["target"].sha256, canonical(record).decode())
    c = packets.build(c["target"], prepared)
    value = message("CreateContainerRequest").FromString(c["pair"][1])
    value.config.image.image = "sha256:" + image.config_sha256
    value.config.image.user_specified_image = image.reference
    c["pair"] = c["pair"][0], value.SerializeToString(deterministic=True)
    return c, image


def verify(c, image):
    raw = c["graph"].before_store(c["pod"]["metadata"]["name"])
    module.validate_requests(
        c["target"],
        c["prepared"],
        decode_json(raw, "TEST Pod"),
        *c["pair"],
        c["runtime"],
        api=c["graph"].upstream,
        application_image=image,
    )


@pytest.mark.parametrize("architecture", ["amd64", "arm64"])
@pytest.mark.parametrize("multi", [False, True])
def test_runtime_config_ID_separate_from_user_reference_bound_to_real_archive(
    tmp_path, architecture, multi
):
    c, image = case(tmp_path, architecture=architecture, multi=multi)
    verify(c, image)
    assert not c["graph"].attempted and c["graph"].receipt is None
    assert image.config_sha256 != image.manifest_sha256
    if multi:
        assert image.reference.rsplit(":", 1)[1] != image.manifest_sha256


@pytest.mark.parametrize(
    "change",
    [
        "foreign-ID",
        "manifest-ID",
        "index-ID",
        "user-ref",
        "missing-user",
        "unverified",
        "foreign-archive",
        "foreign-architecture",
        "rebase",
        "changed-bytes",
        "changed-mode",
    ],
)
def test_claimed_CRI_image_identity_never_substitutes_verified_reference_config_or_current(
    tmp_path, change
):
    c, image = case(tmp_path, multi=True)
    value = message("CreateContainerRequest").FromString(c["pair"][1])
    if change == "foreign-ID":
        value.config.image.image = "sha256:" + "b" * 64
    elif change == "manifest-ID":
        value.config.image.image = "sha256:" + image.manifest_sha256
    elif change == "index-ID":
        value.config.image.image = image.reference.rsplit("@", 1)[1]
    elif change == "user-ref":
        value.config.image.user_specified_image = "foreign@sha256:" + "a" * 64
    elif change == "missing-user":
        value.config.image.ClearField("user_specified_image")
    elif change == "unverified":
        image = None
    elif change in {"foreign-archive", "foreign-architecture"}:
        other = tmp_path / "other"
        other.mkdir(mode=0o700)
        image = images.approved(
            other, architecture="arm64" if change == "foreign-architecture" else "amd64"
        )
    elif change == "rebase":
        object.__setattr__(image, "config_sha256", "b" * 64)
    elif change == "changed-bytes":
        Path(image.archive).write_bytes(Path(image.archive).read_bytes() + b"\0")
    else:
        Path(image.archive).chmod(0o644)
    c["pair"] = c["pair"][0], value.SerializeToString(deterministic=True)
    with pytest.raises(
        module.RuntimeMemberRequestError, match="^RuntimeOriginalMemberRequestRejected$"
    ):
        verify(c, image)
    assert not c["graph"].attempted and c["graph"].receipt is None


def test_legacy_original_reference_still_exact_and_wrong_user_specified_ref_denied():
    c = packets.case()
    verify(c, None)
    value = message("CreateContainerRequest").FromString(c["pair"][1])
    value.config.image.user_specified_image = "foreign"
    c["pair"] = c["pair"][0], value.SerializeToString(deterministic=True)
    with pytest.raises(module.RuntimeMemberRequestError):
        verify(c, None)
    assert not c["graph"].attempted
