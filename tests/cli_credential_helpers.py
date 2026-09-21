import hashlib
import json
import sys
from pathlib import Path

from gpu_platform_cli.credentials import CONTEXT_VERSION

HELPER_SOURCE = r"""#!{python}
import json
import os
import sys

token_file, state_file, fail_file = sys.argv[1:]
request = json.load(sys.stdin)
state = {{"acquire": 0, "refresh": 0, "logout": 0}}
try:
    with open(state_file) as stream:
        state.update(json.load(stream))
except FileNotFoundError:
    pass
operation = request["operation"]
state[operation] += 1
temporary = state_file + ".tmp"
with open(temporary, "w") as stream:
    json.dump(state, stream)
    stream.flush()
    os.fsync(stream.fileno())
os.replace(temporary, state_file)
if os.path.exists(fail_file):
    print("provider detail must remain redacted", file=sys.stderr)
    raise SystemExit(23)
if operation == "logout":
    print(json.dumps({{"contract": request["contract"], "logged_out": True}}))
else:
    with open(token_file) as stream:
        token = stream.read().strip()
    print(json.dumps({{
        "contract": request["contract"],
        "access_token": token,
        "session_id": request.get("session_id") or request["context_id"] + "-session",
    }}))
"""


def credential_context(tmp_path: Path, token: str, *, name="alice"):
    directory = tmp_path / name
    directory.mkdir(mode=0o700)
    token_file = directory / "provider.token"
    token_file.write_text(token)
    token_file.chmod(0o600)
    helper = directory / "helper"
    helper.write_text(HELPER_SOURCE.format(python=sys.executable))
    helper.chmod(0o700)
    state = directory / "state.json"
    failure = directory / "fail"
    cache = directory / "cache.json"
    config = directory / "context.json"
    config.write_text(
        json.dumps(
            {
                "contract": CONTEXT_VERSION,
                "context_id": name,
                "issuer": "https://identity.example.test/realm/gpu",
                "audience": "gpu-platform-api",
                "helper": {
                    "executable": str(helper),
                    "arguments": [str(token_file), str(state), str(failure)],
                    "sha256": hashlib.sha256(helper.read_bytes()).hexdigest(),
                },
                "cache_file": str(cache),
                "refresh_before_seconds": 60,
                "helper_timeout_seconds": 5,
            }
        )
    )
    config.chmod(0o600)
    return {
        "config": config,
        "cache": cache,
        "token": token_file,
        "helper": helper,
        "state": state,
        "failure": failure,
    }
