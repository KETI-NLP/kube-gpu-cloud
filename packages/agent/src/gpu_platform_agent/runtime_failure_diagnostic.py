"""Fixed, deny-only diagnostics shared by original runtime processes."""

import json
import os
from typing import Any

from gpu_platform_evidence import canonical

# Fixed public component labels only. No exception text, source line, locals,
# request values, absolute paths or credentials may cross this diagnostic port.
FAILURE_COMPONENTS = {
    "runtime_original_native_frame.py": "frame",
    "<official-original-native-frame>": "frame",
    "<committed-first-driver573>": "first-driver",
    "<committed-driver-probe>": "driver-probe",
    "runtime_first_bootstrap_journal.py": "bootstrap-journal",
    "<committed-bootstrap-journal>": "bootstrap-journal",
    "runtime_member_compile.py": "member-compile",
    "runtime_member_resolution.py": "member-resolution",
    "runtime_member_graph.py": "member-graph",
    "runtime_gpu_host_execution.py": "host-execution",
    "runtime_gpu_host_install.py": "host-install",
    "runtime_gpu_host_runtime.py": "host-runtime",
    "runtime_gpu_host_plan.py": "host-plan",
    "runtime_gpu_host_bootstrap.py": "bootstrap",
    "runtime_gpu_host_environment.py": "host-environment",
    "runtime_cgroup_view.py": "cgroup-view",
    "runtime_kubelet_transition.py": "kubelet-transition",
    "runtime_kubelet_route.py": "kubelet-route",
    "runtime_kubelet_frontend.py": "kubelet-frontend",
    "runtime_observation_lifetime.py": "observation-lifetime",
    "runtime_sandbox_rpc.py": "sandbox-rpc",
    "runtime_host_owned_command.py": "host-input-custody",
    "runtime_gpu_infrastructure.py": "infrastructure",
    "runtime_kubelet_manager.py": "input-lifetime",
    "runtime_kubelet_command.py": "kubelet-command",
    "runtime_kubelet_fd_custody.py": "frontend-fd-custody",
    "runtime_cri_peer.py": "cri-peer",
    "runtime_cri_transport.py": "cri-transport",
    "runtime_kubelet_images.py": "image-child",
    "runtime_permission_reader.py": "permission-reader",
    "runtime_source.py": "source",
    "runtime_native_fd_custody.py": "native-custody",
    "scoped_runc.py": "scoped-runc",
    "nri_s1_install_journal.py": "S1-journal",
}
FAILURE_TYPES = frozenset(
    {
        "AssertionError",
        "ValueError",
        "TypeError",
        "KeyError",
        "PermissionError",
        "RuntimeError",
        "OSError",
        "TimeoutError",
        "CRIPeerError",
        "CRITransportError",
        "OtherError",
    }
)
FAILURE_PROFILE = "gpu-platform-original-operation-failure/v1"


def validate_failure_diagnostic(value):
    """Bounded deny-only metadata; never an effect/cleanup/currentness receipt."""

    def require(condition):
        if not condition:
            raise ValueError("OriginalFailureDiagnosticRejected")

    require(
        type(value) is dict and set(value) == {"profile", "error_type", "locations", "authority"}
    )
    require(
        value["profile"] == FAILURE_PROFILE
        and type(value["error_type"]) is str
        and value["error_type"] in FAILURE_TYPES
    )
    require(
        value["authority"] is False
        and type(value["locations"]) is list
        and len(value["locations"]) <= 12
    )
    for location in value["locations"]:
        require(type(location) is dict and set(location) == {"component", "line"})
        require(location["component"] in FAILURE_COMPONENTS.values())
        require(type(location["line"]) is int and 1 <= location["line"] <= 20000)
    require(len(canonical(value)) <= 4096)
    return json.loads(canonical(value))


def failure_diagnostic(error):
    """Diagnostics must never suppress the original failed reply."""
    try:
        return _failure_diagnostic(error)
    except BaseException:
        return dict(profile=FAILURE_PROFILE, error_type="OtherError", locations=[], authority=False)


def _failure_diagnostic(error):
    """Inspect only trusted code locations, including bounded hidden wrappers.

    Error messages/args/locals and arbitrary filenames are NEVER inspected.
    Contexts often contain the cause hidden by a generic public rejection; only
    their fixed public component IDs and line numbers are retained, at most four
    errors/12 locations. Cycles and unknown code cannot widen this schema.
    """
    kind = type(error).__name__
    value: dict[str, Any] = dict(
        profile=FAILURE_PROFILE,
        error_type=kind if kind in FAILURE_TYPES else "OtherError",
        locations=[],
        authority=False,
    )
    seen = set()
    for _ in range(4):
        if error is None or id(error) in seen:
            break
        seen.add(id(error))
        trace = error.__traceback__
        # Bound traversal as well as output; do not follow unbounded recursion.
        for _frame in range(64):
            if trace is None:
                break
            component = FAILURE_COMPONENTS.get(os.path.basename(trace.tb_frame.f_code.co_filename))
            if component is not None and 1 <= trace.tb_lineno <= 20000:
                value["locations"].append(dict(component=component, line=trace.tb_lineno))
                value["locations"] = value["locations"][-12:]
            trace = trace.tb_next
        error = error.__cause__ if error.__cause__ is not None else error.__context__
    return validate_failure_diagnostic(value)
