"""Real loopback API and separate CLI processes. Engine is explicitly synthetic."""

import json
import socket
import subprocess
import sys
import threading
import time

import uvicorn
from gpu_platform.transport.api import create_app
from gpu_platform_client.client import Client
from test_serving_groups import prepared_group, worker
from test_serving_invocations import Engine


def test_completion_python_client_cli_and_response_replay(h, tmp_path):
    row, binding, _ = prepared_group(h)
    w, _ = worker(h, binding)
    assert w.once()
    engine = Engine()
    app = create_app(
        h.service, h.db.run, "invocation-cli-cursor-key-over-32-bytes", completion_backend=engine
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    token, spec = tmp_path / "token", tmp_path / "prompt.json"
    token.write_text(h.token)
    token.chmod(0o600)
    spec.write_text(json.dumps({"prompt": "private CLI input"}))

    def cli(*args):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(token),
                "serving",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)

    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.02)
        assert server.started
        value = cli("complete", row["id"], str(spec), "--key", "cli-once")
        assert value["state"] == "Succeeded"
        assert cli("complete", row["id"], str(spec), "--key", "cli-once") == value
        assert cli("invocation", row["id"], value["id"]) == value
        with Client(url, h.token) as client:
            assert client.serving_invocation(row["id"], value["id"]) == value
            assert (
                client.complete_serving(row["id"], {"prompt": "private CLI input"}, "cli-once")
                == value
            )
            state = client.serving_invocation_disposition(row["id"], value["id"])
            assert state["output_deliverable"]
            withdrawn = client.withdraw_serving_invocation(row["id"], value["id"])
            assert withdrawn["withdrawn_at"] and withdrawn["output_retained"]
            assert cli("withdraw-invocation", row["id"], value["id"]) == withdrawn
            erased = cli("erase-invocation-output", row["id"], value["id"])
            assert erased["response_erased_at"] and not erased["output_retained"]
            assert client.erase_serving_invocation_output(row["id"], value["id"]) == erased
            assert cli("invocation-disposition", row["id"], value["id"]) == erased
            assert cli("invocation", row["id"], value["id"])["response"] is None
            assert cli("complete", row["id"], str(spec), "--key", "cli-once")["response"] is None
        assert len(engine.calls) == 1
    finally:
        server.should_exit = True
        thread.join(5)
        sock.close()
        assert not thread.is_alive()
