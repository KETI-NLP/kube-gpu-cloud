"""Closed CRI refusal meanings; never outcomes/permissions/return authority.

Only pure original request validation, retained failed/retiring stage and an
already validated central Owned denial have specific refusals. Unknown native,
current or transport errors stay unavailable. No retry, journal or new grants.
"""

from gpu_platform_evidence.runtime_cri_queries import closed, prepare, wire
from gpu_platform_evidence.runtime_cri_wire import (
    MAX_WIRE,
    bind_create_template,
    incoming_request,
    message,
)

from gpu_platform_agent.runtime_gpu_host_execution import _bytes, _rpc_policy


class KubeletIngressError(ValueError):
    outcome = 1

    def __init__(self):
        super().__init__(
            {
                1: "RuntimeKubeletOutcomeUnavailable",
                2: "RuntimeKubeletRequestRejected",
                3: "RuntimeKubeletOriginalPreconditionRequired",
                4: "RuntimeKubeletOwnedPermissionDenied",
            }[self.outcome]
        )


class KubeletRequestError(KubeletIngressError):
    outcome = 2


class KubeletPreconditionError(KubeletIngressError):
    outcome = 3


class KubeletOwnedPermissionDenied(KubeletIngressError):
    outcome = 4


REFUSALS = (KubeletRequestError, KubeletPreconditionError, KubeletOwnedPermissionDenied)


def creation_request(frame, method, raw, confirmed):
    """Full approved fields before IO; return only an order-normalized copy.

    The existing confirmed tuple keeps the FIRST raw bytes and reply. Never
    reconstruct it or infer effects from an equivalent protobuf encoding.
    """
    frame._local()
    if frame.failed or frame.retiring:
        raise KubeletPreconditionError()
    name = method.rsplit("/", 1)[1]
    try:
        canonical = incoming_request(raw, name + "Request")
    except Exception:
        raise KubeletRequestError() from None
    if confirmed is not None:
        # The pinned tuple retains FIRST received bytes, not a rewritten history.
        expected = incoming_request(confirmed[0], name + "Request")
    else:
        stages = {
            "RunPodSandbox": "prepared",
            "CreateContainer": "sandbox",
            "StartContainer": "created",
        }
        if frame.stage != stages[name]:
            raise KubeletPreconditionError()
        rpc = frame.value["rpc"]
        sandbox = frame.sandbox_wire()
        if name == "RunPodSandbox":
            if frame.deferred_run():
                try:
                    frame.check_deferred_run(canonical)
                except Exception:
                    raise KubeletRequestError() from None
                return canonical
            expected = sandbox
        elif name == "CreateContainer":
            assert frame.sandbox_target is not None  # Original invariant, not caller wire.
            if frame.deferred_create():
                try:
                    frame.check_deferred_create(canonical)
                except Exception:
                    raise KubeletRequestError() from None
                return canonical  # Program/current Pod approval still precedes native IO.
            expected = bind_create_template(
                _bytes(rpc["create_template_base64"], MAX_WIRE),
                sandbox_id=frame.sandbox_target.container_id,
                **_rpc_policy(frame.target, sandbox),
            )
        else:
            expected = wire(message("StartContainerRequest")(container_id=frame.created_id))
    try:
        canonical = incoming_request(raw, name + "Request")
    except Exception:
        raise KubeletRequestError() from None
    if canonical != expected:
        raise KubeletRequestError()
    return canonical


def query_request(scope, method, raw, *, image_aliases=()):
    scope.original()  # Bad original metadata is unavailable, never a caller fault.
    try:
        return prepare(scope, method, raw, image_aliases=image_aliases)
    except Exception:
        raise KubeletRequestError() from None


def cleanup_request(scope, method, raw):
    scope.original()
    name = method.rsplit("/", 1)[1]
    assert name in {"StopContainer", "RemoveContainer", "StopPodSandbox", "RemovePodSandbox"}
    try:
        query = closed(raw, name + "Request")
        pod = name.endswith("PodSandbox")
        own = scope.sandbox_id if pod else scope.container_id
        identifier = query.pod_sandbox_id if pod else query.container_id
        if not own or identifier != own:
            raise KubeletRequestError()
        if name == "StopContainer":
            if not 0 <= query.timeout <= 60:
                raise KubeletRequestError()
            operations = ("terminate", "kill") if query.timeout else ("kill",)
        else:
            operations = ("kill", "delete") if name.startswith("Remove") else ("terminate", "kill")
        return operations, (wire(query),)
    except Exception:
        raise KubeletRequestError() from None


def owned_review(snapshot):
    """Only the existing strict current response; absence/type errors are not denial."""
    bits = tuple(snapshot[k] for k in ("permission_current", "ownership_current"))
    if any(type(v) is not bool for v in bits):
        raise KubeletIngressError()
    if not all(bits):
        raise KubeletOwnedPermissionDenied()
