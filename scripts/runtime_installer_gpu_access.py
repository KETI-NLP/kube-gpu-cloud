"""Explicit original-holder device view; never allocation or NVML readiness.

An approved CPU installer cannot infer device access from a host bind mount.
This pure plan preserves its security/mount/network policy and asks the existing
NVIDIA runtime for one pinned GPU. The original caller must re-read RuntimeClass
UID/handler before launch; actual ALL/current/source/end/fence gates stay intact.
"""

import copy
import re

from gpu_platform_evidence.node_observation import uuid

PROFILE = "gpu-platform-original-holder-gpu-access/v1"
MARK = "gpu-platform.dev/original-holder-gpu-access"
DEVICE = "gpu-platform.dev/original-holder-gpu-uuid"
CLASS = "gpu-platform.dev/original-holder-runtimeclass-uid"
ENV = {"NVIDIA_VISIBLE_DEVICES", "NVIDIA_DRIVER_CAPABILITIES"}
CAPS = {"SYS_CHROOT", "SYS_PTRACE", "SYS_ADMIN"}
NATIVE_CAPS = CAPS | {
    "CHOWN",
    "DAC_OVERRIDE",
    "FOWNER",
    "FSETID",
    "KILL",
    "SETGID",
    "SETUID",
    "SETPCAP",
    "MKNOD",
    "NET_ADMIN",
    "NET_RAW",
}


def check(value):
    if not value:
        raise ValueError("OriginalHolderGPUAccessRejected")


def selected(pod):
    annotations = pod.get("metadata", {}).get("annotations", {})
    return any(n in annotations for n in (MARK, DEVICE, CLASS))


def runtime_class(row):
    check(type(row) is dict and row.get("apiVersion") == "node.k8s.io/v1")
    check(row.get("kind") == "RuntimeClass" and row.get("handler") == "nvidia")
    meta = row["metadata"]
    check(meta.get("name") == "nvidia" and not meta.get("deletionTimestamp"))
    check(not meta.get("namespace") and not row.get("scheduling") and not row.get("overhead"))
    uuid(meta["uid"])
    return meta["uid"]


def base(pod):
    check(type(pod) is dict and pod.get("apiVersion") == "v1" and pod.get("kind") == "Pod")
    spec = pod["spec"]
    check(spec.get("hostPID") is True and not spec.get("hostNetwork") and not spec.get("hostIPC"))
    check(
        spec.get("automountServiceAccountToken") is False and spec.get("restartPolicy") == "Never"
    )
    check(type(spec.get("nodeName")) is str and bool(spec["nodeName"]))
    check(not any(spec.get(n) for n in ("initContainers", "ephemeralContainers")))
    containers = spec["containers"]
    check(
        type(containers) is list and len(containers) == 1 and containers[0]["name"] == "installer"
    )
    context = containers[0]["securityContext"]
    check(context.get("privileged") is False and context.get("allowPrivilegeEscalation") is False)
    check(context.get("readOnlyRootFilesystem") is True)
    check(context.get("appArmorProfile") == dict(type="Unconfined"))
    check(context.get("seccompProfile") == dict(type="RuntimeDefault"))
    caps = context["capabilities"]
    check(caps["drop"] == ["ALL"] and type(caps["add"]) is list)
    check(all(type(n) is str for n in caps["add"]) and len(set(caps["add"])) == len(caps["add"]))
    check(set(caps["add"]) in (CAPS, NATIVE_CAPS))
    check(
        not any(
            k.startswith("nvidia.com/")
            for field in ("requests", "limits")
            for k in containers[0].get("resources", {}).get(field, {})
        )
    )
    return containers[0]


def readback(pod, row):
    """Request identity only: not proof devices opened or GPU was assigned."""
    container = base(pod)
    check(selected(pod))
    annotations = pod["metadata"]["annotations"]
    check(annotations[MARK] == PROFILE and annotations[CLASS] == runtime_class(row))
    gpu = annotations[DEVICE]
    check(type(gpu) is str and gpu.startswith("GPU-"))
    uuid(gpu[4:])
    check(pod["spec"].get("runtimeClassName") == "nvidia")
    rows = container.get("env", [])
    check(type(rows) is list and len(rows) <= 64)
    names = [v["name"] for v in rows]
    check(all(type(n) is str for n in names) and len(set(names)) == len(names))
    check(all(not n.startswith("NVIDIA_") or n in ENV for n in names))
    values = {v["name"]: v for v in rows if v["name"] in ENV}
    check(
        values
        == {
            "NVIDIA_VISIBLE_DEVICES": dict(name="NVIDIA_VISIBLE_DEVICES", value=gpu),
            "NVIDIA_DRIVER_CAPABILITIES": dict(
                name="NVIDIA_DRIVER_CAPABILITIES", value="compute,utility"
            ),
        }
    )


def native_readback(pod, row):
    """The native-frame parent needs the exact declared 14-cap union.

    Device-view planning may use the original three inspection capabilities,
    but those cannot start the native image/GPU bootstrap. FSETID preserves
    foreign-group set-ID metadata; it is not SETFCAP or allocation authority.
    Never rewrite a live or old Pod, add capabilities, or relax the native mask.
    """
    readback(pod, row)
    check(
        set(pod["spec"]["containers"][0]["securityContext"]["capabilities"]["add"]) == NATIVE_CAPS
    )


def plan(pod, row, gpu_uuid):
    """Trusted operator inputs only; no API IO, credentials or host mutation."""
    check(type(gpu_uuid) is str and re.fullmatch(r"GPU-[0-9a-f-]{36}", gpu_uuid))
    uuid(gpu_uuid[4:])
    result = copy.deepcopy(pod)
    container = base(result)
    uid = runtime_class(row)
    if selected(result):
        readback(result, row)
        check(result["metadata"]["annotations"][DEVICE] == gpu_uuid)
        return result
    check("runtimeClassName" not in result["spec"])
    annotations = result["metadata"].setdefault("annotations", {})
    rows = container.setdefault("env", [])
    check(type(rows) is list and not any(v.get("name") in ENV for v in rows))
    annotations.update({MARK: PROFILE, DEVICE: gpu_uuid, CLASS: uid})
    result["spec"]["runtimeClassName"] = "nvidia"
    rows.extend(
        [
            dict(name="NVIDIA_VISIBLE_DEVICES", value=gpu_uuid),
            dict(name="NVIDIA_DRIVER_CAPABILITIES", value="compute,utility"),
        ]
    )
    readback(result, row)
    return result
