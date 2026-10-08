"""Read-only same-owner CRI queries, no discovery or alternate state authority."""

import re
import time

import grpc
from gpu_platform_evidence.runtime_cri_queries import (
    ALL_METHODS,
    QueryScope,
    closed,
    metric_definitions,
    result,
)
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, message

from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution, _bytes, _pin
from gpu_platform_agent.runtime_kubelet_outcome import KubeletRequestError, query_request
from gpu_platform_agent.scoped_runc import opened


def query(execution, method, raw):
    if type(execution) is not OriginalGPUHostExecution or method not in ALL_METHODS:
        raise ValueError("RuntimeCRIQueryRejected")
    # Same stage/current/resource lock. This is ACTIVE-original read routing;
    # revoked/failed whole-owner Owned stop/recovery is a separate existing path.
    with execution.lock:
        execution._local()
        rpc = execution.value["rpc"]
        scope = QueryScope(
            _bytes(rpc["sandbox_request_base64"], MAX_WIRE),
            _bytes(rpc["create_template_base64"], MAX_WIRE),
            execution.value["sandbox"]["reference"],
            None if execution.sandbox_target is None else execution.sandbox_target.container_id,
            execution.created_id,
        )
        aliases = ()
        if method.startswith("/runtime.v1.ImageService/"):
            name = method.rsplit("/", 1)[1]
            try:
                request = closed(raw, name + "Request")
            except Exception:
                raise KubeletRequestError() from None
            image = request.image if name == "ImageStatus" else request.filter.image
            _, create = scope.original()
            if image.image and image.image not in {scope.sandbox_image, create.config.image.image}:
                plain = message("ImageStatusRequest")().image
                plain.image = image.image
                if (
                    re.fullmatch(r"(?:sha256:)?[0-9a-f]{1,64}", image.image) is None
                    or image != plain
                ):
                    raise KubeletRequestError()
                from gpu_platform_agent.runtime_kubelet_domains import snapshot

                aliases = snapshot(execution, image_service=True)[0].image_aliases
        plan = query_request(scope, method, raw, image_aliases=aliases)
        parent = _pin(rpc["parent_pin"])
        socket_pin = execution.rpc_socket
        if socket_pin is None:
            raise ValueError("RuntimeCRIQueryRejected")

        def current():
            execution.current()
            with opened(rpc["path"].rsplit("/", 1)[0], directory=True) as fd:
                parent.matches(fd)
                socket_pin.matches(fd, rpc["path"].rsplit("/", 1)[1])

        current()
        replies = []
        descriptor_raw = None
        deadline = (
            time.monotonic() + rpc["timeout"] if method.endswith("/ListPodSandboxMetrics") else None
        )

        def timeout():
            remaining = rpc["timeout"] if deadline is None else deadline - time.monotonic()
            if remaining <= 0:
                raise ValueError("RuntimeCRIQueryRejected")
            return remaining

        if plan.requests:
            with grpc.insecure_channel(
                "unix:" + rpc["path"],
                options=[
                    ("grpc.enable_retries", 0),
                    ("grpc.enable_http_proxy", 0),
                    ("grpc.max_send_message_length", MAX_WIRE),
                    ("grpc.max_receive_message_length", MAX_WIRE),
                ],
            ) as channel:
                call = channel.unary_unary(method)
                if method.endswith("/ListPodSandboxMetrics"):
                    current()
                    descriptor_raw = channel.unary_unary(
                        "/runtime.v1.RuntimeService/ListMetricDescriptors"
                    )(b"", timeout=timeout(), wait_for_ready=False)
                    current()
                for request in plan.requests:
                    current()
                    replies.append(call(request, timeout=timeout(), wait_for_ready=False))
                    current()
        response = result(plan, tuple(replies))
        if descriptor_raw is not None:
            metric_definitions(response, descriptor_raw)
        current()
        return response  # Fresh every time, never cached native status/absence.
