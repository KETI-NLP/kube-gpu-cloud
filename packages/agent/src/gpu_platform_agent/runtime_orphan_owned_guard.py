"""Deny-only original orphan binding for the EXISTING official Owned cleanup.

No native effects, source, FD export, new recovery actor/permission provider or
accountant. A separate approved current actor still uses the existing signed
S1/native graph, locks, central Owned leases and cleanup journals. The original
keeper keeps its pair even after successful application cleanup.
"""

import os

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent.runtime_gpu_host_references import reference
from gpu_platform_agent.runtime_native_fd_keeper import inspect_keeper, receipt_valid
from gpu_platform_agent.scoped_runc import path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-original-orphan-owned-guard/v1"


def check(value):
    if not value:
        raise ValueError("RuntimeOriginalOrphanOwnedRejected")


def options(value):
    shape(value, "receipt_file expected_record_sha256")
    path_parts(value["receipt_file"])
    sha(value["expected_record_sha256"])


class OriginalOrphanOwnedGuard:
    """Original store/server/pair identity only, NEVER current Owned authority."""

    def __init__(self, custody, value):
        from gpu_platform_agent.runtime_host_owned_command import _Custody

        check(type(custody) is _Custody)
        options(value)
        raw = custody.retain(value["receipt_file"], 32768)
        receipt = decode_json(raw, "original orphan keeper receipt")
        receipt_valid(receipt)
        check(raw == canonical(receipt) and value["receipt_file"] == receipt["path"] + ".json")
        self.pid = os.getpid()
        self.receipt = raw
        self.expected_record = value["expected_record_sha256"]
        self.pin = self.pid, self.receipt, self.expected_record
        self.record = canonical(self.current()["record"])

    def current(self):
        check(
            self.pid == os.getpid() and self.pin == (self.pid, self.receipt, self.expected_record)
        )
        result = inspect_keeper(decode_json(self.receipt, "original orphan keeper receipt"))
        check(result["retained"] is result["original_owner_exited"] is True)
        check(result["retired"] is False and digest(result["record"]) == self.expected_record)
        if hasattr(self, "record"):
            check(canonical(result["record"]) == self.record)
        return result

    def bind_original(self, journal, inventory):
        """Same original signed S1 member, not a caller-selected native path."""
        from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal

        check(type(journal) is S1InstallJournal and journal.read_only and inventory is not None)
        report = self.current()
        record = report["record"]
        shape(record, "reference kernel")
        ref = reference(record["reference"], journal.header)
        check(ref in inventory["members"])
        check(record["kernel"]["plan_sha256"] == ref["plan_sha256"])
        check(record["kernel"]["target_sha256"] == ref["binding"]["target_sha256"])
        receipt = decode_json(self.receipt, "original orphan keeper receipt")
        check(receipt["server"]["boot_id"] == journal.header["boot_id"])
        check(record["kernel"]["anchor"]["boot_id"] == journal.header["boot_id"])
        self.current()

    def summary(self):
        self.current()
        return dict(
            profile=PROFILE,
            original_record_sha256=self.expected_record,
            original_keeper_receipt_sha256=digest(decode_json(self.receipt, "orphan receipt")),
            original_owner_exited=True,
            original_native_pair_retained=True,
            native_metadata_retired=False,
            execution_enabled=False,
            physical_release_verified=False,
            settlement_authorized=False,
        )
