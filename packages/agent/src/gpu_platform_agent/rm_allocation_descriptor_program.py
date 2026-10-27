"""Fixed NVOS02 kernel arg-copy metadata, no pointer/FD numbers exported.

Same original window slot/worker/arg-copy admission. Never dereference pMemory
or query an FD. Read 16 bytes at +24 and four at +48 only for native ABI4/56.
No payload/user memory, independent loader, new authority or accounting.
"""

RECORD_BYTES = 64
MODE = "rm-native-allocation-descriptors"


def capture(
    p,
    fd,
    entry,
    *,
    share_policy=False,
    policy_copy=False,
    unix_registration=False,
    active_fd=None,
    unix_files=None,
    firmware_control=False,
):
    e, b = p.emit, p.branch
    e(0x7B, dst=10, src=9, off=-152)  # original native row pointer
    p.map(fd)
    p.address(2, -4)  # SAME original reserved native slot
    e(0x85, imm=1)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    e(0x79, dst=1, src=9, off=56)
    b(0x55, "error", dst=1, imm=0 if entry else 1)
    if unix_registration:
        from gpu_platform_agent.rm_unix_registration_program import (
            descriptor_branch as unix_descriptor_branch,
        )

        unix_descriptor_branch(p, entry, active_fd, generations=unix_files)
    if firmware_control:
        from gpu_platform_agent.rm_firmware_control_program import (
            descriptor_branch as firmware_descriptor_branch,
        )

        firmware_descriptor_branch(p, entry)
    if policy_copy:
        from gpu_platform_agent.rm_policy_copy_program import (
            descriptor_branch as copy_descriptor_branch,
        )

        copy_descriptor_branch(p, entry)
    elif share_policy:
        from gpu_platform_agent.rm_share_policy_program import (
            descriptor_branch as share_descriptor_branch,
        )

        share_descriptor_branch(p, entry)
    for offset in (0, 8, 16):
        e(0x7A, dst=9, off=offset + (0 if entry else 24), imm=0)
    e(0x79, dst=1, src=10, off=-144)
    b(0x55, "descriptor-none", dst=1, imm=4)
    if entry:
        e(0x7A, dst=9, off=48, imm=1)
    else:
        e(0x79, dst=1, src=9, off=48)
        b(0x55, "error", dst=1, imm=1)
    p.read(-192, 16, 8, 24)  # pMemory is reduced to zeroness on private stack
    e(0x7A, dst=10, off=-176, imm=0)
    p.read(-176, 4, 8, 48)
    e(0x79, dst=1, src=10, off=-184)
    e(0x7B, dst=9, src=1, off=0 if entry else 24)
    e(0x79, dst=1, src=10, off=-192)
    e(0xB7, dst=2, imm=0)
    b(0x15, "descriptor-pointer", dst=1, imm=0)
    e(0xB7, dst=2, imm=1)
    p.label("descriptor-pointer")
    e(0x7B, dst=9, src=2, off=8 if entry else 32)
    e(0x61, dst=1, src=10, off=-176)
    p.constant(2, 0xFFFFFFFF)
    b(0x5D, "descriptor-fd-not-minus-one", dst=1, src=2)
    e(0xB7, dst=2, imm=0)  # -1, not a descriptor
    b(0x05, "descriptor-fd")
    p.label("descriptor-fd-not-minus-one")
    e(0x57, dst=1, imm=-(2**31))
    e(0xB7, dst=2, imm=1)  # nonnegative FD, identity NOT established
    b(0x15, "descriptor-fd", dst=1, imm=0)
    e(0xB7, dst=2, imm=2)  # other negative FD: retain explicit unsupported state
    p.label("descriptor-fd")
    e(0x7B, dst=9, src=2, off=16 if entry else 40)
    b(0x05, "descriptor-publish")
    p.label("descriptor-none")
    e(0x79, dst=1, src=9, off=48)
    b(0x55, "error", dst=1, imm=0)
    p.label("descriptor-publish")
    e(0xB7, imm=0 if entry else 1)
    e(0xB7, dst=1, imm=1 if entry else 2)
    e(0xDB, dst=9, src=1, off=56, imm=0xF1)
    b(0x55, "error", dst=0, imm=0 if entry else 1)
    e(0x79, dst=9, src=10, off=-152)
