"""Independently declared numeric sandbox user, never host/controller authority."""

import re
from dataclasses import dataclass

from gpu_platform_evidence.node_observation import sha

PROFILE = "gpu-platform-original-sandbox-user/v1"
MAX_ID = 2147483647  # Same original containerd/runc numeric UID/GID range.


class SandboxUserError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalSandboxUserRejected")


def check(value):
    if not value:
        raise SandboxUserError()


def numeric(value):
    check(type(value) is int and 0 <= value <= MAX_ID)
    return value


@dataclass(frozen=True, repr=False)
class SandboxUserPolicy:
    member_sha256: str
    image_user: str
    run_as_user: int | None
    run_as_group: int | None
    supplemental_groups: tuple

    def __post_init__(self):
        try:
            self.validate()
        except Exception:
            raise SandboxUserError() from None

    def validate(self):
        sha(self.member_sha256)
        self.validate_fields(
            self.image_user, self.run_as_user, self.run_as_group, self.supplemental_groups
        )

    @staticmethod
    def validate_fields(image_user, run_as_user, run_as_group, supplemental_groups):
        """Same numeric policy checks without fabricating a member identity."""
        check(type(image_user) is str and len(image_user.encode()) <= 256)
        check("\x00" not in image_user)
        check((run_as_user is None) == (run_as_group is None))
        if run_as_user is not None:
            numeric(run_as_user)
            numeric(run_as_group)
        else:
            _image_ids(image_user)  # No UID-only/name -> arbitrary passwd/group lookup.
        check(type(supplemental_groups) is tuple and len(supplemental_groups) <= 32)
        check(len(set(supplemental_groups)) == len(supplemental_groups))
        for group in supplemental_groups:
            numeric(group)

    def image_ids(self):
        return _image_ids(self.image_user)

    def image(self, user):
        self.validate()
        check(type(user) is str and user == self.image_user)

    def process(self):
        self.validate()
        uid, gid = (
            self.image_ids() if self.run_as_user is None else (self.run_as_user, self.run_as_group)
        )
        return {
            "uid": uid,
            "gid": gid,
            "additionalGids": list(dict.fromkeys((gid, *self.supplemental_groups))),
        }

    def original(self, value):
        self.validate()
        expected = {
            "profile": PROFILE,
            "image_user": self.image_user,
            "run_as_user": self.run_as_user,
            "run_as_group": self.run_as_group,
            "supplemental_groups": list(self.supplemental_groups),
        }
        check(type(value) is dict and set(value) == set(expected))
        # JSON numbers/bools must not compare equal accidentally.
        for key in ("run_as_user", "run_as_group"):
            check(type(value[key]) is type(expected[key]))
        check(type(value["supplemental_groups"]) is list)
        for group in value["supplemental_groups"]:
            numeric(group)
        check(value == expected)

    def record(self):
        self.validate()
        return {
            "profile": PROFILE,
            "member_sha256": self.member_sha256,
            "image_user": self.image_user,
            "run_as_user": self.run_as_user,
            "run_as_group": self.run_as_group,
            "supplemental_groups": list(self.supplemental_groups),
        }

    @classmethod
    def from_record(cls, value):
        try:
            check(type(value) is dict and set(value) == {"profile", *cls.__dataclass_fields__})
            check(value["profile"] == PROFILE and type(value["supplemental_groups"]) is list)
            data = {k: v for k, v in value.items() if k != "profile"}
            data["supplemental_groups"] = tuple(data["supplemental_groups"])
            result = cls(**data)
            check(result.record() == value)
            return result
        except Exception:
            raise SandboxUserError() from None


def _image_ids(image_user):
    if image_user in {"", "0", "0:0"}:
        return 0, 0
    match = re.fullmatch(r"(0|[1-9][0-9]{0,9}):(0|[1-9][0-9]{0,9})", image_user)
    check(match is not None)
    assert match is not None
    return numeric(int(match[1])), numeric(int(match[2]))
