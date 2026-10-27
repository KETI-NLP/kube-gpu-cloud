"""Actual CPU byte measurement; synthetic rank identity/signers, no GPU acceptance."""

import copy
import dataclasses
import struct
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.tensor_measurement import (
    TensorMeasurementObserver,
    TensorMeasurementVerifier,
    challenge_for,
)
from gpu_platform.domain.tensor_measurement import MeasurementPolicy, ModelLayout
from gpu_platform_agent.tensor_hook import LoadedTensorHook
from gpu_platform_evidence import generate
from gpu_platform_evidence.serving_witness import verify as verify_v1
from gpu_platform_evidence.tensor_witness import sign, verify
from gpu_platform_evidence.tensors import MAX_CHUNK, TensorBytes, measure_tensors


def tensor(raw=None, **kwargs):
    raw = struct.pack("<ff", 1.0, 2.0) if raw is None else raw
    return TensorBytes(
        **{
            "name": "encoder.weight",
            "kind": "parameter",
            "dtype": "float32",
            "shape": (2,),
            "chunks": lambda: iter([raw]) if raw else iter([]),
            **kwargs,
        }
    )


def measure(values, **kwargs):
    return measure_tensors(
        values,
        **{"max_bytes": 1024, "max_tensors": 16, "deadline": time.monotonic() + 5, **kwargs},
    )


def test_stream_boundaries_and_enumeration_order_do_not_change_hash():
    raw = struct.pack("<ff", 1.0, 2.0)
    a, b = tensor(), tensor(name="buffer", kind="buffer")
    chunked = tensor(chunks=lambda: iter([raw[:1], raw[1:5], raw[5:]]))
    assert measure([a, b]) == measure([b, chunked])
    assert measure([a, b]).tensor_count == 2
    assert measure([a, b]).total_bytes == 16


@pytest.mark.parametrize(
    "replacement",
    [
        tensor(struct.pack("<ff", 1.0, 3.0)),
        tensor(name="different.weight"),
        tensor(kind="buffer"),
        tensor(dtype="int32"),
        tensor(shape=(1, 2)),
        tensor(struct.pack(">ff", 1.0, 2.0)),
    ],
)
def test_content_metadata_and_endianness_are_bound(replacement):
    assert measure([tensor()]).inventory_sha256 != measure([replacement]).inventory_sha256


def test_scalar_empty_and_alias_entries():
    values = [
        tensor(struct.pack("<f", 1), name="scalar", shape=()),
        tensor(b"", name="empty", shape=(0, 2)),
        tensor(name="tied.alias"),
        tensor(),
    ]
    assert measure(values).tensor_count == 4
    assert measure(values).total_bytes == 20
    assert measure(values) != measure(values[:-1])


@pytest.mark.parametrize(
    "change",
    [
        {"name": ""},
        {"name": "x\n"},
        {"name": "x" * 1025},
        {"dtype": "sparse"},
        {"kind": "cache"},
        {"shape": (-1,)},
        {"shape": (True,)},
        {"shape": [2]},
        {"shape": (1,) * 33},
        {"shape": (2**41,)},
    ],
)
def test_invalid_metadata(change):
    with pytest.raises(ValueError):
        measure([tensor(**change)])


@pytest.mark.parametrize(
    "chunks", [[b"1"], [b"1" * 9], [b""], [bytearray(8)], [memoryview(b"1" * 8)]]
)
def test_partial_excess_mutable_or_empty_stream_rejected(chunks):
    with pytest.raises(ValueError):
        measure([tensor(chunks=lambda: iter(chunks))])


def test_oversize_chunk_and_duplicate_inventory_rejected():
    with pytest.raises(ValueError):
        measure(
            [
                tensor(
                    dtype="uint8", shape=(MAX_CHUNK + 1,), chunks=lambda: [b"x" * (MAX_CHUNK + 1)]
                )
            ],
            max_bytes=MAX_CHUNK + 1,
        )
    with pytest.raises(ValueError):
        measure([tensor(), tensor()])
    with pytest.raises(ValueError):
        measure([])


@pytest.mark.parametrize(
    "bounds",
    [
        {"max_bytes": 7},
        {"max_bytes": -1},
        {"max_bytes": True},
        {"max_tensors": 0},
        {"max_tensors": 100_001},
        {"max_tensors": True},
        {"deadline": float("nan")},
    ],
)
def test_budget_limits(bounds):
    with pytest.raises(ValueError):
        measure([tensor()], **bounds)


def test_budgets_checked_before_reading_bytes_and_empty_generator_deadline():
    called = []
    with pytest.raises(ValueError):
        measure([tensor(chunks=lambda: called.append(True))], max_bytes=1)
    assert not called

    def late_empty():
        time.sleep(0.02)
        yield from ()

    with pytest.raises(TimeoutError):
        measure([tensor(b"", shape=(0,), chunks=late_empty)], deadline=time.monotonic() + 0.005)


def ready_hook(inventory=None, synchronize=lambda: None):
    hook = LoadedTensorHook(inventory or (lambda: [tensor()]), synchronize)
    with hook.changing():
        pass
    return hook


def test_reload_changes_generation_and_restart_changes_epoch():
    data = bytearray(struct.pack("<ff", 1, 2))
    hook = ready_hook(lambda: [tensor(chunks=lambda: [bytes(data)])])
    first = hook.measure(max_bytes=8)
    with hook.changing():
        data[:] = struct.pack("<ff", 3, 4)
    second = hook.measure(max_bytes=8)
    assert second.worker_epoch == first.worker_epoch
    assert second.model_generation == first.model_generation + 1
    assert second.tensors != first.tensors
    # Even an identical reload is a new execution generation.
    with hook.changing():
        pass
    assert hook.measure(max_bytes=8).model_generation == 3
    assert ready_hook().measure(max_bytes=8).worker_epoch != first.worker_epoch


def test_unloaded_failed_reload_and_measurement_failure_require_new_load():
    hook = LoadedTensorHook(lambda: [tensor()], lambda: None)
    with pytest.raises(RuntimeError):
        hook.measure(max_bytes=8)
    with pytest.raises(ValueError), hook.changing():
        raise ValueError("partial load")
    with pytest.raises(RuntimeError):
        hook.measure(max_bytes=8)
    with hook.changing():
        pass
    with pytest.raises(ValueError):
        hook.measure(max_bytes=7)
    with pytest.raises(RuntimeError):
        hook.measure(max_bytes=8)
    with hook.changing():
        pass
    assert hook.measure(max_bytes=8).model_generation == 3


def test_device_fences_run_on_load_and_both_sides_of_measurement():
    calls = []
    hook = ready_hook(lambda: calls.append("read") or [tensor()], lambda: calls.append("sync"))
    hook.measure(max_bytes=8)
    assert calls == ["sync", "sync", "read", "sync"]


@pytest.mark.parametrize("fail_at", [1, 2, 3])
def test_fence_failure_never_returns_measurement(fail_at):
    calls = 0

    def sync():
        nonlocal calls
        calls += 1
        if calls == fail_at:
            raise ValueError("device fence failed")

    hook = LoadedTensorHook(lambda: [tensor()], sync)
    with pytest.raises(ValueError):
        with hook.changing():
            pass
        hook.measure(max_bytes=8)
    with pytest.raises(RuntimeError):
        hook.measure(max_bytes=8)


def test_concurrent_reload_cannot_cross_snapshot():
    entered, release, changed = threading.Event(), threading.Event(), threading.Event()

    def chunks():
        entered.set()
        assert release.wait(2)
        yield struct.pack("<ff", 1, 2)

    hook = ready_hook(lambda: [tensor(chunks=chunks)])

    def update():
        with hook.changing():
            changed.set()

    with ThreadPoolExecutor(2) as pool:
        observed = pool.submit(hook.measure, max_bytes=8)
        assert entered.wait(2)
        updated = pool.submit(update)
        assert not changed.wait(0.02)
        release.set()
        assert observed.result(2).model_generation == 1
        updated.result(2)
    assert changed.is_set()
    assert hook.measure(max_bytes=8).model_generation == 2


def test_mutation_barrier_timeout_and_reentrant_mutation():
    entered, release = threading.Event(), threading.Event()
    hook = ready_hook()

    def update():
        with hook.changing():
            entered.set()
            assert release.wait(2)

    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(update)
        assert entered.wait(2)
        with pytest.raises(TimeoutError):
            hook.measure(max_bytes=8, timeout=0.01)
        release.set()
        future.result(2)

    def reentrant():
        with hook.changing():
            pass
        return [tensor()]

    hook = ready_hook(reentrant)
    with pytest.raises(RuntimeError):
        hook.measure(max_bytes=8)


@pytest.mark.parametrize("timeout", [0, -1, 31, float("nan"), float("inf"), True])
def test_hook_deadline_input(timeout):
    with pytest.raises(ValueError):
        ready_hook().measure(max_bytes=8, timeout=timeout)


def material(count=2):
    private, public = generate()
    hooks = [ready_hook(lambda i=i: [tensor(struct.pack("<ff", i, i + 1))]) for i in range(count)]
    measurements = [h.measure(max_bytes=8) for h in hooks]
    identities = [
        {
            "rank": i,
            "pod_uid": str(uuid4()),
            "node_uid": str(uuid4()),
            "container_id": f"containerd://{i}",
            "restart_count": 0,
            "image_sha256": str(i % 10) * 64,
            "worker_epoch": str(m.worker_epoch),
            "model_generation": m.model_generation,
        }
        for i, m in enumerate(measurements)
    ]
    state = {
        "source_id": str(uuid4()),
        "epoch": str(uuid4()),
        "public_key": public,
        "configuration_sha256": "a" * 64,
        "graph_sha256": "b" * 64,
        "valid_until": (datetime.now(UTC) + timedelta(minutes=1)).isoformat(),
        "layout": {
            "contract": "serving-model-layout-v1",
            "model_bundle_sha256": "c" * 64,
            "file_lock_sha256": "d" * 64,
            "runtime_adapter_sha256": "e" * 64,
            "execution_layout_sha256": "f" * 64,
            "ranks": [
                {"rank": i, "tensors": dataclasses.asdict(m.tensors)}
                for i, m in enumerate(measurements)
            ],
        },
        "identities": identities,
    }

    def read(identity, challenge):
        m = hooks[identity["rank"]].measure(max_bytes=8)
        assert "tensors" not in identity
        assert set(challenge) == {
            "contract",
            "nonce",
            "configuration_sha256",
            "graph_sha256",
            "layout_sha256",
        }
        return {
            **identity,
            "worker_epoch": str(m.worker_epoch),
            "model_generation": m.model_generation,
            "tensors": dataclasses.asdict(m.tensors),
        }

    observer = TensorMeasurementObserver(
        lambda: copy.deepcopy(state), read, lambda b: sign(private, b)
    )
    verifier = TensorMeasurementVerifier(lambda: copy.deepcopy(state), observer)
    return state, hooks, observer, verifier, private


@pytest.mark.parametrize("count", [1, 2, 4])
def test_cpu_rank_bytes_to_signed_independent_verifier(count):
    state, _, _, verifier, _ = material(count)
    envelope = verifier()
    assert len(envelope.body.ranks) == count
    assert len({r.tensors.inventory_sha256 for r in envelope.body.ranks}) == count
    assert all(
        r.tensors.inventory_sha256 != state["layout"]["model_bundle_sha256"]
        for r in envelope.body.ranks
    )
    with pytest.raises(ValueError):
        verify_v1(state["public_key"], envelope.body.model_dump(mode="json"), envelope.signature)


def test_same_container_different_rank_processes_supported():
    state, _, _, verifier, _ = material()
    for field in ["pod_uid", "node_uid", "container_id"]:
        state["identities"][1][field] = state["identities"][0][field]
    assert len(verifier().body.ranks) == 2


@pytest.mark.parametrize("mutation", ["reload", "bytes", "worker_restart"])
def test_current_expected_layout_not_learned_from_worker(mutation):
    state, hooks, observer, verifier, _ = material()
    if mutation == "reload":
        with hooks[0].changing():
            pass
    elif mutation == "bytes":
        old_read = observer.read_rank

        def altered(identity, challenge):
            value = old_read(identity, challenge)
            value["tensors"]["inventory_sha256"] = "9" * 64
            return value

        observer.read_rank = altered
    else:
        hooks[0] = ready_hook()
    with pytest.raises(ValueError):
        verifier()
    assert state["identities"][0]["model_generation"] == 1


@pytest.mark.parametrize(
    "field", ["configuration_sha256", "graph_sha256", "layout_sha256", "nonce"]
)
def test_signed_wrong_challenge_and_replay_rejected(field):
    _, _, observer, verifier, private = material()

    def wrong(challenge):
        envelope = observer(challenge)
        envelope["body"]["challenge"][field] = "0" * 64
        envelope["signature"] = sign(private, envelope["body"])
        return envelope

    verifier.observe = wrong
    with pytest.raises(ValueError):
        verifier()
    verifier.observe = observer
    old = verifier().model_dump(mode="json")
    verifier.observe = lambda c: old
    with pytest.raises(ValueError):
        verifier()


@pytest.mark.parametrize(
    "field,value",
    [
        ("restart_count", 1),
        ("image_sha256", "9" * 64),
        ("container_id", "other"),
        pytest.param("pod_uid", str(uuid4()), id="pod-uid"),
        pytest.param("node_uid", str(uuid4()), id="node-uid"),
        ("rank", 1),
    ],
)
def test_rank_identity_mismatch(field, value):
    _, _, observer, verifier, _ = material()
    read = observer.read_rank

    def wrong(identity, challenge):
        result = read(identity, challenge)
        result[field] = value
        return result

    observer.read_rank = wrong
    with pytest.raises(ValueError):
        verifier()


@pytest.mark.parametrize(
    "mutation", ["missing", "duplicate", "reverse", "old", "future", "epoch", "key"]
)
def test_correctly_signed_invalid_measurements_rejected(mutation):
    _, _, observer, verifier, private = material()

    def wrong(challenge):
        envelope = observer(challenge)
        body = envelope["body"]
        if mutation == "missing":
            body["ranks"].pop()
        elif mutation == "duplicate":
            body["ranks"][1] = body["ranks"][0]
        elif mutation == "reverse":
            body["ranks"].reverse()
        elif mutation in {"old", "future"}:
            body["observed_at"] = (
                datetime.now(UTC) + timedelta(seconds=10 if mutation == "future" else -10)
            ).isoformat()
        elif mutation == "epoch":
            body["epoch"] = str(uuid4())
        envelope["signature"] = sign(generate()[0] if mutation == "key" else private, body)
        return envelope

    verifier.observe = wrong
    with pytest.raises(ValueError):
        verifier()


@pytest.mark.parametrize("field", ["epoch", "public_key", "graph_sha256", "valid_until"])
def test_authority_change_during_signing_rejected(field):
    state, _, observer, verifier, private = material()

    def changed(body):
        state[field] = {
            "epoch": str(uuid4()),
            "public_key": "0" * 64,
            "graph_sha256": "0" * 64,
            "valid_until": datetime.now(UTC).isoformat(),
        }[field]
        return sign(private, body)

    observer.signer = changed
    with pytest.raises(ValueError):
        verifier()


def test_observer_does_not_sign_wrong_layout_or_partial_rank_failure():
    state, _, observer, _, _ = material()
    signed = []
    observer.signer = lambda b: signed.append(b)
    challenge = challenge_for(state).model_dump(mode="json")
    challenge["layout_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        observer(challenge)

    def broken(identity, challenge):
        raise OSError("rank unavailable")

    observer.read_rank = broken
    with pytest.raises(OSError):
        observer(challenge_for(state).model_dump(mode="json"))
    assert not signed


def test_layout_requires_complete_ranks_and_strict_counts():
    state, _, _, _, _ = material()
    bad = copy.deepcopy(state["layout"])
    bad["ranks"].reverse()
    with pytest.raises(ValueError):
        ModelLayout.model_validate(bad)
    bad = copy.deepcopy(state["layout"])
    bad["ranks"][0]["tensors"]["tensor_count"] = True
    with pytest.raises(ValueError):
        ModelLayout.model_validate(bad)
    state["identities"][1]["worker_epoch"] = state["identities"][0]["worker_epoch"]
    with pytest.raises(ValueError):
        MeasurementPolicy.model_validate(state)


def test_tamper_after_signing_and_wrong_signature_domain():
    state, _, _, verifier, _ = material()
    envelope = verifier().model_dump(mode="json")
    envelope["body"]["ranks"][0]["model_generation"] += 1
    with pytest.raises(ValueError):
        verify(state["public_key"], envelope["body"], envelope["signature"])


def test_cli_offline_schema_review_and_private_policy(tmp_path):
    import json
    import subprocess
    import sys

    command = [sys.executable, "-m", "gpu_platform.entrypoints.tensor_measurement"]
    schema = subprocess.run([*command, "schema"], capture_output=True, text=True, check=True)
    assert "layout" in json.loads(schema.stdout)["properties"]
    state, _, _, _, _ = material()
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(state))
    path.chmod(0o600)
    review = subprocess.run(
        [*command, "review", "--policy", str(path)], capture_output=True, text=True, check=True
    )
    result = json.loads(review.stdout)
    assert result["ranks"] == 2 and result["total_tensor_bytes"] == 16
    assert result["runtime_measurement_verified"] is result["launch_authority"] is False
    path.chmod(0o644)
    denied = subprocess.run(
        [*command, "review", "--policy", str(path)], capture_output=True, text=True
    )
    assert denied.returncode == 1 and not denied.stdout
    assert denied.stderr.strip() == "Tensor measurement policy review failed"
    assert state["public_key"] not in denied.stderr
    path.chmod(0o600)
    state["valid_until"] = datetime.now(UTC).isoformat()
    path.write_text(json.dumps(state))
    expired = subprocess.run(
        [*command, "review", "--policy", str(path)], capture_output=True, text=True
    )
    assert expired.returncode == 1
    path.write_text('{"source_id": 1, "source_id": 2}')
    duplicate = subprocess.run(
        [*command, "review", "--policy", str(path)], capture_output=True, text=True
    )
    assert duplicate.returncode == 1


def test_reload_while_another_rank_is_measuring_prevents_signing():
    _, hooks, observer, verifier, _ = material()
    read = observer.read_rank
    signed = []
    observer.signer = lambda b: signed.append(b)

    def reload(identity, challenge):
        result = read(identity, challenge)
        if identity["rank"] == 1:
            with hooks[0].changing():
                pass
        return result

    observer.read_rank = reload
    with pytest.raises(ValueError, match="rank changed"):
        verifier()
    assert not signed


def test_authority_recheck_after_observer_response_is_required():
    state, _, observer, verifier, _ = material()

    def revoked(challenge):
        result = observer(challenge)
        state["epoch"] = str(uuid4())
        return result

    verifier.observe = revoked
    with pytest.raises(ValueError, match="policy changed"):
        verifier()


def test_total_observation_deadline_includes_final_authority_read(monkeypatch):
    import gpu_platform.adapters.tensor_measurement as module

    state, _, _, verifier, _ = material()
    clock = [0.0]
    monkeypatch.setattr(module.time, "monotonic", lambda: clock[0])
    reads = 0

    def current():
        nonlocal reads
        reads += 1
        if reads == 2:
            clock[0] = 6.0
        return copy.deepcopy(state)

    verifier.current = current
    with pytest.raises(TimeoutError, match="authority recheck"):
        verifier()
