"""Bounded two-rank GPU validation, not platform authority. Import needs no PyTorch.

Rank0 serves HTTPS only; same-group HTTP peers use a separate internal port.
No allocator, observer, fence, release producer or accountant is provided.
"""

import json
import os
import ssl
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_BODY = 4096
PORT = 8080
PEER_PORT = 8081


def request_body(raw):
    if type(raw) is not bytes or len(raw) > MAX_BODY:
        raise ValueError("BoundedRequestRequired")
    value = json.loads(raw)
    if (
        type(value) is not dict
        or not {"prompt", "max_tokens"} <= value.keys()
        or value.keys() - {"prompt", "max_tokens", "stream", "model"}
        or type(value["prompt"]) is not str
        or len(value["prompt"]) > 1024
        or type(value["max_tokens"]) is not int
        or not 1 <= value["max_tokens"] <= 32
        or value.get("stream", False) is not False
    ):
        raise ValueError("BoundedCompletionRequired")
    return value


def completion(value, parts):
    if len(parts) != 2 or any(type(v) is not float or not 0 <= v <= 100 for v in parts):
        raise ValueError("TwoFiniteRankPartialsRequired")
    return {
        "id": "pilot-two-rank",
        "object": "text_completion",
        "model": "pilot-sharded-linear",
        "choices": [
            {"index": 0, "text": f"two-rank-gpu-result={sum(parts):.1f}", "finish_reason": "stop"}
        ],
        "usage": {
            "prompt_tokens": max(1, len(value["prompt"].split())),
            "completion_tokens": 1,
            "total_tokens": max(1, len(value["prompt"].split())) + 1,
        },
    }


def gpu_partial(rank):
    import torch

    torch.cuda.set_device(0)
    # Each real process owns a nonzero CUDA context and executes a GPU kernel.
    features = torch.tensor([1.0 + rank, 2.0 + rank], device="cuda")
    weights = torch.tensor([0.5, 1.5], device="cuda")
    result = float(torch.dot(features, weights).item())
    torch.cuda.synchronize()
    if result != (3.5 if rank == 0 else 5.5):
        raise ValueError("GPUResultMismatch")
    return result


def post(address, path, value, *, port=PORT):
    # This is the user workload's peer protocol, not a platform/control client.
    request = urllib.request.Request(
        "http://" + address + ":" + str(port) + path,
        data=json.dumps(value, separators=(",", ":")).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
        request, timeout=3
    ) as response:
        raw = response.read(MAX_BODY + 1)
        if len(raw) > MAX_BODY:
            raise ValueError("BoundedPeerReplyRequired")
        return json.loads(raw)


def leader_tls(environ):
    names = ("CERT", "KEY", "CA", "SERVER_NAME")
    values = [environ.get("GPU_PLATFORM_TLS_" + name) for name in names]
    if any(type(v) is not str or not v.strip() for v in values):
        raise ValueError("CompleteLeaderTLSRequired")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(values[0], values[1])
    context.load_verify_locations(cafile=values[2])
    return context


class TLSServer(ThreadingHTTPServer):
    def __init__(self, address, handler, context):
        self.context = context
        super().__init__(address, handler)

    def get_request(self):
        client, address = super().get_request()
        client.settimeout(3)
        try:
            return self.context.wrap_socket(client, server_side=True), address
        except BaseException:
            client.close()
            raise


def servers(rank, *, address="0.0.0.0", port=PORT, peer_port=PEER_PORT, environ=None):
    if rank not in (0, 1):
        raise ValueError("TwoRanksRequired")
    context = leader_tls(os.environ if environ is None else environ) if rank == 0 else None
    worker = None
    mutex = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(3)
            super().setup()

        def log_message(self, *_):
            pass  # Never print caller prompts/headers or pretend they are usage.

        def reply(self, status, value):
            raw = json.dumps(value, separators=(",", ":")).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.server is peer_server or self.path not in ("/", "/health/ready"):
                self.reply(404, {"error": "unsupported"})
                return
            with mutex:
                ready = rank == 1 or worker is not None
            self.reply(200 if ready else 503, {"ready": ready, "rank": rank})

        def do_POST(self):
            nonlocal worker
            try:
                count = int(self.headers.get("Content-Length", "-1"))
                if not 0 <= count <= MAX_BODY:
                    raise ValueError("BoundedRequestRequired")
                raw = self.rfile.read(count)
                if (
                    self.server is peer_server
                    and self.path == "/register"
                    and json.loads(raw) == {"rank": 1}
                ):
                    with mutex:
                        worker = self.client_address[0]
                    self.reply(200, {"registered": True})
                elif self.path == "/partial" and rank == 1 and json.loads(raw) == {}:
                    self.reply(200, {"partial": gpu_partial(rank)})
                elif self.path == "/v1/completions" and rank == 0 and self.server is server:
                    value = request_body(raw)
                    with mutex:
                        peer = worker
                    if peer is None:
                        raise ValueError("PeerNotReady")
                    remote = post(peer, "/partial", {})
                    if set(remote) != {"partial"}:
                        raise ValueError("PeerReplyRejected")
                    self.reply(200, completion(value, [gpu_partial(rank), remote["partial"]]))
                else:
                    self.reply(404, {"error": "unsupported"})
            except (ValueError, OSError):
                self.reply(503, {"error": "inference_unavailable"})

    peer_server = None
    server = (
        TLSServer((address, port), Handler, context)
        if rank == 0
        else ThreadingHTTPServer((address, port), Handler)
    )
    try:
        if rank == 0:
            peer_server = ThreadingHTTPServer((address, peer_port), Handler)
    except BaseException:
        server.server_close()
        raise
    return server, peer_server


def register_worker(address, stopped):
    # The leader can start after the worker while its device claim is being prepared.
    while not stopped.is_set():
        try:
            if post(address, "/register", {"rank": 1}, port=PEER_PORT) == {"registered": True}:
                return
        except OSError:
            pass
        stopped.wait(0.5)


def main():
    rank = int(os.environ["LWS_WORKER_INDEX"])
    if rank not in (0, 1):
        raise ValueError("TwoRanksRequired")
    if rank == 0:
        leader_tls(os.environ)
    # No listening socket before real CUDA startup succeeds.
    gpu_partial(rank)
    server, peer_server = servers(rank)
    if peer_server:
        threading.Thread(target=peer_server.serve_forever, daemon=True).start()
    stopped = threading.Event()
    if rank == 1:
        threading.Thread(
            target=register_worker, args=(os.environ["LWS_LEADER_ADDRESS"], stopped), daemon=True
        ).start()
    try:
        server.serve_forever(poll_interval=0.2)
    finally:
        stopped.set()
        server.server_close()
        if peer_server:
            peer_server.shutdown()
            peer_server.server_close()


if __name__ == "__main__":
    main()
