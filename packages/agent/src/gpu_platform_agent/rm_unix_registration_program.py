"""Exact R580 NV_ESC_REGISTER_FD on the original kernel call window.

Public nv_file_private_t fields +88/+96/+104 only, original x2 kernel nvfp.
Private active+24..63 retains child/selector/entry snapshot for THIS call;
no pointer/FD number leaves it and no object map or late FD adoption exists.
This is a link-state observation, NOT a complete Unix FD generation/lifetime.
"""

CTL_OFFSET, PRIV_OFFSET, TYPE_OFFSET = 88, 96, 104


def descriptor_branch(p, entry, active_fd, *, generations=None):
    e, b = p.emit, p.branch
    # REGISTER_FD has no parameter status: old native kind0 stays opaque.
    for register, value in ((21, 0xC9), (23, 4)):
        e(0x61, dst=1, src=6, off=register * 8)
        b(0x55, "register-descriptor-done", dst=1, imm=value)
    e(0x79, dst=1, src=10, off=-144)
    b(0x55, "error", dst=1, imm=0)
    if entry:
        for at in range(0, 56, 8):
            e(0x79, dst=1, src=9, off=at)
            b(0x55, "error", dst=1, imm=0)
        # Original rm_ioctl x2, NOT the user FD number or a later lookup.
        e(0x79, dst=3, src=6, off=16)
        e(0x7B, dst=10, src=3, off=-72)
    else:
        e(0x79, dst=1, src=9, off=48)
        b(0x55, "error", dst=1, imm=5 if generations is not None else 4)
        p.map(active_fd)
        p.address(2, -16)
        e(0x85, imm=1)
        b(0x15, "error", dst=0, imm=0)
        e(0x7B, dst=10, src=0, off=-208)
        e(0x79, dst=3, src=0, off=24)
    b(0x15, "error", dst=3, imm=0)
    e(0xBF, dst=1, src=3)
    e(0x57, dst=1, imm=7)
    b(0x55, "error", dst=1, imm=0)
    # Only zero/nonzero is exported for ctl_nvfp and its held file reference.
    p.read(-192, 16, 3, CTL_OFFSET)
    if entry:
        e(0x79, dst=3, src=10, off=-72)
    else:
        e(0x79, dst=3, src=10, off=-208)
        e(0x79, dst=3, src=3, off=24)
    e(0x7A, dst=10, off=-176, imm=0)
    p.read(-176, 4, 3, TYPE_OFFSET)
    e(0x7A, dst=10, off=-160, imm=0)
    p.read(-160, 4, 8, 0)  # original public kernel arg-copy, never user memory
    if entry:
        for source, dest in ((-192, -56), (-184, -48), (-176, -40)):
            e(0x79, dst=1, src=10, off=source)
            e(0x7B, dst=10, src=1, off=dest)
        e(0x79, dst=1, src=10, off=-160)
        e(0x7B, dst=10, src=1, off=-64)
        p.constant(2, 0xFFFFFFFF)
        e(0xB7, dst=3, imm=0)  # -1
        b(0x5D, "register-fd-not-minus-one", dst=1, src=2)
        b(0x05, "register-fd-state")
        p.label("register-fd-not-minus-one")
        e(0xB7, dst=3, imm=1)  # nonnegative, no identity implied
        e(0x57, dst=1, imm=-(2**31))
        b(0x15, "register-fd-state", dst=1, imm=0)
        e(0xB7, dst=3, imm=2)  # unsupported other negative
        p.label("register-fd-state")
        e(0x7B, dst=9, src=3, off=0)
        e(0xB7, dst=3, imm=0)
    else:
        e(0x79, dst=3, src=10, off=-208)
        e(0x61, dst=1, src=3, off=32)
        e(0x61, dst=2, src=10, off=-160)
        b(0x5D, "error", dst=1, src=2)  # no selector mutation hidden by zeroness
        e(0xB7, dst=3, imm=0)
        for at, saved, bit in ((-192, 40, 1), (-184, 48, 2), (-176, 56, 4)):
            e(0x79, dst=1, src=10, off=at)
            e(0x79, dst=2, src=10, off=-208)
            e(0x79, dst=2, src=2, off=saved)
            b(0x5D, f"register-different-{bit}", dst=1, src=2)
            e(0x07, dst=3, imm=bit)
            p.label(f"register-different-{bit}")
    # State bit3=entry priv presence, bit4=return priv presence, bits0..2
    # are exact original pointer/type equality (not pointer-derived identity).
    e(0x79, dst=1, src=10, off=-184)
    b(0x15, "register-no-private", dst=1, imm=0)
    e(0x07, dst=3, imm=8 if entry else 16)
    p.label("register-no-private")
    if not entry:
        e(0x79, dst=1, src=9, off=40)
        b(0x15, "register-no-entry-private", dst=1, imm=0)
        e(0x07, dst=3, imm=8)
        p.label("register-no-entry-private")
    e(0x7B, dst=9, src=3, off=40)
    e(0x79, dst=1, src=10, off=-192)
    e(0xB7, dst=2, imm=0)
    b(0x15, "register-no-control", dst=1, imm=0)
    e(0xB7, dst=2, imm=1)
    p.label("register-no-control")
    e(0x7B, dst=9, src=2, off=8 if entry else 24)
    e(0x79, dst=1, src=10, off=-176)
    e(0x7B, dst=9, src=1, off=16 if entry else 32)
    if generations is not None:
        from gpu_platform_agent.rm_unix_file_program import bind

        bind(p, entry, generations[0])
    e(0x7A, dst=9, off=48, imm=5 if generations is not None else 4)
    b(0x05, "descriptor-publish")
    p.label("register-descriptor-done")
