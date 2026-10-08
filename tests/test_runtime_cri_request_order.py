"""Pinned local Go codec/Unix/pidfd; source/native/permissions are TEST only.

Field order compatibility is not new semantic approval, history, authority,
whole-CRI restart or actual kubelet/GPU/central settlement acceptance.
"""

import base64
import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import test_runtime_kubelet_ingress as original
from google.protobuf.descriptor import FieldDescriptor
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, decode, incoming_request, message
from test_runtime_gpu_host_execution_stages import requests

target = original.target
coordinator = original.coordinator
pipeline = original.pipeline
bridge_binary = original.bridge_binary


def wire(value):
    return value.SerializeToString(deterministic=True)


def varint(value):
    raw = bytearray()
    while value >= 128:
        raw.append((value & 127) | 128)
        value >>= 7
    return bytes(raw) + bytes([value])


def ld(number, raw):
    return varint(number << 3 | 2) + varint(len(raw)) + raw


def take(raw, offset):
    result, shift = 0, 0
    while True:
        byte = raw[offset]
        offset += 1
        result |= (byte & 127) << shift
        if byte < 128:
            return result, offset
        shift += 7


def reordered(raw, descriptor):
    """TEST packet permutation; preserves repeated non-map order and values."""
    groups, offset = {}, 0
    while offset < len(raw):
        start = offset
        tag, offset = take(raw, offset)
        number, kind = tag >> 3, tag & 7
        field = descriptor.fields_by_number[number]
        if kind == 0:
            _, offset = take(raw, offset)
            item = raw[start:offset]
        else:
            if kind == 2:
                size, begin = take(raw, offset)
            else:
                size, begin = (8 if kind == 1 else 4), offset
            offset = begin + size
            item = raw[start:offset]
            if field.type == FieldDescriptor.TYPE_MESSAGE:
                item = ld(number, reordered(raw[begin:offset], field.message_type))
        groups.setdefault(number, []).append(item)
    result = []
    for number, values in sorted(groups.items(), reverse=True):
        field = descriptor.fields_by_number[number]
        if field.type == FieldDescriptor.TYPE_MESSAGE and field.message_type.GetOptions().map_entry:
            values = list(reversed(values))
        result.extend(values)
    return b"".join(result)


def sample():
    value = message("RunPodSandboxRequest")()
    value.runtime_handler = "approved-handler"
    value.config.metadata.name = "approved-pod"
    value.config.metadata.uid = "approved-uid"
    value.config.metadata.namespace = "approved-namespace"
    value.config.labels.update({"a": "value-a", "z": "value-z", "중": "값"})
    value.config.annotations.update({"approved/a": "one", "approved/z": "two"})
    value.config.linux.sysctls.update({"net.ipv4.a": "0", "net.ipv4.z": "1"})
    value.config.linux.security_context.supplemental_groups.extend([1000, 1001])
    value.config.port_mappings.add(container_port=1000, host_port=2000)
    value.config.port_mappings.add(container_port=1001, host_port=2001)
    return value


@pytest.fixture
def declaration(target):
    value = original.declaration.__wrapped__(target)
    rpc = value["rpc"]
    sandbox = message("RunPodSandboxRequest").FromString(
        base64.b64decode(rpc["sandbox_request_base64"])
    )
    sandbox.config.labels.update({"a": "A", "b": "B", "c": "C", "d": "D"})
    sandbox.config.annotations.update({"a": "one", "b": "two", "c": "three", "d": "four"})
    sandbox.config.dns_config.servers.extend(["192.0.2.1", "192.0.2.2"])
    create = message("CreateContainerRequest").FromString(
        base64.b64decode(rpc["create_template_base64"])
    )
    create.sandbox_config.CopyFrom(sandbox.config)
    create.config.labels.update(sandbox.config.labels)
    create.config.annotations.update(sandbox.config.annotations)
    create.config.command.extend(["python", "-m", "approved"])
    create.config.args.extend(["--first", "--second"])
    create.config.envs.add(key="A", value="one")
    create.config.envs.add(key="B", value="two")
    for kind, request in (("sandbox_request", sandbox), ("create_template", create)):
        raw = wire(request)
        rpc[kind + "_base64"] = base64.b64encode(raw).decode()
        rpc[kind + "_sha256"] = hashlib.sha256(raw).hexdigest()
    return value


REQUESTS = [method.rsplit("/", 1)[1] + "Request" for method in original.module.METHODS]


@pytest.mark.parametrize("name", REQUESTS)
def test_all_pinned_request_types_canonical_bytes_unchanged(name):
    value = message(name)()
    assert incoming_request(wire(value), name) == wire(value)


def test_recursive_field_and_map_permutation_only_canonical_copy_original_decode_stays_strict():
    value = sample()
    raw, native = wire(value), reordered(wire(value), value.DESCRIPTOR)
    assert raw != native
    assert incoming_request(native, "RunPodSandboxRequest") == raw
    assert message("RunPodSandboxRequest").FromString(native) == value
    with pytest.raises(ValueError):
        decode(native, "RunPodSandboxRequest")
    assert decode(raw, "RunPodSandboxRequest") == value


@pytest.mark.parametrize(
    "bad",
    [None, "text", bytearray(b""), b"x" * (MAX_WIRE + 1), b"\x0a", b"\x00", b"\x98\x06\x01"],
)
def test_invalid_type_size_tag_unknown_or_truncated_rejected(bad):
    with pytest.raises(ValueError):
        incoming_request(bad, "RunPodSandboxRequest")


@pytest.mark.parametrize("name", [None, 1, "ExecSyncRequest", "RunPodSandboxResponse", "config"])
def test_no_response_or_arbitrary_message_parser(name):
    with pytest.raises(ValueError):
        incoming_request(b"", name)


@pytest.mark.parametrize(
    "raw",
    [
        ld(2, b"handler") * 2,  # Duplicate singular string, even equal.
        ld(1, b"") * 2,  # Duplicate message, even equal/empty.
        ld(1, ld(1, ld(1, b"name") * 2)),  # Duplicate nested singular.
        ld(1, ld(6, ld(1, b"key") + ld(2, b"value")) * 2),  # Duplicate map key.
        ld(1, ld(6, ld(1, b"key") + ld(2, b"one")) + ld(6, ld(1, b"key") + ld(2, b"two"))),
        ld(1, ld(6, ld(1, b"key") * 2 + ld(2, b"value"))),  # Duplicate entry key field.
        ld(1, ld(1, b"\x20\x00")),  # Explicit proto3 scalar default must not vanish.
        b"\x92\x00\x01x",  # Nonminimal field tag.
        b"\x12\x81\x00x",  # Nonminimal length.
        ld(1, ld(1, b"\x20\x81\x00")),  # Nonminimal varint.
        ld(1, ld(1, b"\x20" + b"\xff" * 9 + b"\x02")),  # uint64 overflow.
        b"\x10\x01",  # Wrong wire kind for known string.
        b"\x0b\x0c",  # Groups not allowed.
        ld(1, ld(6, ld(1, b"\xff") + ld(2, b"value"))),  # Invalid UTF-8.
        ld(1, b"\x98\x06\x01"),  # Nested unknown field.
        ld(1, ld(1, b"\x20\xff\xff\xff\xff\x1f")),  # uint32 alias/truncation.
    ],
)
def test_parser_cannot_silently_merge_drop_or_reinterpret_fields(raw):
    with pytest.raises(ValueError):
        incoming_request(raw, "RunPodSandboxRequest")


def test_repeated_non_map_order_and_field_presence_not_normalized_away():
    value = sample()
    before = wire(value)
    value.config.port_mappings.reverse()
    changed = incoming_request(reordered(wire(value), value.DESCRIPTOR), "RunPodSandboxRequest")
    assert changed == wire(value) and changed != before
    value.config.linux.security_context.ClearField("supplemental_groups")
    assert incoming_request(wire(value), "RunPodSandboxRequest") != changed


# TEST Go dynamic message uses the PRODUCT's exact frozen descriptor, and the
# pinned Go default gRPC codec, not an invented deterministic serializer.
GO_CODEC = r"""
package main
import (
 "encoding/json"
 "os"
 "google.golang.org/grpc/encoding"
 _ "google.golang.org/grpc/encoding/proto"
 "google.golang.org/protobuf/proto"
 "google.golang.org/protobuf/reflect/protodesc"
 "google.golang.org/protobuf/reflect/protoreflect"
 "google.golang.org/protobuf/types/descriptorpb"
 "google.golang.org/protobuf/types/dynamicpb"
)
func main() {
 var input struct { Descriptor []byte; Name string; Raw []byte }
 if err:=json.NewDecoder(os.Stdin).Decode(&input);err!=nil { panic(err) }
 fd:=new(descriptorpb.FileDescriptorSet)
 if err:=proto.Unmarshal(input.Descriptor,fd);err!=nil { panic(err) }
 files,err:=protodesc.NewFiles(fd);if err!=nil { panic(err) }
 desc,err:=files.FindDescriptorByName(protoreflect.FullName("runtime.v1."+input.Name));if err!=nil { panic(err) }
 value:=dynamicpb.NewMessage(desc.(protoreflect.MessageDescriptor))
 if err:=proto.Unmarshal(input.Raw,value);err!=nil { panic(err) }
 codec:=encoding.GetCodecV2("proto")
 result:=make([][]byte,64)
 for i:=range result {
  buffers,err:=codec.Marshal(value);if err!=nil { panic(err) }
  result[i]=buffers.Materialize();buffers.Free()
 }
 if err:=json.NewEncoder(os.Stdout).Encode(result);err!=nil { panic(err) }
}
"""


@pytest.fixture(scope="module")
def go_codec(tmp_path_factory):
    repo = Path(__file__).resolve().parents[1]
    directory = tmp_path_factory.mktemp("codec")
    source, binary = directory / "codec.go", directory / "codec"
    source.write_text(GO_CODEC)  # Generated disposable TEST artifact, not a repo edit.
    env = dict(
        os.environ,
        GOPROXY="off",
        GOSUMDB="off",
        GOTOOLCHAIN="local",
        GOMODCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_MODCACHE", "/tmp/gp313.SOURCE/go-mod"),
        GOCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_BUILD_CACHE", str(directory / "cache")),
        GOMAXPROCS="2",
    )
    subprocess.run(
        [
            str(repo / ".local/serving-v045/research/go/bin/go"),
            "build",
            "-mod=readonly",
            "-o",
            str(binary),
            str(source),
        ],
        cwd=repo / "packages/agent/native",
        env=env,
        capture_output=True,
        check=True,
        timeout=180,
    )
    descriptor = (
        repo / "packages/evidence/src/gpu_platform_evidence/proto/cri/api.pb"
    ).read_bytes()

    def marshal(name, raw):
        result = subprocess.run(
            [str(binary)],
            input=json.dumps(
                dict(
                    Descriptor=base64.b64encode(descriptor).decode(),
                    Name=name,
                    Raw=base64.b64encode(raw).decode(),
                )
            ).encode(),
            capture_output=True,
            check=True,
            timeout=15,
        )
        return [base64.b64decode(value) for value in json.loads(result.stdout)]

    return marshal


def test_actual_pinned_default_go_grpc_codec_not_deterministic_but_all_fields_match(go_codec):
    raw = wire(sample())
    variants = go_codec("RunPodSandboxRequest", raw)
    assert any(value != raw for value in variants)
    assert all(incoming_request(value, "RunPodSandboxRequest") == raw for value in variants)


def test_actual_go_codec_and_unix_three_stages_raw_retained_restart_replay_no_native_repeat(
    pipeline, go_codec
):
    ingress, frame, events, _, _, query, *_ = pipeline
    originals, replies = [], []
    for index, method in enumerate(original.module.METHODS[:3]):
        canonical = requests(frame)[index]
        name = method.rsplit("/", 1)[1] + "Request"
        variants = go_codec(name, canonical)
        raw = next((v for v in variants if v != canonical), variants[0])
        if index < 2:
            assert raw != canonical
        reply = query(method, raw)
        assert "raw" in reply
        assert ingress.responses[method][0] == raw
        originals.append(raw)
        replies.append(reply)
    pinned = tuple(ingress.responses_pin)
    before = [event for event in events if event.endswith(".run")]
    frame.restart_workers()  # Same owner only; not whole-CRI/OS restart.
    for index, method in enumerate(original.module.METHODS[:3]):
        assert query(method, requests(frame)[index]) == replies[index]
        assert ingress.responses[method][0] == originals[index]
    assert tuple(ingress.responses_pin) == pinned
    assert [event for event in events if event.endswith(".run")] == before
    assert (
        events.count("sandbox-rpc.run")
        == events.count("create.run")
        == events.count("start.run")
        == 1
    )
    assert not frame.status()["settlement_authorized"]


@pytest.mark.parametrize(
    "change", ["value", "unknown", "duplicate", "map-duplicate", "repeated-order"]
)
def test_reordered_packet_with_changed_semantics_or_malformed_fields_rejected_before_native(
    pipeline, change
):
    ingress, frame, events, _, _, query, *_ = pipeline
    raw = requests(frame)[0]
    value = message("RunPodSandboxRequest").FromString(raw)
    if change == "value":
        value.config.labels["a"] = "foreign"
        bad = reordered(wire(value), value.DESCRIPTOR)
    elif change == "unknown":
        bad = reordered(raw, value.DESCRIPTOR) + b"\x98\x06\x01"
    elif change == "duplicate":
        bad = reordered(raw, value.DESCRIPTOR) + ld(2, value.runtime_handler.encode())
    elif change == "map-duplicate":
        entry = ld(1, b"a") + ld(2, b"A")
        bad = ld(1, wire(value.config) + ld(6, entry)) + ld(2, value.runtime_handler.encode())
    else:
        value.config.dns_config.servers.reverse()
        bad = reordered(wire(value), value.DESCRIPTOR)
    before = list(events)
    assert query(original.module.METHODS[0], bad) == {"error": "INVALID_ARGUMENT"}
    assert events == before and not frame.failed and not ingress.responses
    assert "raw" in query(original.module.METHODS[0], raw)


def test_competing_equivalent_wire_has_one_effect_and_first_packet_immutable(pipeline):
    ingress, frame, events, *_ = pipeline
    raw = requests(frame)[0]
    native = reordered(raw, message("RunPodSandboxRequest").DESCRIPTOR)
    assert native != raw
    with ThreadPoolExecutor(max_workers=16) as pool:
        responses = list(
            pool.map(
                lambda data: ingress.dispatch(original.module.METHODS[0], data), [native, raw] * 16
            )
        )
    assert len(set(responses)) == 1 and events.count("sandbox-rpc.run") == 1
    assert ingress.responses[original.module.METHODS[0]][0] in {raw, native}
    before = tuple(ingress.responses_pin)
    assert ingress.dispatch(original.module.METHODS[0], native) == responses[0]
    assert tuple(ingress.responses_pin) == before


@pytest.mark.parametrize(
    "change", ["image", "command", "args-order", "envs-order", "mount", "uid", "cpu", "label"]
)
def test_full_container_approval_still_required_after_order_normalization(pipeline, change):
    ingress, frame, events, _, _, query, *_ = pipeline
    assert "raw" in query(original.module.METHODS[0], requests(frame)[0])
    raw = requests(frame)[1]
    value = message("CreateContainerRequest").FromString(raw)
    config = value.config
    if change == "image":
        config.image.image = "foreign@sha256:" + "b" * 64
    elif change == "command":
        config.command[0] = "foreign"
    elif change == "args-order":
        config.args.reverse()
    elif change == "envs-order":
        config.envs.reverse()
    elif change == "mount":
        config.mounts.add(host_path="/foreign", container_path="/foreign", readonly=True)
    elif change == "uid":
        config.linux.security_context.run_as_user.value += 1
    elif change == "cpu":
        config.linux.resources.cpu_quota = 123
    else:
        config.labels["a"] = "foreign"
    before = [event for event in events if event.endswith(".run")]
    pinned = tuple(ingress.responses_pin)
    assert query(original.module.METHODS[1], reordered(wire(value), value.DESCRIPTOR)) == {
        "error": "INVALID_ARGUMENT"
    }
    assert [event for event in events if event.endswith(".run")] == before
    assert tuple(ingress.responses_pin) == pinned and not frame.failed
    assert "raw" in query(original.module.METHODS[1], raw)


def test_current_revocation_denies_equivalent_replay_without_rewriting_first_raw(pipeline):
    ingress, frame, events, _, _, query, *_ = pipeline
    raw = requests(frame)[0]
    native = reordered(raw, message("RunPodSandboxRequest").DESCRIPTOR)
    assert "raw" in query(original.module.METHODS[0], native)
    pinned = tuple(ingress.responses_pin)
    before = [event for event in events if event.endswith(".run")]
    frame.source.current = lambda: (_ for _ in ()).throw(ValueError("TEST revoked"))
    assert query(original.module.METHODS[0], raw) == {"error": "UNAVAILABLE"}
    assert tuple(ingress.responses_pin) == pinned
    assert [event for event in events if event.endswith(".run")] == before


def test_lost_native_result_stays_failed_for_equivalent_wire_and_never_reissues(pipeline):
    ingress, frame, events, _, port, query, *_ = pipeline
    raw = requests(frame)[0]
    native = reordered(raw, message("RunPodSandboxRequest").DESCRIPTOR)
    run = port.run

    def lost(self):
        result = run(self)
        if self.name == "sandbox-rpc":
            raise TimeoutError("TEST response lost after effect")
        return result

    port.run = lost
    assert query(original.module.METHODS[0], native) == {"error": "UNAVAILABLE"}
    assert query(original.module.METHODS[0], raw) == {"error": "FAILED_PRECONDITION"}
    assert frame.failed and not ingress.responses and events.count("sandbox-rpc.run") == 1
    assert not frame.status()["physical_release_verified"]
