"""Original manager's before-Task.Create lifetime, not an allocation issuer.

The native interceptor calls this BEFORE the upstream container map mutex. The
manager retains its existing listener/node. Never hold a thread-owned creation
lease while waiting for BinaryName on another worker: capture/recheck under the
same original lease, retain the origin pidfd through Create, and let the existing
first authorizer/factory acquire that lease on their own thread.
"""

from contextlib import ExitStack, contextmanager

from gpu_platform_agent.runtime_cri_origin import ManagedShimEndpoint
from gpu_platform_agent.runtime_cri_peer import CRIFirstCreateAuthorizer


class CRIPreCreateError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIPreCreateRejected")


@contextmanager
def precreate_scope(
    endpoint,
    caller_executable_sha256,
    argv_prefix,
    *,
    target,
    handoff,
    factory,
    group_origin=None,
    input_plan=None,
):
    """Yield the same first authorizer for the existing CRIOwner before Create.

    Endpoint and ALL inputs are original manager handoffs, never client routing
    fields. The caller installs this authorizer on its retained listener before
    delegating the original native Create, drains that call before exiting, and
    retains the resulting node/authorizer for later calls. No bind, launch, new
    provider/key/journal, bootstrap replacement or release occurs here.

    A successful native return without the original authenticated factory is
    rejected. Failure closes admission handles ONLY; a partially created node,
    its bootstrap/journal/Unknown and accounting remain manager-owned for the
    existing recovery path. This is not timeout cancellation or GPU return.
    """
    first = None
    try:
        if type(endpoint) is not ManagedShimEndpoint or type(factory) is not dict:
            raise CRIPreCreateError()
        lease = factory["creation_lease"]
        with ExitStack() as held:
            with lease(target):
                scope = (
                    endpoint.scope()
                    if group_origin is None
                    else endpoint.member_scope(group_origin)
                )
                origin = held.enter_context(scope)
                first = CRIFirstCreateAuthorizer(
                    origin,
                    caller_executable_sha256,
                    argv_prefix,
                    target=target,
                    handoff=handoff,
                    factory=factory,
                    input_plan=input_plan,
                )
                origin.current()
            # Intentionally OUTSIDE the lease: native Create/BinaryName and the
            # same CRIOwner's worker must be able to acquire it, not a new lock.
            yield first
            with lease(target):
                first._current()
                origin.current()
                if not first.started or first.bound is None or first.node is None:
                    raise CRIPreCreateError()
                if first.node.handler.original_shim != origin.identity:
                    raise CRIPreCreateError()
        # Original origin is now closed; later calls use the retained bound
        # authorizer's own original pidfd/journal, never another Connect.
    except Exception:
        if first is not None:
            first.close()
        raise CRIPreCreateError() from None
