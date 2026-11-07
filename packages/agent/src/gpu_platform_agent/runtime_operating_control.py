"""Prospective v4 control only; existing native/central producers own authority.

No Create/Start/device allow, physical backend, provider, listener or retry.
An authenticated request still requires the same original Node and fresh rights.
"""

from gpu_platform_evidence import canonical

PROFILE = "gpu-platform-original-operating-control/v1"
EXECUTION_PROFILE = "gpu-platform-original-gpu-host-execution/v4"
OPERATIONS = frozenset(
    {
        "observation-reference",
        "allocation-flush",
        "release-operational-flush",
        "state",
        "allocation-observe",
        "terminate",
        "delete",
        "device-deny",
        "deadline-helper",
        "deadline-stop-anchor",
        "deadline-stop-timer",
        "deadline-stop-helper",
        "allocation-close-operational",
        "release-operational",
        "release-operational-recover",
        "release-operational-review",
        "claim-release",
    }
)


def check(value):
    if not value:
        raise ValueError("OriginalOperatingControlRejected")


def execution_policy(execution):
    check(execution.get("bound_profile", execution.get("profile")) == EXECUTION_PROFILE)
    check(
        not any(
            name in execution
            for name in (
                "observation_control",
                "target_driver_observation",
                "gsp_origin_observation",
                "rm_history_observation",
                "gsp_observer",
                "driver",
                "release_sources",
            )
        )
    )


def opt_in(execution):
    if "operating_control" not in execution:
        return False
    execution_policy(execution)
    from gpu_platform_agent.runtime_observation_lifetime import inputs

    inputs(execution["operating_control"], operating=True)
    return True


def request(value):
    import json

    from gpu_platform_agent.runtime_control_transport import REQUEST_LIMIT, request_valid

    value = json.loads(canonical(value))
    request_valid(value)
    check(value["operation"] in OPERATIONS and len(canonical(value)) <= REQUEST_LIMIT)
    return value


def permission_operation(operation):
    from gpu_platform_evidence.runtime_permissions import OPERATIONS as NATIVE

    check(operation in OPERATIONS)
    # Metadata/producer calls have their own original issuer checks. The central
    # permission API describes native operations only; do not widen that API.
    return operation if operation in NATIVE else "state"
