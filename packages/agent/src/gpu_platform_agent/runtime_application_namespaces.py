"""Closed original application namespace ABI, before member lookup/effects.

The original producer creates private IPC/UTS and uses its sandbox CNI path.
These checks do not enroll a member or authenticate a namespace/physical GPU.
No incoming packet, callback, default policy, host read or history rewrite.
"""

from gpu_platform_evidence.runtime_cri_wire import message


class ApplicationNamespaceABIError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalApplicationNamespacesRejected")


def check_application_namespace_abi(sandbox_wire, create_wire):
    """Check both independently authored opaque policies; never mutate them.

    Only new unbound member compilation uses this producer ABI. Bound/Owned
    readers and old signed history retain their original admission conditions.
    Full opaque packet comparison and current/graph/CNI/native gates remain.
    """
    try:
        for kind, raw in (
            ("RunPodSandboxRequest", sandbox_wire),
            ("CreateContainerRequest", create_wire),
        ):
            if type(raw) is not bytes or not 0 < len(raw) <= 1048576:
                raise ApplicationNamespaceABIError()
            request = message(kind).FromString(raw)
            security = request.config.linux.security_context
            if not security.HasField("namespace_options"):
                raise ApplicationNamespaceABIError()
            namespace = security.namespace_options
            if (
                namespace.network != 0
                or namespace.ipc != 0
                or namespace.pid != 1
                or namespace.target_id
            ):
                raise ApplicationNamespaceABIError()
            if namespace.HasField("userns_options"):
                user = namespace.userns_options
                if user.mode != 2 or user.uids or user.gids:
                    raise ApplicationNamespaceABIError()
    except Exception:
        raise ApplicationNamespaceABIError() from None
