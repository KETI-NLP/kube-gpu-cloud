"""Normal original claim CAS after current central settlement and native custody.

Reuse creator metadata -> S1 journal lock and original independent producers.
No new allocator/ledger, kernel mutation, claim adoption or Unknown clearing.
"""

import os
import threading

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gpu_claim_release as contract
from gpu_platform_evidence.node_observation import uuid
from gpu_platform_evidence.runtime_permissions import CEILING

from gpu_platform_agent.runtime_gpu_allocation import GPUAllocationError, check
from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_gpu_deadline_fact import OriginalGPUDeadlineFactIssuer
from gpu_platform_agent.runtime_gpu_fence_fact import OriginalGPULaunchFenceFactIssuer
from gpu_platform_agent.runtime_gpu_operational_fact import OriginalGPUOperationalReleaseFactIssuer
from gpu_platform_agent.runtime_gpu_physical_fact import OriginalGPUPhysicalReleaseFactIssuer
from gpu_platform_agent.runtime_gpu_release_fact import _OriginalGPUReleaseFactIssuer
from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions, reference
from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader


def release(issuer, settlement_id):
    try:
        check(os.getpid() == issuer.pid)  # Never touch inherited locks on fork.
        uuid(settlement_id)
        owner, authority, target = issuer.creation_lease.owner, issuer.authority, issuer.target
        with owner.metadata, authority.lease(target, "state"):
            issuer._binding()
            issuer.creation_lease.current()
            state = authority.journal.state()
            operating = state.get("gpu_operating_policy") is not None
            profile = contract.OPERATING_PROFILE if operating else contract.PROFILE
            central = authority.current_reader
            check(type(central) is CentralRuntimePermissions)
            # Match the installed bootstrap chain. Do not remove the original
            # process guard to make a settled claim eligible for normal CAS.
            native_reader = central.original_reader
            check(type(native_reader) is OriginalNativeCurrentReader)
            check(native_reader is authority.gpu_native_reader)
            check(
                native_reader.authority is authority
                and native_reader.native is issuer.node.handler.native
            )
            native_reader._check()
            installed = native_reader.original_reader
            check(type(installed) is InstalledGPUCurrent)
            check(
                installed
                is authority.gpu_installation_reader_pin
                is authority.gpu_installation_reader
            )
            check(central.target == target and central.gpu_binding is not None)
            central.check_gpu_binding()

            def bound():
                issuer._binding()
                issuer.creation_lease.current()
                check(authority.current_reader is central)
                check(central.original_reader is native_reader)
                check(native_reader is authority.gpu_native_reader)
                check(native_reader.authority is authority)
                check(native_reader.native is issuer.node.handler.native)
                check(native_reader.original_reader is installed)
                native_reader._check()
                central.check_gpu_binding()
                installed.check_binding()
                check(central.ref == reference(target, issuer.node.custody_sha256, central.program))

            old = state.get("gpu_claim_release_intent")
            if old is not None:
                check(old["query"]["settlement_id"] == settlement_id and old["profile"] == profile)

            def central_receipt(**kwargs):
                if operating:
                    kwargs["operating"] = True
                return central.remote.settlement_receipt(central.ref, settlement_id, **kwargs)

            completed = state.get("gpu_claim_release_result")
            if completed is not None:
                # A durable result is idempotent history, NOT a new claim CAS.
                # Still recheck current central authorization; never erase a
                # new/foreign claim or require a stopped driver to reread history.
                central_receipt(current=bound)
                return _result(issuer, old)
            check(state.get("gpu_allocation_close") is not None)
            slots: tuple[tuple[str, type[_OriginalGPUReleaseFactIssuer], str], ...] = (
                ("gpu_deadline_fact_issuer", OriginalGPUDeadlineFactIssuer, "gpu_deadline_facts"),
                ("gpu_fence_fact_issuer", OriginalGPULaunchFenceFactIssuer, "gpu_fence_facts"),
                (
                    "gpu_physical_fact_issuer",
                    OriginalGPUPhysicalReleaseFactIssuer,
                    "gpu_physical_facts",
                ),
            )
            if operating:
                check(
                    not any(
                        state.get(k)
                        for k in ("gpu_deadline_facts", "gpu_fence_facts", "gpu_physical_facts")
                    )
                )
                slots = (
                    (
                        "gpu_operational_fact_issuer",
                        OriginalGPUOperationalReleaseFactIssuer,
                        "gpu_operational_facts",
                    ),
                )
            sources = []
            for slot, cls, rows in slots:
                producer = getattr(authority, slot)
                check(
                    type(producer) is cls
                    and producer.node is issuer.node
                    and producer.issuer is issuer
                )
                check(state.get(rows))
                sources.append(producer)
            devices = issuer.node.handler.native.gpu_spec.devices
            check(type(owner.gpu_claims) is dict and owner.gpu_claims is owner.gpu_claims_pin)
            if old is not None:
                issuer.claim_release_thread = threading.get_ident()
            try:
                issuer._claimed()

                def current():
                    bound()
                    issuer._claimed()
                    for producer in sources:
                        producer._binding()
                    # Physical retains ALL census; operating retains original
                    # positive member/anchor end + device grant generation.
                    sources[-1]._native()

                query, receipt = central_receipt(current=current, with_request=True)
                check(
                    receipt["allocation"] == state["gpu_allocation_close"]["snapshot"]["allocation"]
                )
                value = dict(
                    profile=profile,
                    target_sha256=target.sha256,
                    creator_sha256=owner.creator_identity.sha256,
                    close_sha256=digest(state["gpu_allocation_close"]),
                    facts_sha256=digest([state[key][-1] for _, _, key in slots]),
                    query=query,
                    receipt=receipt,
                )
                if old is None:
                    authority.journal.append(
                        "GPUClaimReleaseIntent",
                        contract.record_id(
                            authority.journal.binding, "GPUClaimReleaseIntent", value
                        ),
                        value,
                    )
                    old = value
                else:
                    # A new nonce/time is expected. Immutable target, closed raw,
                    # local facts and central settlement chain MUST stay identical.
                    check(
                        all(
                            old[k] == value[k]
                            for k in (
                                "target_sha256",
                                "creator_sha256",
                                "close_sha256",
                                "facts_sha256",
                            )
                        )
                    )
                    check(
                        {
                            k: v
                            for k, v in old["receipt"]["snapshot"].items()
                            if k != "database_snapshot_at"
                        }
                        == {
                            k: v
                            for k, v in receipt["snapshot"].items()
                            if k != "database_snapshot_at"
                        }
                    )
                    check(old["receipt"]["allocation"] == receipt["allocation"])
                current()  # After durable intent, immediately BEFORE index CAS.
                fresh = central_receipt(current=current)
                check(
                    {k: v for k, v in receipt["snapshot"].items() if k != "database_snapshot_at"}
                    == {k: v for k, v in fresh["snapshot"].items() if k != "database_snapshot_at"}
                )
                check(fresh["allocation"] == receipt["allocation"])
                # Fresh original proof, not index absence, authorizes interrupted
                # batch repair. Validate ALL devices before touching ANY entry.
                _cas_remove(owner.gpu_claims, devices, issuer.claim)
                result = dict(profile=profile, intent_sha256=digest(old))
                authority.journal.append(
                    "GPUClaimReleaseResult",
                    contract.record_id(authority.journal.binding, "GPUClaimReleaseResult", result),
                    result,
                )
                return _result(issuer, old)
            finally:
                issuer.claim_release_thread = None
    except Exception:
        raise GPUAllocationError() from None


def _result(issuer, intent):
    from gpu_platform_agent.runtime_native_fd_custody import publisher_for

    publication = publisher_for(issuer)
    if publication is not None:
        publication[0].retire(publication[1], issuer.node)
    return dict(
        profile=intent["profile"],
        target_sha256=issuer.target.sha256,
        settlement_id=intent["query"]["settlement_id"],
        intent_sha256=digest(intent),
        claim_release_recorded=True,
        native_invoked=False,
        release_verified=False,
        **CEILING,
    )


def _cas_remove(claims, devices, original):
    """Only after original intent/current/native/central checks under metadata.

    Missing entries support interrupted batch repair, not a native verdict.
    Validate the entire set before deleting any original entry.
    """
    check(type(claims) is dict)
    check(all(g not in claims or claims[g] == original for g in devices))
    for g in devices:
        if g in claims:
            del claims[g]
