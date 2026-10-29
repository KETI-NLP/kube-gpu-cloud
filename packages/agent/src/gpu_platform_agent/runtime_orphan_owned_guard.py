"""Deny-only original orphan binding for the EXISTING official Owned cleanup.

No native effects, source, FD export, new recovery actor/permission provider or
accountant. A separate approved current actor still uses the existing signed
S1/native graph, locks, central Owned leases and cleanup journals. By default
the keeper keeps its pair after application cleanup. Explicit disposal requires
original kernel end and durable metadata; allocated histories additionally need
the existing completed claim result and fresh central settlement reauthorization.
"""

import os

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent.runtime_gpu_host_references import reference
from gpu_platform_agent.runtime_native_fd_keeper import inspect_keeper, receipt_valid
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-original-orphan-owned-guard/v1"


def check(value):
    if not value:
        raise ValueError("RuntimeOriginalOrphanOwnedRejected")


def options(value):
    shape(
        value,
        "receipt_file expected_record_sha256"
        + (" retire_metadata" if "retire_metadata" in value else ""),
    )
    path_parts(value["receipt_file"])
    sha(value["expected_record_sha256"])
    if "retire_metadata" in value:
        check(value["retire_metadata"] is True)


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
        self.retire_metadata = value.get("retire_metadata", False)
        self.pin = self.pid, self.receipt, self.expected_record, self.retire_metadata
        self.terminal = self.terminal_pin = self.bound = None
        self.attempted = self.helper_exit_observed = False
        if self.retire_metadata:
            try:
                self._adopt_result()
            except FileNotFoundError:
                pass  # Missing derived metadata is not end/retirement evidence.
        self.record = canonical(self.current()["record"])

    def _read_result(self):
        from gpu_platform_agent.runtime_orphan_retirement import read_result

        receipt = decode_json(self.receipt, "orphan receipt")
        directory, leaf = receipt["path"].rsplit("/", 1)
        with opened(directory, directory=True) as fd:
            DirectoryPin(**receipt["parent"]).matches(fd)
            return read_result(fd, leaf, receipt)

    def _adopt_result(self):
        check(self.retire_metadata is True)
        value, raw, pin = self._read_result()
        check(value["record_sha256"] == self.expected_record)
        if hasattr(self, "record"):
            check(canonical(value["record"]) == self.record)
        self.terminal = self.terminal_pin = (raw, pin)
        return value

    def current(self):
        check(
            self.pid == os.getpid()
            and self.pin == (self.pid, self.receipt, self.expected_record, self.retire_metadata)
        )
        check(self.terminal is self.terminal_pin)
        if self.terminal is not None:
            value, raw, pin = self._read_result()
            check(self.terminal == (raw, pin) and value["record_sha256"] == self.expected_record)
            return dict(
                retained=True, retired=True, original_owner_exited=True, record=value["record"]
            )
        result = inspect_keeper(decode_json(self.receipt, "original orphan keeper receipt"))
        check(result["retained"] is result["original_owner_exited"] is True)
        check(
            (result["retired"] is False or self.retire_metadata)
            and digest(result["record"]) == self.expected_record
        )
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
        self.bound = journal, digest(inventory)

    def retire(self, owner):
        """Existing joint Owned leases/current/CAS; never a new claim release."""
        from gpu_platform_agent.runtime_gpu_app_cleanup import app_receipts, prerequisite
        from gpu_platform_agent.runtime_host_owned import OwnedHostRecovery
        from gpu_platform_agent.runtime_orphan_retirement import eligible, request_retirement

        check(type(owner) is OwnedHostRecovery and self.retire_metadata is True)
        check(self.bound is not None and self.bound[0] is owner.gpu.journal)
        check(not self.attempted)
        with owner._leases():
            check(not self.attempted)
            owner._permissions()
            self.current()
            record = decode_json(self.record, "original orphan record")
            ref = record["reference"]
            check(ref in owner.gpu.refs.values())
            node = owner.gpu.nodes[ref["binding"]["target_sha256"]]
            state = node.handler.authority.journal.state()
            settled = state.get("gpu_claim_release_result") is not None
            if settled:
                from gpu_platform_agent.runtime_settled_orphan import current_settlement

                claim_release_sha256 = current_settlement(owner, node, state, record)
            else:
                eligible(state, record)
            gpu = app_receipts(owner.gpu)
            cpu = prerequisite(owner.sandbox.runtime.handler.authority.journal.state())
            check(
                cpu["original_app_cleanup_recorded"]
                and all(v["original_app_cleanup_recorded"] for v in gpu.values())
            )
            snapshot = digest(owner.gpu.snapshot)
            cleanup = digest(dict(gpu=gpu, cpu=cpu))
            owner._permissions()
            completed = None if self.terminal is None else self._read_result()[0]
            self.attempted = True  # One explicit RPC; no automatic retry after lost ACK.
            value, exited = request_retirement(
                decode_json(self.receipt, "orphan receipt"),
                record,
                native_head=state["head"],
                snapshot_sha256=snapshot,
                cleanup_sha256=cleanup,
                completed=completed,
                **({"claim_release_sha256": claim_release_sha256} if settled else {}),
            )
            check(self._adopt_result() == value)
            self.helper_exit_observed = exited
            check(
                value["native_head"] == state["head"]
                and value["snapshot_sha256"] == snapshot
                and value["cleanup_sha256"] == cleanup
            )
            owner._permissions()
            check(node.handler.authority.journal.state() == state)
            check(
                digest(
                    dict(
                        gpu=app_receipts(owner.gpu),
                        cpu=prerequisite(owner.sandbox.runtime.handler.authority.journal.state()),
                    )
                )
                == cleanup
            )
            if settled:
                check(current_settlement(owner, node, state, record) == claim_release_sha256)
            self.current()
            return value

    def summary(self):
        self.current()
        return dict(
            profile=PROFILE,
            original_record_sha256=self.expected_record,
            original_keeper_receipt_sha256=digest(decode_json(self.receipt, "orphan receipt")),
            original_owner_exited=True,
            original_native_pair_retained=self.terminal is None,
            native_metadata_retired=self.terminal is not None,
            **({"helper_exit_observed": self.helper_exit_observed} if self.retire_metadata else {}),
            execution_enabled=False,
            physical_release_verified=False,
            settlement_authorized=False,
        )
