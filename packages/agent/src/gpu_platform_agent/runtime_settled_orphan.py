"""Completed ORIGINAL claim history for metadata disposal, never a new CAS.

Reuse signed native replay and the existing fresh central settlement read.
No claim index, fact/source producer, native effect, ledger or Credit writer.
Incomplete/Unknown claims cannot enter this path.
"""

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_claim_release as claim

from gpu_platform_agent.runtime_gpu_app_cleanup import prerequisite


def check(value):
    if not value:
        raise ValueError("RuntimeSettledOrphanMetadataRejected")


def claim_digest(state, record):
    """Only a completed original result; signed replay remains the source."""
    check(state.get("deadline_kernel") == record["kernel"])
    intent, result = state.get("gpu_claim_release_intent"), state.get("gpu_claim_release_result")
    check(intent is not None and result is not None)
    claim.validate_intent(
        intent,
        record["reference"]["binding"],
        state.get("gpu_allocation_open"),
        state.get("gpu_allocation_close"),
        state.get("gpu_deadline_facts"),
        state.get("gpu_fence_facts"),
        state.get("gpu_physical_facts"),
        state.get("gpu_operational_facts"),
    )
    claim.validate_result(result, intent)
    check(prerequisite(state)["original_app_cleanup_recorded"] is True)
    return digest(dict(intent=intent, result=result))


def current_settlement(owner, node, state, record):
    """Reauthorize existing completion under ORIGINAL whole-graph Owned leases.

    The current receipt must retain the original allocation and reconciliation
    chain. Fresh nonce/time and current schema metadata may differ: this is
    already-completed metadata disposal, not a new claim CAS. This read cannot
    repair an intent, remove a claim, or manufacture missing authority.
    """
    from gpu_platform_agent.runtime_gpu_owned import OwnedGPUCurrent
    from gpu_platform_agent.runtime_host_owned import OwnedHostRecovery
    from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions, reference

    check(type(owner) is OwnedHostRecovery)
    expected = claim_digest(state, record)
    authority = node.handler.authority
    central = authority.current_reader
    check(type(central) is CentralRuntimePermissions)
    reader = central.original_reader
    check(type(reader) is OwnedGPUCurrent)
    check(reader.host_graph is reader.graph_pin is owner.gpu)
    check(reader is authority.gpu_installation_reader is authority.gpu_installation_reader_pin)
    check(reader.authority is authority and reader.native is node.handler.native)
    check(central.authority is authority and central.gpu_binding is not None)
    intent = state["gpu_claim_release_intent"]
    check(central.ref == intent["query"]["reference"])

    def current():
        owner._permissions()
        check(authority.current_reader is central and central.original_reader is reader)
        check(reader is authority.gpu_installation_reader is authority.gpu_installation_reader_pin)
        check(reader.host_graph is reader.graph_pin is owner.gpu)
        check(reader.authority is authority and reader.native is node.handler.native)
        reader._check()
        central.check_gpu_binding()
        check(central.ref == reference(central.target, node.custody_sha256, central.program))
        check(central.ref == intent["query"]["reference"])
        check(authority.journal.state() == state)
        check(claim_digest(state, record) == expected)

    current()
    kwargs = {"operating": True} if intent["profile"] == claim.OPERATING_PROFILE else {}
    fresh = central.remote.settlement_receipt(
        central.ref, intent["query"]["settlement_id"], current=current, **kwargs
    )
    check(fresh["allocation"] == intent["receipt"]["allocation"])
    observed = {"database_snapshot_at", "schema_version", "migration_count"}
    check(
        {k: v for k, v in fresh["snapshot"].items() if k not in observed}
        == {k: v for k, v in intent["receipt"]["snapshot"].items() if k not in observed}
    )
    current()
    return expected
