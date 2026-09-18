"""Only the two read-only PodResources RPCs used by device observation, over a Unix socket."""

import re

import grpc
from gpu_platform_evidence.node_observation import require
from gpu_platform_evidence.podresources import MAX_WIRE, assignments, encode, inventory


class PodResources:
    def __init__(self, socket_path, *, timeout=3):
        require(
            isinstance(socket_path, str)
            and re.fullmatch(r"/[a-zA-Z0-9/_.-]+", socket_path) is not None
        )
        require(
            ".." not in socket_path.split("/")
            and "//" not in socket_path
            and len(socket_path.encode()) < 104
        )
        require(type(timeout) in {int, float} and 0 < timeout <= 5)
        self.timeout = timeout
        self.channel = grpc.insecure_channel(
            "unix:" + socket_path,
            options=[
                ("grpc.max_receive_message_length", MAX_WIRE),
                ("grpc.max_send_message_length", 1024),
                ("grpc.enable_retries", 0),
                ("grpc.enable_http_proxy", 0),
            ],
        )

    def close(self):
        self.channel.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def snapshot(self):
        result = {}
        for method, name, decoder in [
            ("List", "list", assignments),
            ("GetAllocatableResources", "allocatable", inventory),
        ]:
            call = self.channel.unary_unary("/v1.PodResourcesLister/" + method)
            try:
                wire = call(b"", timeout=self.timeout, wait_for_ready=False)
            except grpc.RpcError:
                raise OSError("PodResources read unavailable") from None
            encoded = encode(wire)
            decoder(encoded)
            result[name] = encoded
        return result
