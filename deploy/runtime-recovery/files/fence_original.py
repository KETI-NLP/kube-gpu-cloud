"""Fence the already-registered original S1 using the central incident scope."""

from pathlib import Path

from gpu_platform_agent.authority_relay import AuthorityRemote, read_token
from gpu_platform_agent.incident_native_retirement import RetirementRemote, retire
from gpu_platform_agent.incident_s1_write_fence import seal
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs
from gpu_platform_evidence.node_observation import require, shape


def fence_original(value, ready, raw_ready):
    shape(value, "deploymentId server address caPath caSHA")
    token = Path("/usr/local/etc/token").resolve(strict=True)
    require(token.is_relative_to("/usr/local/etc"))
    authority = RetirementRemote(
        AuthorityRemote(
            "release",
            value["server"],
            read_token(token),
            ca_file=value["caPath"],
            ca_sha256=value["caSHA"],
            connect_address=value["address"],
        ),
        value["deploymentId"],
    )
    arguments = _journal_inputs(ready["originals"]["startup"])
    journal = S1InstallJournal(**arguments, existing_only=True)
    try:
        retired = retire(journal, authority, raw_ready)
    finally:
        journal.close()
    journal = S1InstallJournal(**arguments, read_only=True)
    try:
        fenced = seal(journal, authority, raw_ready)
    finally:
        journal.close()
    require(fenced["receipt"]["kernel_S1_writes_denied"] is True)
    return dict(original_fenced=True, retirement=retired, fence=fenced)
