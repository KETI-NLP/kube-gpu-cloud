"""Local independent metadata/Go reference, no actual Create/GPU authority."""

import base64
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent.runtime_gpu_host_execution import inputs
from gpu_platform_agent.runtime_member_container_metadata import (
    OWNED,
    PREFIX,
    RECIPE,
    container_hash,
    first_create_metadata,
)
from gpu_platform_agent.runtime_member_create_policy import compile_opaque
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_cri_wire import (
    create_opaque,
    create_opaque_policy,
    create_template,
    message,
)
from runtime_member_fixture import member_fixture
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_host_cri_custody import packet_pair
from test_runtime_member_create_policy import case


def metadata_case(declaration):
    value, member, raw, termination, prepared, _, _, remote, queries = case(declaration)
    value["create_member_fields"]["container_metadata"] = RECIPE
    request = message("CreateContainerRequest").FromString(raw)
    request.config.ClearField("log_path")
    raw = create_opaque_policy(request.SerializeToString(deterministic=True))
    value["rpc"]["create_opaque_base64"] = base64.b64encode(raw).decode()
    record = prepared.record()
    record["template"]["spec"]["terminationGracePeriodSeconds"] = 5
    record["template_sha256"] = digest(record["template"])
    prepared = PreparedRuntimeMember(member.sha256, canonical(record).decode())
    graph, _, objects, _ = member_fixture(member, prepared)
    pod = next(v for v in objects.values() if v["kind"] == "Pod")
    pod["spec"]["containers"][0].update(
        terminationMessagePath="/dev/termination-log", terminationMessagePolicy="File"
    )
    original = remote.resolve_member

    def resolve(selector, *, current):
        original(selector, current=current)
        return member, prepared

    remote.resolve_member = resolve
    remote.prepare_member = lambda *_a, **_kw: prepared
    return value, member, raw, termination, prepared, graph, pod, remote, queries


def compile_case(c):
    value, member, raw, termination, prepared, _, pod, _, _ = c
    return compile_opaque(
        value["create_member_fields"],
        raw,
        termination,
        target=member,
        prepared=prepared,
        pod=pod,
        pod_name="original-pod",
    )


def test_bound_exact_metadata_only_unrelated_bytes_and_inputs_preserved(declaration, monkeypatch):
    c = metadata_case(declaration)
    value, _, raw, _, prepared, graph, pod, remote, queries = c
    before = canonical(value), canonical(pod), prepared.record()
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    bound = resolution.bind_execution(value, remote, current=lambda: None)
    assert "create_member_fields" not in bound and inputs(bound) == bound
    assert queries == [value["member_selector"]]
    output = base64.b64decode(bound["rpc"]["create_opaque_base64"])
    assert output == compile_case(c)
    request = message("CreateContainerRequest").FromString(output)
    assert request.config.log_path == "engine/0.log"
    assert dict(request.config.annotations) == {
        "operator.example/policy": "independent",
        PREFIX + "container.hash": container_hash("engine", pod["spec"]["containers"][0]["image"]),
        PREFIX + "container.restartCount": "0",
        PREFIX + "container.terminationMessagePath": "/dev/termination-log",
        PREFIX + "container.terminationMessagePolicy": "File",
        PREFIX + "pod.terminationGracePeriod": "5",
    }
    request.config.ClearField("log_path")
    for key in OWNED:
        if key in request.config.annotations:
            del request.config.annotations[key]
    for mount in request.config.mounts:
        if mount.container_path in ("/tmp", "/etc/hosts"):
            mount.ClearField("host_path")
    assert create_opaque_policy(request.SerializeToString(deterministic=True)) == raw
    assert (canonical(value), canonical(pod), prepared.record()) == before


@pytest.mark.parametrize("bad", sorted(OWNED) + ["log", "version", "extra", "non-string"])
def test_metadata_overwrite_and_invalid_recipe_reject_before_query(declaration, bad):
    value, _, raw, _, _, _, _, remote, queries = metadata_case(declaration)
    request = message("CreateContainerRequest").FromString(raw)
    if bad in OWNED:
        request.config.annotations[bad] = ""  # Presence, not just truthiness.
    elif bad == "log":
        request.config.log_path = "engine/0.log"
    elif bad == "version":
        value["create_member_fields"]["container_metadata"] = "kubelet-v1.34"
    elif bad == "extra":
        value["create_member_fields"]["hash_from_received_Create"] = True
    else:
        value["create_member_fields"]["container_metadata"] = True
    value["rpc"]["create_opaque_base64"] = base64.b64encode(
        request.SerializeToString(deterministic=True)
    ).decode()
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: None)
    assert queries == []


@pytest.mark.parametrize(
    "bad",
    [
        "image",
        "name",
        "path",
        "policy",
        "missing-path",
        "missing-policy",
        "grace",
        "missing-grace",
        "bool-grace",
        "negative-grace",
        "deletion-grace",
        "deleting",
        "ports",
        "lifecycle",
        "central-image",
    ],
)
def test_metadata_current_Pod_mismatch_never_adopted(declaration, bad):
    c = list(metadata_case(declaration))
    pod, container = c[6], c[6]["spec"]["containers"][0]
    if bad == "image":
        container["image"] = "unapproved@sha256:" + "b" * 64
    elif bad == "name":
        container["name"] = "foreign"
    elif bad == "path":
        container["terminationMessagePath"] = "/foreign"
    elif bad == "policy":
        container["terminationMessagePolicy"] = "FallbackToLogsOnError"
    elif bad == "missing-path":
        del container["terminationMessagePath"]
    elif bad == "missing-policy":
        del container["terminationMessagePolicy"]
    elif bad in ("grace", "bool-grace", "negative-grace"):
        pod["spec"]["terminationGracePeriodSeconds"] = {
            "grace": 30,
            "bool-grace": True,
            "negative-grace": -1,
        }[bad]
    elif bad == "missing-grace":
        del pod["spec"]["terminationGracePeriodSeconds"]
    elif bad == "deletion-grace":
        pod["metadata"]["deletionGracePeriodSeconds"] = 0
    elif bad == "deleting":
        pod["metadata"]["deletionTimestamp"] = "2026-10-11T10:00:00Z"
    elif bad == "ports":
        container["ports"] = [{"containerPort": 8080}]
    elif bad == "lifecycle":
        container["lifecycle"] = {"preStop": {"exec": {"command": ["foreign"]}}}
    else:
        record = c[4].record()
        record["template"]["spec"]["containers"][0]["image"] = "foreign"
        record["template_sha256"] = digest(record["template"])
        c[4] = PreparedRuntimeMember(c[1].sha256, canonical(record).decode())
    with pytest.raises(ValueError):
        compile_case(c)


@pytest.mark.parametrize(
    "change", ["image", "grace", "path", "annotation", "deletion-grace", "central", "current"]
)
def test_cross_read_drift_or_revoked_current_never_reaches_bound_startup(
    declaration, monkeypatch, change
):
    value, _, _, _, prepared, graph, pod, remote, _ = metadata_case(declaration)
    original = remote.prepare_member
    revoked = False

    def drift(*args, **kwargs):
        nonlocal revoked
        if change == "image":
            pod["spec"]["containers"][0]["image"] = "foreign"
        elif change == "grace":
            pod["spec"]["terminationGracePeriodSeconds"] = 30
        elif change == "path":
            pod["spec"]["containers"][0]["terminationMessagePath"] = "/foreign"
        elif change == "annotation":
            pod["metadata"].setdefault("annotations", {})["foreign"] = "changed"
        elif change == "deletion-grace":
            pod["metadata"]["deletionGracePeriodSeconds"] = 0
        elif change == "central":
            record = prepared.record()
            record["template"]["spec"]["terminationGracePeriodSeconds"] = 30
            record["template_sha256"] = digest(record["template"])
            return PreparedRuntimeMember(prepared.target_sha256, canonical(record).decode())
        else:
            revoked = True
        return original(*args, **kwargs)

    def current():
        if revoked:
            raise ValueError("CurrentPermissionRevoked")

    remote.prepare_member = drift
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=current)


@pytest.mark.parametrize("grace", [0, 5, 30])
def test_API_defaults_and_explicit_central_grace_checked_not_assumed(declaration, grace):
    _, _, _, _, prepared, _, pod, _, _ = metadata_case(declaration)
    template = prepared.record()["template"]["spec"]
    if grace == 30:
        del template["terminationGracePeriodSeconds"]
    else:
        template["terminationGracePeriodSeconds"] = grace
    pod["spec"]["terminationGracePeriodSeconds"] = grace
    log, annotations = first_create_metadata(template, pod["spec"], pod["metadata"])
    assert log == "engine/0.log" and annotations[PREFIX + "pod.terminationGracePeriod"] == str(
        grace
    )


@pytest.mark.parametrize("bad", [None, True, 1, "", "x\0", "\ud800", "x" * 8193])
def test_hash_invalid_identity_rejected_without_normalization(bad):
    for name, image in ((bad, "valid/image"), ("engine", bad)):
        with pytest.raises(ValueError, match="RuntimeMemberContainerMetadataRejected"):
            container_hash(name, image)


def test_32_racers_and_two_new_processes_no_IO_or_received_request(declaration, monkeypatch):
    c = metadata_case(declaration)
    expected = compile_case(c)
    before = canonical(c[0]), canonical(c[6])
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("host IO"))
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert set(pool.map(lambda _: compile_case(c), range(32))) == {expected}
    assert (canonical(c[0]), canonical(c[6])) == before
    value, member, raw, termination, prepared, _, pod, _, _ = c
    document = dict(
        recipe=value["create_member_fields"],
        target=member.record(),
        raw=base64.b64encode(raw).decode(),
        termination=termination,
        prepared=prepared.record(),
        pod=pod,
    )
    code = """
import base64,json,sys
from gpu_platform_agent.runtime_member_create_policy import compile_opaque
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_evidence import canonical
v=json.load(sys.stdin);t=SandboxMemberTarget.from_record(v['target']);p=PreparedRuntimeMember(t.sha256,canonical(v['prepared']).decode())
sys.stdout.buffer.write(compile_opaque(v['recipe'],base64.b64decode(v['raw']),v['termination'],target=t,prepared=p,pod=v['pod'],pod_name='original-pod'))
"""
    for _ in range(2):
        assert (
            subprocess.check_output(
                [sys.executable, "-I", "-B", "-c", code], input=canonical(document)
            )
            == expected
        )


def test_original_Go_JSON_Spew_FNV_algorithm_matches_unicode_and_escaping(tmp_path):
    images = [
        "TEST/image",
        "a@sha256:" + "a" * 64,
        'quote"slash\\/\b\t\n\f\r\x01',
        "<tag>&data>",
        "한글/日本語/é",
        "line\u2028paragraph\u2029",
        "emoji/🧪",
        "x" * 8192,
    ]
    rows = [
        dict(Name="engine", Image=image, Hash=container_hash("engine", image)) for image in images
    ]
    assert rows[0]["Hash"] == "192661cf"
    repo = Path(__file__).resolve().parents[1]
    env = os.environ | dict(
        GOTOOLCHAIN="local",
        GOPROXY="off",
        GOSUMDB="off",
        GOWORK="off",
        GOFLAGS="-mod=readonly",
        GOMODCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_MODCACHE", "/tmp/gp313.SOURCE/go-mod"),
        GOCACHE=os.environ.get("GPU_PLATFORM_NATIVE_GO_BUILD_CACHE", str(tmp_path / "go-cache")),
    )
    result = subprocess.run(
        [
            str(repo / ".local/serving-v045/research/go/bin/go"),
            "run",
            "-modfile=" + str(repo / "tests/fixtures/kubelet_metadata.mod"),
            str(repo / "tests/runtime_container_metadata_fixture.go"),
        ],
        cwd=repo / "packages/agent/native",
        env=env,
        input=json.dumps(rows).encode(),
        capture_output=True,
        timeout=180,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert json.loads(result.stdout) == dict(verified=len(rows), native_effects=0)
    assert container_hash("engine", "changed") != container_hash("engine", "TEST/image")


@pytest.mark.parametrize("field", sorted(OWNED) + ["log", "device", "security", "mount"])
def test_received_metadata_never_accepted_as_policy_or_stripped_from_exact_residue(
    declaration, field
):
    c = metadata_case(declaration)
    approved = compile_case(c)
    request = message("CreateContainerRequest").FromString(approved)
    if field in OWNED:
        request.config.annotations[field] = "received-unapproved"
    elif field == "log":
        request.config.log_path = "engine/1.log"
    elif field == "device":
        request.config.devices.add(
            container_path="/dev/foreign", host_path="/dev/foreign", permissions="rwm"
        )
    elif field == "security":
        request.config.linux.security_context.privileged = True
    else:
        request.config.mounts[0].host_path = "/foreign"
    assert create_opaque(request.SerializeToString(deterministic=True)) != approved
    assert compile_case(c) == approved


def test_original_wire_rejects_attempt_one_even_with_valid_first_create_hash(declaration):
    c = metadata_case(declaration)
    target = c[1]
    run = message("RunPodSandboxRequest").FromString(packet_pair(target)[0][0])
    raw = run.SerializeToString(deterministic=True)
    request = message("CreateContainerRequest").FromString(compile_case(c))
    request.sandbox_config.CopyFrom(run.config)
    request.config.metadata.name = "engine"
    request.config.image.image = c[6]["spec"]["containers"][0]["image"]
    policy = dict(
        sandbox_raw=raw,
        pod_uid=target.pod_uid,
        namespace=target.binding.namespace.name,
        runtime_handler=target.binding.runtime_class.handler,
        uid=target.binding.run_as_user,
        gid=target.binding.run_as_group,
    )
    create_template(request.SerializeToString(deterministic=True), **policy)
    request.config.metadata.attempt = 1
    with pytest.raises(ValueError):
        create_template(request.SerializeToString(deterministic=True), **policy)
