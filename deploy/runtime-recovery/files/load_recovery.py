"""Resolve only the packaged recovery modules inside the isolated job mount."""

import sys
from importlib.util import spec_from_file_location
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent
REPLACEMENTS = frozenset(
    {
        "gpu_platform_contracts.incident_custody",
        "gpu_platform_evidence.incident_host_only_closure",
        "gpu_platform_evidence.incident_pre_native_closure",
        "gpu_platform_agent.incident_systemd_session",
        "gpu_platform_agent.incident_pre_native",
        "gpu_platform_agent.incident_native_retirement",
        "gpu_platform_agent.incident_s1_write_fence",
        "gpu_platform_agent.incident_host_session_stop",
        "gpu_platform_agent.incident_interrupted_session",
    }
)


class RecoveryModules:
    def find_spec(self, fullname, path=None, target=None):
        if fullname in REPLACEMENTS:
            filename = MODULE_DIR / (fullname.replace(".", "__") + ".py")
            return spec_from_file_location(fullname, filename)
        return None


sys.meta_path.insert(0, RecoveryModules())
