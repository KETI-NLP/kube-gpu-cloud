"""Original retained signed member routing; no ID registry, discovery or grant."""

import os

from gpu_platform_evidence.runtime_cri_domains import DomainScope, select
from gpu_platform_evidence.runtime_cri_queries import QueryScope
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE

from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution, _bytes
from gpu_platform_agent.runtime_kubelet_owned import members
from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval


def snapshot(frame, *, image_service=False):
    """Inside the SAME original execution lock. No reply ID or caller adoption.

    Consumed enrollment without its retained node is unresolved, not unissued.
    Existing Owned resolver preserves this distinction before any domain reply.
    """
    if type(frame) is not OriginalGPUHostExecution or frame.pid != os.getpid():
        raise ValueError("RuntimeKubeletDomainUnavailable")
    frame._local()
    original = members(frame)
    sid = None if original[0] is None else original[0][6].native.target.container_id
    cid = None if original[1] is None else original[1][6].native.target.container_id
    if frame.sandbox_target is not None and frame.sandbox_target.container_id != sid:
        raise ValueError("RuntimeKubeletDomainUnavailable")
    if frame.created_id is not None and frame.created_id != cid:
        raise ValueError("RuntimeKubeletDomainUnavailable")
    rpc = frame.value["rpc"]
    queries = QueryScope(
        _bytes(rpc["sandbox_request_base64"], MAX_WIRE),
        _bytes(rpc["create_template_base64"], MAX_WIRE),
        frame.value["sandbox"]["reference"],
        sid,
        cid,
    )
    aliases = []
    if image_service:
        _, create = queries.original()
        references = (queries.sandbox_image, create.config.image.image)
        for image, reference in zip(
            (frame.sandbox_image, frame.application_image), references, strict=True
        ):
            if (
                type(image) is not SandboxImageApproval
                or image.identity() != image._pin
                or image.reference != reference
                or image.architecture != frame.target.binding.nodes[frame.target.rank].architecture
            ):
                raise ValueError("RuntimeKubeletDomainUnavailable")
            # Original immutable verified image identity, NOT request ImageStatus
            # or fresh file/source authority. Missing files do not erase routing.
            aliases.append("sha256:" + image.config_sha256)
    scope = DomainScope(queries, tuple(aliases))
    scope.inspect()
    frame._local()
    return scope, original


def classify(frame, method, raw):
    if type(frame) is not OriginalGPUHostExecution or frame.pid != os.getpid():
        raise ValueError("RuntimeKubeletDomainUnavailable")
    with frame.lock:
        scope, original = snapshot(
            frame, image_service=method.startswith("/runtime.v1.ImageService/")
        )
        result = select(scope, method, raw)
        after, latest = snapshot(
            frame, image_service=method.startswith("/runtime.v1.ImageService/")
        )
        if scope != after or original != latest:
            raise ValueError("RuntimeKubeletDomainUnavailable")
        return result  # No source admission or Owned effect permission is implied.
