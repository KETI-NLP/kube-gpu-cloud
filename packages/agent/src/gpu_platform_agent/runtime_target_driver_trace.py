"""Bounded prospective cgroup-subtree RM-candidate/UVM lifecycle observation.

Original cgroup2 inode/level selects creations, never a discovered PID/name.
Every matching allocation is tracked, not only the first root. Exact pointers
stay in private maps; destruction may run outside the original cgroup/thread.
RM-size candidates overapproximate class blocks; this is NOT GPU authority.
"""

import struct

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import OBJECT_BYTES
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _Program, _UVMTrace

LIMIT = 1024


def instructions(
    state_fd,
    threads_fd,
    objects_fd,
    group_id,
    level,
    kind,
    *,
    rm,
    all_rm_blocks=False,
    rm_block_sizes=False,
    rm_block_callers=False,
    rm_rwlock=False,
    rm_system_pages=False,
    rm_dma=False,
    rm_dmabuf_import=False,
    rm_imported_sgt=False,
    rm_exported_private=False,
    rm_export_ops=None,
    rm_error_sites_fd=None,
    rm_native_page_sites=False,
    rm_page_tasks=None,
    rm_rw_link=None,
    rm_retirement=None,
    rm_resource_generation=None,
    rm_page_backings=None,
    rm_import_backing=None,
    rm_sgt_backing=None,
    rm_native_invocation=None,
    rm_native_graph=None,
):
    check(all(type(v) is int and 0 <= v < 2**31 for v in (state_fd, threads_fd, objects_fd)))
    check(type(group_id) is int and 0 < group_id < 2**63)
    check(type(level) is int and 1 <= level <= 32 and type(rm) is bool)
    check(kind in {"create-entry", "create-return", "destroy-entry", "destroy-return"})
    check(type(all_rm_blocks) is bool and (not all_rm_blocks or rm))
    check(type(rm_block_sizes) is bool and (not rm_block_sizes or rm and all_rm_blocks))
    check(type(rm_block_callers) is bool and (not rm_block_callers or rm_block_sizes))
    check(
        type(rm_rwlock) is bool
        and (
            not rm_rwlock
            or rm
            and not all_rm_blocks
            and not rm_block_sizes
            and not rm_block_callers
        )
    )
    check(
        type(rm_system_pages) is bool
        and (
            not rm_system_pages
            or rm
            and not all_rm_blocks
            and not rm_block_sizes
            and not rm_block_callers
            and not rm_rwlock
        )
    )
    check(
        type(rm_dma) is bool
        and (
            not rm_dma
            or rm
            and not any(
                (all_rm_blocks, rm_block_sizes, rm_block_callers, rm_rwlock, rm_system_pages)
            )
        )
    )
    check(
        type(rm_dmabuf_import) is bool
        and (
            not rm_dmabuf_import
            or rm
            and not any(
                (
                    all_rm_blocks,
                    rm_block_sizes,
                    rm_block_callers,
                    rm_rwlock,
                    rm_system_pages,
                    rm_dma,
                )
            )
        )
    )
    check(
        type(rm_imported_sgt) is bool
        and (
            not rm_imported_sgt
            or rm
            and rm_resource_generation is not None
            and not any(
                (
                    all_rm_blocks,
                    rm_block_sizes,
                    rm_block_callers,
                    rm_rwlock,
                    rm_system_pages,
                    rm_dma,
                    rm_dmabuf_import,
                )
            )
        )
    )
    check(
        type(rm_exported_private) is bool
        and (
            not rm_exported_private
            or rm
            and rm_resource_generation is not None
            and not any(
                (
                    all_rm_blocks,
                    rm_block_sizes,
                    rm_block_callers,
                    rm_rwlock,
                    rm_system_pages,
                    rm_dma,
                    rm_dmabuf_import,
                    rm_imported_sgt,
                )
            )
        )
    )
    check(
        rm_export_ops is None
        if not rm_exported_private
        else type(rm_export_ops) is int and 2**32 <= rm_export_ops < 2**64
    )
    typed = (
        rm_rwlock
        or rm_system_pages
        or rm_dma
        or rm_dmabuf_import
        or rm_imported_sgt
        or rm_exported_private
    )
    check(
        rm_error_sites_fd is None
        or type(rm_error_sites_fd) is int
        and 0 <= rm_error_sites_fd < 2**31
        and rm_error_sites_fd not in {state_fd, threads_fd, objects_fd}
        and rm
        and (
            all_rm_blocks
            and not any((rm_block_sizes, rm_block_callers, typed))
            or rm_system_pages
            and rm_resource_generation is not None
            and rm_native_graph is not None
        )
    )
    check(
        rm_rw_link is None
        or type(rm_rw_link) is tuple
        and len(rm_rw_link) == 4
        and all(type(v) is int and 0 <= v < 2**31 for v in rm_rw_link)
        and len(set(rm_rw_link)) == 4
        and state_fd not in rm_rw_link
        and rm_error_sites_fd not in rm_rw_link
        and rm
        and not any((rm_block_sizes, rm_block_callers, rm_system_pages, rm_dma, rm_dmabuf_import))
        and (
            all_rm_blocks
            and rm_error_sites_fd is not None
            and objects_fd == rm_rw_link[1]
            and threads_fd not in rm_rw_link
            or rm_rwlock
            and rm_error_sites_fd is None
            and (objects_fd, threads_fd) == rm_rw_link[2:]
        )
    )
    create = kind.startswith("create")
    check(
        rm_retirement is None
        or type(rm_retirement) is tuple
        and len(rm_retirement) == 5
        and all(type(v) is int and 0 <= v < 2**31 for v in rm_retirement)
        and len(set(rm_retirement)) == 5
        and len({state_fd, threads_fd, objects_fd}) == 3
        and objects_fd == rm_retirement[1]
        and rm_error_sites_fd not in rm_retirement
        and rm_rw_link is None
        and rm
        and not any((rm_block_sizes, rm_block_callers, rm_system_pages, rm_dma, rm_dmabuf_import))
        and (
            all_rm_blocks
            and rm_error_sites_fd is not None
            and state_fd == rm_retirement[4]
            and threads_fd not in rm_retirement
            or rm_rwlock
            and rm_error_sites_fd is None
            and threads_fd == rm_retirement[3]
            and state_fd not in rm_retirement
        )
    )
    check(
        type(rm_native_page_sites) is bool
        and (
            not rm_native_page_sites
            or rm_error_sites_fd is not None
            and rm_system_pages
            and rm_native_graph is not None
        )
    )
    resource = rm_resource_generation is not None
    check(
        not resource
        or type(rm_resource_generation) is tuple
        and len(rm_resource_generation) == 3
        and all(type(v) is int and 0 <= v < 2**31 for v in rm_resource_generation)
        and len(set((state_fd, threads_fd, *rm_resource_generation))) == 5
        and objects_fd == rm_resource_generation[1]
        and rm
        and sum((rm_system_pages, rm_dma, rm_dmabuf_import, rm_imported_sgt, rm_exported_private))
        == 1
        and not any((all_rm_blocks, rm_rwlock, rm_block_sizes, rm_block_callers))
        and rm_rw_link is rm_retirement is None
    )
    check(
        rm_page_backings is None
        or resource
        and rm_dma
        and type(rm_page_backings) is tuple
        and len(rm_page_backings) == 2
        and all(type(v) is int and 0 <= v < 2**31 for v in rm_page_backings)
        and len(set((state_fd, threads_fd, *rm_resource_generation, *rm_page_backings))) == 7
    )
    check(not resource or not rm_dma or rm_page_backings is not None)
    check(
        rm_sgt_backing is None
        or resource
        and rm_dma
        and type(rm_sgt_backing) is int
        and 0 <= rm_sgt_backing < 2**31
        and rm_sgt_backing not in (state_fd, threads_fd, *rm_resource_generation, *rm_page_backings)
    )
    check(
        rm_import_backing is None
        if not rm_imported_sgt
        else type(rm_import_backing) is int
        and 0 <= rm_import_backing < 2**31
        and rm_import_backing not in (state_fd, threads_fd, *rm_resource_generation)
    )
    linked = rm_rw_link is not None or rm_retirement is not None or resource
    if rm_native_graph is not None:
        from gpu_platform_agent.rm_native_graph_program import validate

        check(resource and rm_native_invocation is None)
        validate(rm_native_graph, (state_fd, threads_fd, *rm_resource_generation))
        check((group_id, level) == (rm_native_graph[0].group_id, rm_native_graph[0].level))
        expected = (
            1
            if rm_system_pages
            else 3
            if rm_dmabuf_import
            else 4
            if rm_imported_sgt
            else 5
            if rm_dma
            else 0
        )
        check(rm_native_graph[5] in ({1, 2} if expected == 1 else {expected}))
    if resource and rm_error_sites_fd is not None:
        check(
            rm_system_pages
            and rm_native_graph is not None
            and len(rm_native_graph) == 8
            and rm_native_graph[5] in {1, 2}
            and rm_error_sites_fd not in (*rm_resource_generation, *rm_native_graph[1:5])
        )
    if rm_page_tasks is not None:
        check(rm_native_page_sites and resource and rm_system_pages and rm_native_graph is not None)
        check(type(rm_page_tasks) is tuple and len(rm_page_tasks) == 3)
        owned = (
            state_fd,
            threads_fd,
            *rm_resource_generation,
            *rm_native_graph[1:5],
            rm_error_sites_fd,
            *rm_page_tasks,
        )
        check(all(type(fd) is int and 0 <= fd < 2**31 for fd in owned))
        check(len(set(owned)) == len(owned))
    if rm_native_invocation is not None:
        from gpu_platform_agent.rm_import_invocation_program import validate

        check(resource and rm_dmabuf_import)
        validate(rm_native_invocation, (state_fd, threads_fd, *rm_resource_generation))
        check(
            (group_id, level) == (rm_native_invocation[0].group_id, rm_native_invocation[0].level)
        )
    generations = rm_retirement is not None or resource
    if resource:
        from gpu_platform_agent.runtime_rm_resource_program import resource_program

        p = resource_program(
            rm_resource_generation,
            (rm_import_backing,)
            if rm_imported_sgt
            else (*rm_page_backings, rm_sgt_backing)
            if rm_sgt_backing is not None
            else rm_page_backings,
            kind,
            rm_dma,
            rm_dmabuf_import,
            sgt=rm_imported_sgt,
            native_invocation=rm_native_invocation,
            native_graph=rm_native_graph,
            error_sites=rm_error_sites_fd,
            native_page_sites=rm_native_page_sites,
            page_tasks=rm_page_tasks,
        )
    elif rm_retirement is not None:
        from gpu_platform_agent.runtime_rm_retirement_program import retirement_program

        p = retirement_program(rm_retirement, rm_error_sites_fd, kind, objects_fd)
    elif rm_rw_link is not None:
        from gpu_platform_agent.runtime_rm_generation_program import linked_program

        p = linked_program(rm_rw_link, rm_error_sites_fd, kind, objects_fd)
    elif rm_error_sites_fd is None:
        p = _Program()
    else:
        from gpu_platform_agent.runtime_rm_os_error_program import _ErrorProgram

        p = _ErrorProgram(rm_error_sites_fd, kind, objects_fd)
    e, b = p.emit, p.branch

    def fail(op, reason, *, dst=0, src=0, imm=0, status=False, helper_errno=False):
        if rm_error_sites_fd is None:
            b(op, "error", dst=dst, src=src, imm=imm)
        else:
            p.failure(
                op, reason, dst=dst, src=src, imm=imm, status=status, helper_errno=helper_errno
            )

    e(0xBF, dst=6, src=1)
    if rm_native_invocation is not None or rm_native_graph is not None:
        p.callback_init()
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    if rm_native_invocation is not None or rm_native_graph is not None:
        p.admit()
    e(0x85, imm=14)
    if create:
        # Kernel PID/TGID has high bit clear. Separate allocator/free frames.
        e(0x18, dst=1, imm=0)
        e(0, imm=-(2**31))
        e(0x4F, dst=0, src=1)
    e(0x7B, dst=10, src=0, off=-8)
    p.map(threads_fd)
    p.address(2, -8)
    e(0x85, imm=1)
    e(0xBF, dst=9, src=0)
    if kind.endswith("entry"):
        # Existing outer selected frame must also count foreign nested calls.
        b(0x15, "new-frame", dst=9, imm=0)
        e(0x79, dst=1, src=9, off=8)
        fail(0x35, "depth_limit", dst=1, imm=8)
        e(0x07, dst=1, imm=1)
        e(0x7B, dst=9, src=1, off=8)
        if create:
            if rm:
                if all_rm_blocks or typed:
                    fail(0x05, "nested_create")  # No shared nested output frame.
                else:
                    e(0x79, dst=1, src=6, off=8)
                    b(0x15, "error", dst=1, imm=OBJECT_BYTES)
            else:
                b(0x05, "error")  # recursive selected UVM creation is unsupported
        else:
            if rm_dma:
                e(0x79, dst=3, src=6, off=24)  # public unmap's fourth argument void**
                b(0x15, "exit", dst=3, imm=0)  # definitively not a tracked nonnull mapping
                e(0x7A, dst=10, off=-16, imm=0)
                p.address(1, -16)
                e(0xB7, dst=2, imm=8)
                e(0x85, imm=113)
                b(0x55, "error", dst=0, imm=0)
                e(0x79, dst=8, src=10, off=-16)
            else:
                e(0x79, dst=8, src=6, off=0)
            e(0x7B, dst=10, src=8, off=-16)
            p.map(objects_fd)
            p.address(2, -16)
            e(0x85, imm=1)
            fail(0x55, "nested_tracked_free", dst=0, imm=0)
        if not create or rm and not all_rm_blocks and not typed:
            b(0x05, "exit")
        p.label("new-frame")
        if create:
            e(0xB7, dst=1, imm=level)
            e(0x85, imm=123)  # get_current_ancestor_cgroup_id, includes subtree
            e(0x18, dst=1, imm=(group_id & 0xFFFFFFFF) - (2**32 if group_id & 2**31 else 0))
            e(0, imm=group_id >> 32)
            b(0x5D, "exit", dst=0, src=1)
            if rm and not all_rm_blocks and not typed:
                e(0x79, dst=1, src=6, off=8)
                b(0x55, "exit", dst=1, imm=OBJECT_BYTES)
            if rm_exported_private:
                # Linux dma_buf_export_info public ABI for the fixed 64-bit
                # kernel: ops at16, priv at48. NEVER read dma_buf/private RM
                # structures. Select only the SAME loaded nvidia ops identity.
                e(0x79, dst=8, src=6, off=0)
                b(0x15, "error", dst=8, imm=0)
                for offset in (16, 48):
                    e(0xBF, dst=3, src=8)
                    e(0x07, dst=3, imm=offset)
                    p.address(1, -32)
                    e(0xB7, dst=2, imm=8)
                    e(0x85, imm=113)
                    b(0x55, "error", dst=0, imm=0)
                    e(0x79, dst=1, src=10, off=-32)
                    if offset == 16:
                        e(
                            0x18,
                            dst=2,
                            imm=(rm_export_ops & 0xFFFFFFFF)
                            - (2**32 if rm_export_ops & 2**31 else 0),
                        )
                        e(0, imm=(rm_export_ops >> 32) - (2**32 if rm_export_ops & 2**63 else 0))
                        b(0x5D, "exit", dst=1, src=2)
                    else:
                        e(0xBF, dst=8, src=1)
            elif rm_rwlock:
                e(0xB7, dst=8, imm=1)  # no input arguments: only a selected entry marker
            else:
                # Public nv_alloc_system_pages(nv_state_t *, nv_alloc_t *).
                # The opaque second argument is identity only: NEVER dereference.
                e(
                    0x79,
                    dst=8,
                    src=6,
                    off=40
                    if rm_dma or rm_dmabuf_import
                    else 32
                    if rm_imported_sgt
                    else 0
                    if rm and not rm_system_pages
                    else 8,
                )
            fail(0x15, "null_argument", dst=8, imm=0)
        else:
            if rm_dma:
                e(0x79, dst=3, src=6, off=24)  # public unmap input, not a private field
                b(0x15, "exit", dst=3, imm=0)
                e(0x7A, dst=10, off=-16, imm=0)
                p.address(1, -16)
                e(0xB7, dst=2, imm=8)
                e(0x85, imm=113)
                b(0x55, "error", dst=0, imm=0)
                e(0x79, dst=8, src=10, off=-16)
            elif rm_imported_sgt:
                e(0x79, dst=8, src=6, off=24)  # public nv_unregister_sgt priv_data
            else:
                e(0x79, dst=8, src=6, off=0)
            e(0x7B, dst=10, src=8, off=-16)
            p.map(objects_fd)
            p.address(2, -16)
            e(0x85, imm=1)
            b(0x15, "exit", dst=0, imm=0)
            if generations:
                p.begin_destroy()
            else:
                e(0x79, dst=1, src=0, off=0)
                fail(0x55, "unexpected_free_phase", dst=1, imm=1)
            if rm_dma:
                # The same mapping must be unmapped on its ORIGINAL device/count.
                if resource:
                    p.dma_identity()
                e(0x79, dst=1, src=0, off=8)
                e(0x79, dst=2, src=6, off=0)
                b(0x5D, "error", dst=1, src=2)
                e(0x79, dst=1, src=0, off=16)
                e(0x79, dst=2, src=6, off=8)
                b(0x5D, "error", dst=1, src=2)
            if rm_imported_sgt:
                p.dma_identity()
                e(0x79, dst=1, src=0, off=8)  # original public nv_state identity
                e(0x79, dst=2, src=6, off=0)
                b(0x5D, "error", dst=1, src=2)
            # Latch the selected block before publishing its free entry.
            if not generations:
                e(0x7A, dst=0, off=0, imm=2)
        frame = (
            -128
            if resource
            else -48
            if linked
            else -128
            if rm_block_callers
            else -64
            if rm_dma or rm_dmabuf_import
            else -32
            if rm_block_sizes
            else -24
        )
        e(0x7B, dst=10, src=8, off=frame)
        e(0x7A, dst=10, off=frame + 8, imm=1)
        if linked:
            p.entry_frame(frame)
        if rm_dma:
            for offset in (16, 24, 32, 40):
                e(0x7A, dst=10, off=frame + offset, imm=0)
            if create:
                e(0x79, dst=1, src=6, off=0)  # public dma_dev*, opaque identity only
                b(0x15, "error", dst=1, imm=0)
                e(0x7B, dst=10, src=1, off=frame + 16)
                e(0x79, dst=1, src=6, off=8)  # public page_count, never physical bytes
                b(0x15, "error", dst=1, imm=0)
                e(0x7B, dst=10, src=1, off=frame + 24)
                e(0xBF, dst=3, src=8)
                p.address(1, frame + 32)
                e(0xB7, dst=2, imm=8)
                e(0x85, imm=113)  # only the public input/output *priv slot
                b(0x55, "error", dst=0, imm=0)
                if resource:
                    p.backing_frame(frame)
        if rm_imported_sgt and create:
            e(0x79, dst=1, src=6, off=0)  # opaque public nv_state*, not a field read
            b(0x15, "error", dst=1, imm=0)
            e(0x7B, dst=10, src=1, off=frame + 16)
            e(0x79, dst=1, src=6, off=16)  # public page_count argument3
            b(0x15, "error", dst=1, imm=0)
            e(0x7B, dst=10, src=1, off=frame + 24)
            e(0x79, dst=1, src=6, off=48)  # public import_priv argument7, identity only
            e(0x7B, dst=10, src=1, off=frame + 32)
            p.backing_frame(frame)
        if rm_dmabuf_import:
            for offset in (16, 24):
                e(0x7A, dst=10, off=frame + offset, imm=0)
            if create:
                e(0x79, dst=1, src=6, off=0)  # public dma_dev identity, no private read
                b(0x15, "error", dst=1, imm=0)
                e(0x7B, dst=10, src=1, off=frame + 16)
                e(0x61, dst=1, src=6, off=8)  # signed32 input FD; reject negative
                b(0x35, "error", dst=1, imm=2**31 - 1)
                e(0x7B, dst=10, src=1, off=frame + 24)
        if rm_block_sizes:
            if create:
                e(0x79, dst=1, src=6, off=8)  # public NvU64 requested size, no object read
            else:
                e(0xB7, dst=1, imm=0)
            e(0x7B, dst=10, src=1, off=frame + 16)
        if rm_block_callers:
            # Public BPF kernel-stack helper; max8 frames, no private object read.
            for offset in range(24, 96, 8):
                e(0x7A, dst=10, off=frame + offset, imm=0)
            if create:
                e(0xBF, dst=1, src=6)
                p.address(2, frame + 32)
                e(0xB7, dst=3, imm=64)
                e(0xB7, dst=4, imm=0)
                e(0x85, imm=67)  # bpf_get_stack, returns byte count or negative errno
                b(0x15, "error", dst=0, imm=0)
                b(0x35, "error", dst=0, imm=65)  # also rejects unsigned negative errno
                e(0x7B, dst=10, src=0, off=frame + 24)
        p.map(threads_fd)
        p.address(2, -8)
        p.address(3, frame)  # [public output** or selected block*, depth, optional size]
        e(0xB7, dst=4, imm=1)
        e(0x85, imm=2)
        fail(0x55, "thread_insert", dst=0, imm=0)
        p.increment(16 if create else 32)
        if generations and not create:
            p.extra_destroy_count(32)
    else:
        b(0x15, "exit", dst=9, imm=0)
        e(0x79, dst=1, src=9, off=8)
        fail(0x15, "zero_return_depth", dst=1, imm=0)
        b(0x15, "selected-return", dst=1, imm=1)
        e(0x07, dst=1, imm=-1)
        e(0x7B, dst=9, src=1, off=8)
        b(0x05, "exit")
        p.label("selected-return")
        e(0x79, dst=8, src=9, off=0)
        if create:
            if rm_exported_private:
                # Successful dma_buf_export returns a non-ERR dma_buf*, NOT
                # NV_STATUS. Track the ORIGINAL entry's private identity,
                # never the returned buffer address or a late lookup.
                e(0x79, dst=1, src=6, off=0)
                b(0x15, "error", dst=1, imm=0)
                b(0x35, "error", dst=1, imm=-4095)
            elif rm_rwlock:
                e(0x79, dst=8, src=6, off=0)  # public void* os_alloc_rwlock return
            elif rm_system_pages:
                e(0x61, dst=1, src=6, off=0)  # NV_STATUS, not a pointer return
                fail(0x55, "allocation_status_nonzero", dst=1, imm=0, status=True)
            else:
                e(0x61, dst=1, src=6, off=0)
                fail(0x55, "allocation_status_nonzero", dst=1, imm=0, status=True)
                e(0xBF, dst=3, src=8)
                e(0x7A, dst=10, off=-16, imm=0)
                p.address(1, -16)
                e(0xB7, dst=2, imm=8)
                e(0x85, imm=113)
                fail(0x55, "output_read", dst=0, imm=0)
                e(0x79, dst=8, src=10, off=-16)
            fail(0x15, "null_created_object", dst=8, imm=0)
            # Reject capacity over the WHOLE capture, even if old blocks freed.
            e(0x79, dst=1, src=7, off=24)
            fail(0x35, "capture_limit", dst=1, imm=LIMIT)
            e(0x7B, dst=10, src=8, off=-16)
            value = (
                -32
                if resource
                else -40
                if linked
                else -128
                if rm_block_callers
                else -64
                if rm_dma or rm_dmabuf_import
                else -40
                if rm_block_sizes
                else -24
            )
            e(0x7A, dst=10, off=value, imm=1)
            if linked:
                p.link_value(value)
            if rm_dma and not resource:
                for source, destination in ((16, 8), (24, 16), (32, 24)):
                    e(0x79, dst=1, src=9, off=source)
                    e(0x7B, dst=10, src=1, off=value + destination)
            if rm_dmabuf_import and not resource:
                for source, destination in ((16, 8), (24, 16)):
                    e(0x79, dst=1, src=9, off=source)
                    e(0x7B, dst=10, src=1, off=value + destination)
                e(0x85, imm=14)  # creator's original FD namespace, not an adopted PID
                e(0x7B, dst=10, src=0, off=value + 24)
            if rm_block_sizes:
                e(0x79, dst=1, src=9, off=16)
                e(0x7B, dst=10, src=1, off=value + 8)
            if rm_block_callers:
                for offset in range(24, 96, 8):
                    e(0x79, dst=1, src=9, off=offset)
                    e(0x7B, dst=10, src=1, off=value + offset - 8)
            if generations:
                p.publish(value)
            else:
                p.map(objects_fd)
                p.address(2, -16)
                p.address(3, value)
                e(0xB7, dst=4, imm=1)
                e(0x85, imm=2)  # duplicate/ABA while old free is pending rejects
                fail(0x55, "object_insert", dst=0, imm=0, helper_errno=True)
            p.increment(8)  # captured count, NEVER a pointer
            if linked:
                p.after_publish()
        else:
            if rm_dma:
                e(0x61, dst=1, src=6, off=0)  # unmap NV_STATUS must also succeed
                b(0x55, "error", dst=1, imm=0)
            e(0x7B, dst=10, src=8, off=-16)
            p.map(objects_fd)
            p.address(2, -16)
            if generations:
                p.finish_destroy()
            elif typed:
                e(0x85, imm=1)
                b(0x15, "error", dst=0, imm=0)
                e(0x79, dst=1, src=0, off=0)
                b(0x55, "error", dst=1, imm=2)
                e(0x7A, dst=0, off=0, imm=3)  # positive typed free RETURN, not absence
            else:
                e(0x85, imm=3)
                fail(0x55, "object_delete", dst=0, imm=0)
            e(0x85, imm=14)
            e(0x7B, dst=7, src=0, off=56)  # metadata only, no object address
        p.increment(24 if create else 40)
        if generations and not create:
            p.extra_destroy_count(40)
        p.map(threads_fd)
        p.address(2, -8)
        e(0x85, imm=3)
        fail(0x55, "thread_delete", dst=0, imm=0)
    b(0x05, "exit")
    return p.finish()


class TargetTrace(_UVMTrace):
    THREAD_VALUE_BYTES = 16

    def __init__(self, current, group_id, level, *, rm, thread_bound=False):
        check(type(rm) is type(thread_bound) is bool)
        self.group_id, self.level, self.rm = group_id, level, rm
        # Validate before any kernel syscall or FD allocation.
        instructions(0, 1, 2, group_id, level, "create-entry", rm=rm)
        if rm:
            self.CREATE_FUNCTION, self.DESTROY_FUNCTION = b"os_alloc_mem\0", b"os_free_mem\0"
            self.KERNEL_MODULE = "nvidia"
        self.scope_pin = self._scope()
        super().__init__(current, thread_bound=thread_bound)

    def _scope(self):
        return (
            self.group_id,
            self.level,
            self.rm,
            self.CREATE_FUNCTION,
            self.DESTROY_FUNCTION,
            self.KERNEL_MODULE,
            self.THREAD_VALUE_BYTES,
        )

    def _fresh(self):
        check(self.scope_pin == self._scope())
        super()._fresh()

    def extra_maps(self):
        self.objects_fd = self._keep(self._bpf(0, struct.pack("=IIIII", 1, 8, 8, LIMIT, 0)))

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.threads_fd,
            self.objects_fd,
            self.group_id,
            self.level,
            kind,
            rm=self.rm,
        )
