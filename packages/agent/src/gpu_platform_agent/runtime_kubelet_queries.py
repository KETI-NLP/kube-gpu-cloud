"""Read-only same-owner CRI queries, no discovery or alternate state authority."""

import grpc
from gpu_platform_evidence.runtime_cri_queries import METHODS, QueryScope, result
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE

from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution, _bytes, _pin
from gpu_platform_agent.runtime_kubelet_outcome import query_request
from gpu_platform_agent.scoped_runc import opened


def query(execution, method, raw):
    if type(execution) is not OriginalGPUHostExecution or method not in METHODS:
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
        plan = query_request(scope, method, raw)
        parent = _pin(rpc["parent_pin"])

        def current():
            execution.current()
            with opened(rpc["path"].rsplit("/", 1)[0], directory=True) as fd:
                parent.matches(fd)
                execution.rpc_socket.matches(fd, rpc["path"].rsplit("/", 1)[1])

        current()
        replies = []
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
                for request in plan.requests:
                    current()
                    replies.append(call(request, timeout=rpc["timeout"], wait_for_ready=False))
                    current()
        response = result(plan, tuple(replies))
        current()
        return response  # Fresh every time, never cached native status/absence.
