"""Synthetic NEW pre-COMMIT frames; never modifies actual saved Raw."""

from importlib import import_module

from gpu_platform_evidence import runtime_gsp_diagnostic as wire

MATERIALS = {
    wire.PAGE_GUARD_MODE: "test_page_guard_s1",
    wire.TASK_PAGE_MODE: "test_rm_task_page_origins",
    wire.POLICY_COPY_MODE: "test_rm_policy_copy_decode",
    wire.UNIX_REGISTRATION_MODE: "test_rm_unix_registration_decode",
    wire.UNIX_FILE_MODE: "test_rm_unix_file_decode",
    wire.CLIENT_CONTEXT_MODE: "test_rm_client_context_decode",
    wire.FIRMWARE_CONTROL_MODE: "test_rm_firmware_control_decode",
    wire.CONTROL_COPY_MODE: "test_rm_control_copy_decode",
    wire.CONTROL_QUEUE_MODE: "test_rm_control_queue_decode",
    wire.CONTROL_QUEUE_COMPACT_MODE: "test_compact_control_queue_decode",
    wire.CLOSE_SPAN_MODE: "test_rm_close_span_decode",
    wire.OUTER_CLOSE_MODE: "test_rm_outer_close_decode",
    wire.ROOT_FREE_MODE: "test_rm_root_free_decode",
    wire.VMA_CUSTODY_MODE: "test_rm_vma_custody_decode",
    wire.VMA_JOINT_MODE: "test_rm_vma_joint_custody",
    wire.VMA_CONTEXT_MODE: "mapping_context_fixtures",
    wire.CLIENT_STORAGE_MODE: "client_storage_fixtures",
}


def material(mode, scope=None):
    return import_module(MATERIALS[mode]).material(scope)
