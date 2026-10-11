"""Independent NVIDIA control literals, never device/OCI/native authority.

The original trusted manager authors runtime_environment before receiving CRI.
Do not learn flags from a request, look up CDI specs, or enable any native hook.
The original central draft/binding and exact final program checks still apply.
"""

CONTROLS = frozenset({"NVIDIA_GDRCOPY", "NVIDIA_GDS", "NVIDIA_MOFED"})
FLAGS = {
    "gdrcopy_enabled": "NVIDIA_GDRCOPY",
    "gds_enabled": "NVIDIA_GDS",
    "mofed_enabled": "NVIDIA_MOFED",
}


def controls(environment):
    """Comparison-only copy; only explicit enabled literals may be declared."""
    if type(environment) is not dict:
        raise ValueError("RuntimeDevicePluginEnvironmentRejected")
    result = {key: value for key, value in environment.items() if key in CONTROLS}
    if any(type(value) is not str or value != "enabled" for value in result.values()):
        raise ValueError("RuntimeDevicePluginEnvironmentRejected")
    return result


def independent_environment(flags):
    """Pure authoring from all three explicit bool flags, never producer IO.

    False means absent, not an invented disable value. These flags must be
    independently established for the original pinned producer at admission.
    The returned values fit the existing manager's runtime_environment input.
    """
    if (
        type(flags) is not dict
        or flags.keys() != FLAGS.keys()
        or any(type(value) is not bool for value in flags.values())
    ):
        raise ValueError("RuntimeDevicePluginEnvironmentRejected")
    return {name: "enabled" for key, name in FLAGS.items() if flags[key]}
