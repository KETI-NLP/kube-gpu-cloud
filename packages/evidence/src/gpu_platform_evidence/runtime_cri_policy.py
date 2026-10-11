"""Trusted installer-authored residue, never a future RPC or native grant.

Only independent operator inputs belong here, not incoming requests/current
Pod snapshots adopted as policy. Existing opaque/program/current/native gates
still decide admission. No RPC, I/O, source/profile, journal or accounting.
"""

import base64

from google.protobuf.descriptor import FieldDescriptor as FD
from google.protobuf.json_format import ParseDict

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import require
from gpu_platform_evidence.runtime_cri_wire import (
    MAX_WIRE,
    create_opaque_policy,
    message,
    sandbox_opaque_policy,
)


def _one(value, field, depth):
    if field.type == FD.TYPE_MESSAGE:
        _fields(value, field.message_type, depth + 1)
    elif field.type == FD.TYPE_BOOL:
        require(type(value) is bool)
    elif field.type in {FD.TYPE_STRING, FD.TYPE_BYTES}:
        require(type(value) is str)
        if field.type == FD.TYPE_BYTES:
            raw = base64.b64decode(value, validate=True)
            require(base64.b64encode(raw).decode() == value)
    elif field.type == FD.TYPE_ENUM:
        require(
            (type(value) is int and value in field.enum_type.values_by_number)
            or (type(value) is str and value in field.enum_type.values_by_name)
        )
    else:
        # Frozen CRI requests use integral quantities, not coercible JSON
        # booleans/floats/strings. Protobuf checks the original signed range.
        require(type(value) is int)


def _fields(value, descriptor, depth=0):
    require(type(value) is dict and depth <= 16)
    for name, item in value.items():
        require(type(name) is str and name in descriptor.fields_by_name)
        field = descriptor.fields_by_name[name]  # Snake-case only; no alias collision.
        if field.is_repeated:
            if field.type == FD.TYPE_MESSAGE and field.message_type.GetOptions().map_entry:
                require(type(item) is dict)
                require(field.message_type.fields_by_name["key"].type == FD.TYPE_STRING)
                for key, element in item.items():
                    require(type(key) is str)
                    _one(element, field.message_type.fields_by_name["value"], depth)
            else:
                require(type(item) is list)
                for element in item:
                    _one(element, field, depth)
        else:
            _one(item, field, depth)


def _encode(config, *, create):
    try:
        require(type(config) is dict and len(canonical(config)) <= MAX_WIRE * 4)
        # Reject forbidden keys even when empty/default; ParseDict must not
        # silently erase a full member/program declaration into a policy.
        forbidden = (
            {"metadata", "command", "args", "working_dir", "envs", "labels"}
            if create
            else {"metadata"}
        )
        require(not forbidden.intersection(config))
        if create:
            require(not {"image", "user_specified_image"}.intersection(config.get("image", {})))
            resources = config.get("linux", {}).get("resources", {})
            require(
                not {"cpu_period", "cpu_quota", "memory_limit_in_bytes"}.intersection(resources)
            )
        request = message("CreateContainerRequest" if create else "RunPodSandboxRequest")()
        _fields(config, request.config.DESCRIPTOR)
        ParseDict(config, request.config, ignore_unknown_fields=False)
        raw = request.SerializeToString(deterministic=True)
        policy = create_opaque_policy if create else sandbox_opaque_policy
        require(len(raw) <= MAX_WIRE)
        return policy(raw)
    except Exception:
        raise ValueError("RuntimeIndependentCRIPolicyRejected") from None


def sandbox_policy(config):
    """Independent PodSandboxConfig residue only, with no member/handler."""
    return _encode(config, create=False)


def create_policy(config):
    """Independent ContainerConfig residue only, with no CID/sandbox/program."""
    return _encode(config, create=True)
