"""3-Minute Zero-GPU Local Sandbox entrypoint for Kube GPU Cloud."""

from __future__ import annotations

import json
import os
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import uvicorn
from gpu_platform.adapters.postgres.bootstrap import create_tokens, seed
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.service import Service
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform.transport.openai_gateway import ModelBackend


class _MockVllmHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {}
        messages = body.get("messages") or []
        prompt = str(messages[-1].get("content", "")) if messages else ""
        reply = {
            "id": f"chatcmpl-demo-{int(time.time())}",
            "object": "chat.completion",
            "model": body.get("model", "demo-llama3-8b"),
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": f"[Kube GPU Cloud Demo vLLM] Echo: {prompt[:200]}",
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": max(4, len(prompt) // 4), "completion_tokens": 16},
        }
        payload = json.dumps(reply).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def _start_mock_vllm(port: int = 8001) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), _MockVllmHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()


def main() -> None:
    dsn = os.environ.get(
        "GPU_PLATFORM_DATABASE_URL",
        "postgresql://postgres:postgres@postgres:5432/gpu_platform",
    )
    port = int(os.environ.get("GPU_PLATFORM_PORT", "8000"))

    for attempt in range(30):
        try:
            migrate(dsn)
            init_platform_extensions(dsn)
            break
        except Exception:
            if attempt == 29:
                raise
            time.sleep(1.0)

    tokens = create_tokens(Path("/tmp/gp-demo-tokens"))
    seed(dsn, tokens, "local")

    db = Database(dsn, max_size=8)
    try:
        _start_mock_vllm(8001)
        service = Service(db.uow)
        app = create_app(
            service,
            lambda fn: fn(),
            os.environ.get("GPU_PLATFORM_CURSOR_SECRET", secrets.token_hex(32)),
            profile="local",
        )
        # Register demo mock vLLM backend so /v1/chat/completions & /v1/batches work immediately.
        app.state.openai_gateway.register(
            ModelBackend(
                model_id="demo-llama3-8b",
                upstream_url="http://127.0.0.1:8001",
                owned_by="demo",
            )
        )
        print("=" * 72, flush=True)
        print(" Kube GPU Cloud v4.0.0 — Zero-GPU Local Sandbox Ready!", flush=True)
        print(f" Web Console (/ui): http://localhost:{port}/ui", flush=True)
        print(f" Public Status:     http://localhost:{port}/status", flush=True)
        print(f" Extensions Docs:   http://localhost:{port}/api/v1/extensions/docs", flush=True)
        print(f" OpenAPI Docs:      http://localhost:{port}/docs", flush=True)
        print(f" Prometheus:        http://localhost:{port}/metrics", flush=True)
        print(f" Demo Operator Key: {tokens['operator']}", flush=True)
        print(f" Demo Member Key:   {tokens['alice']}", flush=True)
        print("=" * 72, flush=True)
        uvicorn.run(app, host="0.0.0.0", port=port, access_log=False)
    finally:
        db.close()


if __name__ == "__main__":
    main()
