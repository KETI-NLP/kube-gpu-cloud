"""Author ORIGINAL runc Options bytes, never a task/Create or execution grant.

Only the four existing CRINativeOptions/BinaryName inputs are emitted. All
other upstream Options fields remain defaults; no request, file, discovery,
profile, journal or authority is accepted. The original Go compiler and
native hook still validate/equal the complete Options and task wire.
"""

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory

from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.scoped_runc import path_parts


def native_options(binary, cri):
    """Pure installation-owned serializer, not policy from incoming options.

    Field numbers match containerd api v1.10.0 containerd.runc.v1.Options.
    Use protobuf's writer, not handwritten wire or Any: daemon-supply expects
    the Options payload itself. Delete/kill flags remain the original routing
    policy, not Options fields. No systemd-cgroup/default-runc/restore route.
    """
    try:
        if type(cri) is not CRINativeOptions:
            raise ValueError()
        path_parts(binary)
        # A frozen dataclass can still be tampered with by a trusted Python
        # caller. Revalidate detached declared fields rather than trust type.
        cri = CRINativeOptions.from_record(cri.record())
        path_parts(cri.shim_root)
        if binary == "/" or cri.shim_root == "/":
            raise ValueError()
        schema = descriptor_pb2.FileDescriptorProto(
            name="runc-options-author.proto", syntax="proto3"
        )
        schema.package = "containerd.runc.v1"
        message = schema.message_type.add(name="Options")
        for number, name, kind in (
            (1, "no_pivot_root", descriptor_pb2.FieldDescriptorProto.TYPE_BOOL),
            (2, "no_new_keyring", descriptor_pb2.FieldDescriptorProto.TYPE_BOOL),
            (6, "binary_name", descriptor_pb2.FieldDescriptorProto.TYPE_STRING),
            (7, "root", descriptor_pb2.FieldDescriptorProto.TYPE_STRING),
        ):
            message.field.add(name=name, number=number, type=kind, label=1)
        pool = descriptor_pool.DescriptorPool()
        pool.Add(schema)
        options = message_factory.GetMessageClass(
            pool.FindMessageTypeByName("containerd.runc.v1.Options")
        )(
            no_pivot_root=cri.no_pivot,
            no_new_keyring=cri.no_new_keyring,
            binary_name=binary,
            root=cri.shim_root,
        )
        raw = options.SerializeToString(deterministic=True)
        if not 0 < len(raw) <= 32768:
            raise ValueError()
        return raw
    except Exception:
        raise ValueError("RuntimeIndependentNativeOptionsRejected") from None
