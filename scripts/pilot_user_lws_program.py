"""Two-rank GPU inference acceptance workload, not platform authority.

Run inside the operator-approved PyTorch images through the normal user-LWS
path. Rank0 obtains rank1's GPU partial before returning a tiny sharded linear
model result. This is a bounded validation model, not an LLM engine, allocator,
observer, fence, release producer or accountant. Importing needs no PyTorch.
"""

import json
import os
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_BODY = 4096
PORT = 8080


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


def post(address, path, value):
    # This is the user workload's peer protocol, not a platform/control client.
    request = urllib.request.Request(
        "http://" + address + ":8080" + path,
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


def main():
    rank = int(os.environ["LWS_WORKER_INDEX"])
    if rank not in (0, 1):
        raise ValueError("TwoRanksRequired")
    # Startup failure does not emit Ready, forge a GPU result, or restart itself.
    gpu_partial(rank)
    worker = None
    mutex = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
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
                if self.path == "/register" and rank == 0 and json.loads(raw) == {"rank": 1}:
                    with mutex:
                        worker = self.client_address[0]
                    self.reply(200, {"registered": True})
                elif self.path == "/partial" and rank == 1 and json.loads(raw) == {}:
                    self.reply(200, {"partial": gpu_partial(rank)})
                elif self.path == "/v1/completions" and rank == 0:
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

    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    if rank == 1:

        def register():
            for _ in range(40):
                try:
                    if post(os.environ["LWS_LEADER_ADDRESS"], "/register", {"rank": 1}) == {
                        "registered": True
                    }:
                        return
                except OSError:
                    pass
                time.sleep(0.5)

        threading.Thread(target=register, daemon=True).start()
    server.serve_forever(poll_interval=0.2)


if __name__ == "__main__":
    main()
