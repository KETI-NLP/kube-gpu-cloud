"""Product request IO10/response60 on real TEST Go/factory, NOT GPU authority."""

import hashlib
import importlib
import json
import sys
import time
from pathlib import Path

import pytest
import test_runtime_cri_control as control
import test_runtime_daemon_supply as supply
from gpu_platform_agent import runtime_cri_transport as product

target = supply.target
elf = supply.elf
native_setup = supply.native_setup
native_os = supply.native_os
head = supply.head
handler_setup = supply.handler_setup
gpu_setup = supply.gpu_setup
image_native = supply.image_native
inputs = supply.inputs
incoming = supply.incoming
genesis = supply.genesis
planned = supply.planned
oracle = supply.oracle
original_go_manager = supply.original_go_manager

CLIENT = r"""
import hashlib,json,os,time
from pathlib import Path
from gpu_platform_agent import runtime_cri_transport as product
record = Path(sys.argv[1])
out = str(record) + '.product-outcome'
module_path = Path(product.__file__)
assert hashlib.sha256(module_path.read_bytes()).hexdigest() == EXPECTED
assert product.IO_SECONDS == 10
assert product.RESPONSE_SECONDS == 60
null = os.open('/dev/null', os.O_RDWR|os.O_CLOEXEC)
started = time.monotonic()
classes = []
try:
 result = product.client_from_receipt(str(record)).invoke(sys.argv[2:], stdio=(null,)*3)
 outcome = 'unexpected-fixture-authority-success'
except product.CRITransportError as error:
 outcome = 'unavailable'
 seen = set()
 while error is not None and id(error) not in seen:
  seen.add(id(error));classes.append(type(error).__name__);error = error.__context__
finally:
 os.close(null)
value = {'outcome':outcome,'classes':classes,'elapsed_seconds':time.monotonic()-started,
 'product_module_path':str(module_path),'product_module_sha256':EXPECTED,'IO_SECONDS':product.IO_SECONDS,
 'RESPONSE_SECONDS':product.RESPONSE_SECONDS,
 'actual_allocation_GPU_fence_or_settlement':False}
with os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as stream:
 json.dump(value,stream)
"""


def product_client_code():
    # Explicit TEST dependency paths for -I; no editable .pth evaluation,
    # fallback implementation or claim of installation/code provenance.
    # In wheel-only verification these package paths resolve to that prefix.
    paths = []
    for name in ("gpu_platform_agent", "gpu_platform_evidence", "gpu_platform_contracts"):
        path = str(Path(importlib.import_module(name).__file__).parent.parent)
        if path not in paths:
            paths.append(path)
    paths += [p for p in sys.path if "site-packages" in p and p not in paths]
    expected = hashlib.sha256(Path(product.__file__).read_bytes()).hexdigest()
    return (
        "import sys\nsys.path[:0] = "
        + repr(paths)
        + "\n"
        + CLIENT.replace("EXPECTED", repr(expected))
    )


def observation(receipt):
    path = Path(str(receipt) + ".product-outcome")
    # Observe the fixed product response wait plus child startup. This TEST cap
    # cannot alter connect/send, server/native deadlines or any runtime grant.
    until = time.monotonic() + product.RESPONSE_SECONDS + 5
    while True:
        try:
            return json.loads(path.read_bytes())
        except (FileNotFoundError, json.JSONDecodeError):
            assert time.monotonic() < until, "TEST product caller has not ended"
            time.sleep(0.005)


@pytest.mark.parametrize("delay", [0, 5.2])
def test_same_source_full_factory_uses_product_IO10_not_TEST_raw_socket60(
    planned, monkeypatch, delay, record_testsuite_property
):
    assert product.IO_SECONDS == 10
    assert product.RESPONSE_SECONDS == 60
    monkeypatch.setattr(control, "CLIENT", product_client_code())
    original = control.dispatch
    observations = []

    def dispatch(genesis, receipt):
        original(genesis, receipt)  # Same TEST Go parent, exact argv and kernel peer.
        value = observation(receipt)
        observations.append(value)
        assert value["outcome"] == "unavailable"
        assert "TimeoutError" not in value["classes"], value
        assert (
            value["product_module_sha256"]
            == hashlib.sha256(Path(product.__file__).read_bytes()).hexdigest()
        )
        assert value["IO_SECONDS"] == 10
        assert value["RESPONSE_SECONDS"] == 60
        assert not value["actual_allocation_GPU_fence_or_settlement"]

    monkeypatch.setattr(control, "dispatch", dispatch)
    # Preserve original source/record/inode/Finish, post-mount factory/node,
    # rejected==1 and unchanged sequence0 assertions. No early-failure success.
    supply.test_actual_local_source_publishes_same_owner_and_post_mount_first_factory(
        planned, delay
    )
    assert len(observations) == 1
    value = observations[0]
    record_testsuite_property(f"product_client_{delay}_seconds", value["elapsed_seconds"])
    record_testsuite_property(f"product_client_{delay}_classes", json.dumps(value["classes"]))
    record_testsuite_property("product_client_IO_SECONDS", 10)
    record_testsuite_property("product_client_RESPONSE_SECONDS", 60)
    record_testsuite_property("actual_allocation_GPU_fence_or_settlement", False)
