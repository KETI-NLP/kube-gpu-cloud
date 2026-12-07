"""Sign the fixed reader's result. Only this network-isolated container mounts the key."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, "/app")
from incident_device_epoch import sign, verify

scope = json.loads(os.environ["SCOPE"])
raw = json.loads(Path("/sample/result.json").read_bytes())
if raw["witness_pod_uid"] != os.environ["POD_UID"]:
    raise ValueError("WitnessChanged")
envelope = sign(scope, raw, Path("/source/private.key").read_bytes())
verify(envelope, scope)
encoded = json.dumps(envelope, separators=(",", ":")).encode()
if len(encoded) >= 4096:
    raise ValueError("TerminationMessageTooLarge")
Path("/dev/termination-log").write_bytes(encoded)
