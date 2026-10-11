"""One NVIDIA CDI request UUID class, never device/native/source authority.

The installer supplies the complete ordered CDI_devices in approved opaque
bytes. The GPU names MUST equal the independent allocation devices; the
optional exact MOFED name is metadata only, never an allocated device. Only
one default NVIDIA annotation key's random UUID may vary; its device value
and every other opaque byte remain exact. Original full wire stays in S1.
No CDI spec lookup/injection, discovery, IO, packet synthesis or new journal.
An explicit MOFED metadata-only opt-in compares its request name without
adding any device/mount/hook/environment/OCI or RDMA authority.

The original one-key contract retains nvidia.com/gpu. The operator may opt
into the device-plugin's exact k8s.device-plugin.nvidia.com/gpu qualifier;
never infer either from a received request or accept arbitrary CDI vendors.
"""

import re

from gpu_platform_evidence.node_observation import shape, uuid
from gpu_platform_evidence.runtime_cri_wire import create_opaque, create_opaque_policy, message

PREFIX = "cdi.k8s.io/nvidia-device-plugin_"
QUALIFIED = "nvidia.com/gpu="
DEVICE_PLUGIN_QUALIFIED = "k8s.device-plugin.nvidia.com/gpu="
MOFED_METADATA = "k8s.device-plugin.nvidia.com/mofed=all"
REQUEST_ID = r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"


def check(value):
    if not value:
        raise ValueError("RuntimeIndependentCDIAnnotationRejected")


def declaration(value, approved_raw, device_uuids):
    """Closed opt-in and independent full-GPU names, before any member/host IO."""
    check(type(value) is dict)
    shape(
        value,
        "key_prefix"
        + (" qualified_prefix" if "qualified_prefix" in value else "")
        + (" mofed_metadata_only" if "mofed_metadata_only" in value else ""),
    )
    check(value["key_prefix"] == PREFIX)
    qualified = value.get("qualified_prefix", QUALIFIED)
    check(type(qualified) is str and qualified in {QUALIFIED, DEVICE_PLUGIN_QUALIFIED})
    extra = set()
    if "mofed_metadata_only" in value:
        check(value["mofed_metadata_only"] is True and qualified == DEVICE_PLUGIN_QUALIFIED)
        extra = {MOFED_METADATA}
    check(type(device_uuids) is list and 0 < len(device_uuids) <= 64)
    check(all(type(device) is str for device in device_uuids))
    check(len(set(device_uuids)) == len(device_uuids))
    for device in device_uuids:
        check(type(device) is str and device.startswith("GPU-"))
        uuid(device[4:])
    request = message("CreateContainerRequest").FromString(create_opaque_policy(approved_raw))
    # An independently authored annotation cannot be silently shadowed by
    # this class. Additional requests stay denied except explicitly authored
    # MOFED request metadata. It is never looked up or injected into an OCI spec.
    check(not any(k.startswith("cdi.k8s.io/") for k in request.config.annotations))
    names = tuple(d.name for d in request.config.CDI_devices)
    check(len(names) == len(set(names)) == len(device_uuids) + len(extra))
    check(set(names) == {qualified + device for device in device_uuids} | extra)
    return names  # Keep the independently authored order, not incoming order.


def residue(raw, value, approved_raw, device_uuids):
    """Normalize a comparison copy ONLY; never alter returned or retained wire."""
    names = declaration(value, approved_raw, device_uuids)
    request = message("CreateContainerRequest").FromString(create_opaque(raw))
    check(tuple(d.name for d in request.config.CDI_devices) == names)
    keys = [k for k in request.config.annotations if k.startswith("cdi.k8s.io/")]
    check(len(keys) == 1)
    key = keys[0]
    check(re.fullmatch(re.escape(PREFIX) + REQUEST_ID, key) is not None)
    check(request.config.annotations[key] == ",".join(names))
    del request.config.annotations[key]
    return request.SerializeToString(deterministic=True)
