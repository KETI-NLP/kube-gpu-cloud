"""Real server compiler/graph/CRI/program contracts; native/cluster are TEST.

No GPU/Secret material/FD/native positive or physical settlement is supplied.
"""

import base64
import json
import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from gpu_platform.adapters.user_lws import compile_user_group
from gpu_platform_agent import runtime_member_compile as compiler
from gpu_platform_agent import runtime_member_program_fields as fields
from gpu_platform_agent import runtime_member_requests as requests
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent.runtime_gpu_host_execution import inputs
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_program import (
    TLS_NAMES,
    TLS_ROOT,
    RuntimeProgramError,
    ServingProgram,
    leader_tls_environment,
    leader_tls_mount,
)
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_contracts.planning import plan_workload
from gpu_platform_contracts.user_serving import UserServingDraft
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_cri_wire import message
from runtime_member_fixture import member_fixture
from test_runtime_cri import class_target
from test_runtime_gpu_host_execution import declaration as declaration_fixture
from test_runtime_member_compile import case as original_case
from test_runtime_member_requests import packet_pair
from test_user_lws_compiler import example
from test_workload_compiler import NOW

SERVER = "engine.unit.internal"


def case(rank=0):
    group, draft, policy, binding = example()
    draft["spec"]["storage_refs"] = []
    draft["spec"]["secret_refs"] = []
    draft["spec"]["resources"].update(
        gpu_per_node=1, cpu_millicores_per_node=1000, memory_bytes_per_node=268435456
    )
    binding.update(
        storage=[],
        secrets=[],
        revision_sha256=plan_workload(draft["spec"], policy, now=NOW)["revision_sha256"],
    )
    group["binding"]["user_runtime"] = binding
    group["start_before"] = NOW + timedelta(seconds=30)
    app = class_target(
        RuntimeTarget.from_group(
            group,
            allocation_id=str(uuid4()),
            generation=1,
            rank=rank,
            boot_id=str(uuid4()),
            pod_uid=str(uuid4()),
            container_id="1" * 64,
            spec_sha256="2" * 64,
            allocation_sha256="a" * 64,
        )
    )
    binding = app.binding.model_dump(mode="json")
    gateway = dict(
        contract="user-serving-gateway-binding-v1",
        gateway_id=str(uuid4()),
        namespace=dict(name="gateway-test", uid=str(uuid4())),
        service_account=dict(name="caller", uid=str(uuid4())),
        pod=dict(name="gateway", uid=str(uuid4())),
        pod_spec_sha256="0" * 64,
        tls_secret=dict(name="engine-tls", uid=str(uuid4())),
        tls_resource_version="1",
        tls_server_name=SERVER,
        ca_sha256="a" * 64,
        port=8080,
    )
    manifest = compile_user_group(group, draft, policy, binding, now=NOW, gateway=gateway)
    c = original_case(declaration_fixture.__wrapped__(app))
    value, args, target = c[:3]
    template = manifest["spec"]["leaderWorkerTemplate"][
        "leaderTemplate" if rank == 0 else "workerTemplate"
    ]
    record = c[3].record()
    record.update(template=template, template_sha256=digest(template))
    prepared = PreparedRuntimeMember(target.sha256, canonical(record).decode())
    graph, _, objects, calls = member_fixture(target, prepared)
    pod = next(v for v in objects.values() if v["kind"] == "Pod")
    pod["spec"]["containers"][0].update(
        terminationMessagePath="/dev/termination-log", terminationMessagePolicy="File"
    )
    pod["metadata"]["annotations"] = deepcopy(template["metadata"]["annotations"])
    lws = "gp-group-" + UUID(target.group_id).hex
    runtime = dict(
        LWS_LEADER_ADDRESS=lws + "-0." + lws + "." + target.binding.namespace.name,
        LWS_WORKER_INDEX=str(rank),
        LWS_GROUP_SIZE="2",
    )
    pod["spec"]["containers"][0]["env"].extend(dict(name=k, value=v) for k, v in runtime.items())
    value["create_member_fields"]["program_fields"] = dict(
        profile=fields.PROFILE, tls_server_name=SERVER if rank == 0 else None
    )
    if rank == 0:
        args["create_config"]["mounts"].append(dict(container_path=TLS_ROOT, readonly=True))
    remote, queries = c[-2:]
    original = remote.resolve_member

    def resolve(selector, *, current):
        original(selector, current=current)
        return target, prepared

    remote.resolve_member = resolve
    remote.prepare_member = lambda *_a, **_kw: prepared
    return dict(
        value=value,
        args=args,
        target=target,
        app=app,
        draft=draft,
        prepared=prepared,
        graph=graph,
        pod=pod,
        remote=remote,
        queries=queries,
        calls=calls,
        objects=objects,
        runtime=runtime,
    )


def bind(c, monkeypatch, *, current=lambda: None):
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _: c["graph"].upstream)
    compiled = compiler.compile_member(c["value"], **c["args"])
    return resolution.bind_execution(compiled, c["remote"], current=current)


def program(c, environment):
    draft = UserServingDraft.model_validate(c["draft"])
    return ServingProgram.prepare(
        c["app"],
        draft.model_dump(mode="json"),
        options_sha256=digest(draft.options.model_dump(mode="json")),
        runtime_environment=environment,
    )


def body(c, approved, mounts):
    s = approved.draft.spec
    env = {e.name: e.value for e in s.environment} | json.loads(approved.runtime_environment_json)
    return dict(
        process=dict(
            args=approved.command(c["app"]),
            cwd=s.working_directory,
            env=[k + "=" + v for k, v in env.items()],
        ),
        mounts=mounts,
        linux=dict(
            resources=dict(
                cpu=dict(period=100000, quota=s.resources.cpu_millicores_per_node * 100),
                memory=dict(limit=s.resources.memory_bytes_per_node),
            )
        ),
    )


@pytest.mark.parametrize("rank", [0, 1])
def test_real_server_compiler_to_original_binding_CRI_and_OCI_program(capsys, monkeypatch, rank):
    c = case(rank)
    c["value"]["gpu"]["mounts"] = [
        dict(destination="/proc", type="proc", source="proc", options=["nosuid", "nodev", "noexec"])
    ]
    before = canonical((c["value"], c["pod"], c["prepared"].record()))
    bound = bind(c, monkeypatch)
    tls = leader_tls_environment(SERVER) if rank == 0 else {}
    assert bound["gpu"]["runtime_environment"] == c["runtime"] | tls
    assert bound["gpu"]["mounts"] == c["value"]["gpu"]["mounts"] + (
        [leader_tls_mount(c["target"].pod_uid)] if rank == 0 else []
    )
    assert inputs(bound) == bound and "create_member_fields" not in bound
    cri = message("CreateContainerRequest").FromString(
        base64.b64decode(bound["rpc"]["create_opaque_base64"])
    )
    selected = [m for m in cri.config.mounts if m.container_path == TLS_ROOT]
    if rank == 0:
        assert len(selected) == 1 and selected[0].readonly
        assert selected[0].host_path == bound["gpu"]["mounts"][-1]["source"]
    else:
        assert not selected
    approved = program(c, bound["gpu"]["runtime_environment"])
    approved.spec(body(c, approved, bound["gpu"]["mounts"]), c["app"])
    source = c["pod"]["spec"]["containers"][0]
    env = {item["name"]: item["value"].replace("$$", "$") for item in source["env"]}
    pair = packet_pair(c["target"], c["pod"], env)
    requests.validate_requests(
        c["target"],
        c["prepared"],
        c["pod"],
        *pair,
        bound["gpu"]["runtime_environment"],
        api=c["graph"].upstream,
    )
    assert not any("/secrets/" in p for p in c["calls"])
    assert canonical((c["value"], c["pod"], c["prepared"].record())) == before
    assert c["queries"] == [c["value"]["member_selector"]]
    assert not c["graph"].attempted and c["graph"].receipt is None
    assert not capsys.readouterr().out


@pytest.mark.parametrize("name", sorted(TLS_NAMES))
@pytest.mark.parametrize("fault", ["missing", "wrong"])
def test_partial_or_changed_TLS_never_accepted_by_program(name, fault):
    c = case()
    env = c["runtime"] | leader_tls_environment(SERVER)
    if fault == "missing":
        del env[name]
    else:
        env[name] = "wrong/foreign"
    with pytest.raises((RuntimeProgramError, ValueError)):
        program(c, env)


@pytest.mark.parametrize(
    "server",
    [
        None,
        True,
        1,
        "",
        "localhost",
        "https://engine.unit.internal",
        "engine unit.internal",
        "engine.unit.internal\0",
    ],
)
def test_invalid_TLS_identity_never_coerced(server):
    with pytest.raises((TypeError, ValueError)):
        leader_tls_environment(server)


def test_worker_cannot_receive_leader_TLS_even_with_complete_literals():
    c = case(1)
    with pytest.raises(RuntimeProgramError):
        program(c, c["runtime"] | leader_tls_environment(SERVER))


@pytest.mark.parametrize(
    "fault", ["absent", "rw", "foreign-pod", "alias", "child-destination", "rbind", "duplicate"]
)
def test_program_requires_exact_same_Pod_readonly_TLS_mount(fault):
    c = case()
    approved = program(c, c["runtime"] | leader_tls_environment(SERVER))
    mount = leader_tls_mount(c["app"].pod_uid)
    mounts = [mount]
    if fault == "absent":
        mounts = []
    elif fault == "rw":
        mount["options"][-1] = "rw"
    elif fault == "foreign-pod":
        mount["source"] = mount["source"].replace(c["app"].pod_uid, str(uuid4()))
    elif fault == "alias":
        mount["destination"] = "/stolen"
    elif fault == "child-destination":
        mount["destination"] += "/tls.crt"
    elif fault == "rbind":
        mount["options"][0] = "rbind"
    else:
        mounts.append(deepcopy(mount))
    with pytest.raises(RuntimeProgramError):
        approved.spec(body(c, approved, mounts), c["app"])


def test_worker_cannot_alias_the_same_Pod_TLS_volume():
    c = case(1)
    approved = program(c, c["runtime"])
    mount = leader_tls_mount(c["app"].pod_uid)
    mount["destination"] = "/stolen"
    with pytest.raises(RuntimeProgramError):
        approved.spec(body(c, approved, [mount]), c["app"])


@pytest.mark.parametrize("key", sorted(fields.LWS_NAMES | TLS_NAMES))
def test_no_overwrite_of_prepopulated_future_runtime_values(key, monkeypatch):
    c = case()
    c["value"]["gpu"]["runtime_environment"][key] = "future"
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("file IO"))
    with pytest.raises(ValueError):
        compiler.compile_member(c["value"], **c["args"])
    assert not c["queries"]


@pytest.mark.parametrize(
    "fault",
    [
        "profile",
        "extra",
        "native-TLS-mount",
        "CRI-missing-mount",
        "CRI-prefilled-source",
        "CRI-writable-mount",
        "bad-server",
    ],
)
def test_recipe_and_independent_mounts_rejected_before_member_lookup(fault, monkeypatch):
    c = case()
    p = c["value"]["create_member_fields"]["program_fields"]
    if fault == "profile":
        p["profile"] = "foreign"
    elif fault == "extra":
        p["authority"] = True
    elif fault == "bad-server":
        p["tls_server_name"] = False
    elif fault == "native-TLS-mount":
        c["value"]["gpu"]["mounts"].append(leader_tls_mount(c["target"].pod_uid))
    elif fault == "CRI-missing-mount":
        c["args"]["create_config"]["mounts"].pop()
    elif fault == "CRI-prefilled-source":
        c["args"]["create_config"]["mounts"][-1]["host_path"] = "/foreign"
    else:
        c["args"]["create_config"]["mounts"][-1]["readonly"] = False
    before = canonical((c["value"], c["args"]["create_config"]))
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("file IO"))
    with pytest.raises((ValueError, TypeError)):
        compiler.compile_member(c["value"], **c["args"])
    assert not c["queries"] and canonical((c["value"], c["args"]["create_config"])) == before


@pytest.mark.parametrize(
    "fault",
    [
        "LWS_LEADER_ADDRESS",
        "LWS_WORKER_INDEX",
        "LWS_GROUP_SIZE",
        "missing-LWS",
        "TLS-value",
        "TLS-partial",
        "TLS-volume",
        "TLS-write",
        "Pod-UID",
        "prepared-hash",
        "template-hash",
    ],
)
def test_actual_current_member_or_TLS_changes_fail_without_input_mutation(fault, monkeypatch):
    c = case()
    container = c["pod"]["spec"]["containers"][0]
    if fault in fields.LWS_NAMES:
        next(e for e in container["env"] if e["name"] == fault)["value"] = "foreign"
    elif fault == "missing-LWS":
        container["env"].pop()
    elif fault == "TLS-value":
        next(e for e in container["env"] if e["name"] == "GPU_PLATFORM_TLS_CERT")["value"] = (
            "/foreign"
        )
    elif fault == "TLS-partial":
        container["env"] = [e for e in container["env"] if e["name"] != "GPU_PLATFORM_TLS_CERT"]
    elif fault == "TLS-volume":
        c["pod"]["spec"]["volumes"][-1]["secret"]["secretName"] = "foreign"
    elif fault == "TLS-write":
        container["volumeMounts"][-1]["readOnly"] = False
    elif fault == "Pod-UID":
        c["pod"]["metadata"]["uid"] = str(uuid4())
    else:
        record = c["prepared"].record()
        if fault == "template-hash":
            record["template_sha256"] = "0" * 64
        else:
            record["template"]["metadata"]["labels"]["foreign"] = "changed"
            record["template_sha256"] = digest(record["template"])
        c["remote"].prepare_member = lambda *_a, **_kw: PreparedRuntimeMember(
            c["target"].sha256, canonical(record).decode()
        )
    before = canonical(c["value"])
    with pytest.raises(ValueError):
        bind(c, monkeypatch)
    assert canonical(c["value"]) == before


def test_central_current_loss_after_materialization_is_not_a_cached_approval(monkeypatch):
    c = case()
    original = c["remote"].prepare_member
    reads = []

    def current(*a, **kw):
        reads.append(1)
        if len(reads) == 2:
            raise ValueError("TEST-current-revoked")
        return original(*a, **kw)

    c["remote"].prepare_member = current
    before = canonical(c["value"])
    with pytest.raises(ValueError):
        bind(c, monkeypatch)
    assert len(reads) == 2 and canonical(c["value"]) == before


def test_concurrent_and_reopened_materialization_stays_detached_and_not_an_authority(monkeypatch):
    c = case()
    before = canonical(c["value"])
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _: c["graph"].upstream)
    compiled = compiler.compile_member(c["value"], **c["args"])

    def once(_):
        return resolution.bind_execution(
            json.loads(canonical(compiled)), c["remote"], current=lambda: None
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(once, range(32)))
    assert len(c["queries"]) == 32 and len({id(v) for v in results}) == 32
    assert all(canonical(v) == canonical(results[0]) for v in results)
    results[0]["gpu"]["runtime_environment"]["LWS_GROUP_SIZE"] = "changed"
    assert results[1]["gpu"]["runtime_environment"]["LWS_GROUP_SIZE"] == "2"
    assert canonical(c["value"]) == before and not c["graph"].attempted


def test_serialized_result_cannot_replace_original_recipe_or_skip_new_current_read(monkeypatch):
    c = case()
    bound = bind(c, monkeypatch)
    with pytest.raises(ValueError):
        resolution.declaration(json.loads(canonical(bound)))
    pending = json.loads(canonical(compiler.compile_member(c["value"], **c["args"])))
    reads = []

    def revoked(*_a, **_kw):
        reads.append(1)
        raise ValueError("TEST-reopened-current-revoked")

    c["remote"].resolve_member = revoked
    with pytest.raises(ValueError):
        resolution.bind_execution(pending, c["remote"], current=lambda: None)
    assert reads == [1] and not c["graph"].attempted


def test_Pod_mutation_during_materialization_fails_before_return_or_any_host_IO(monkeypatch):
    c = case()
    original = fields.materialize
    writes = []

    def change(*a, **kw):
        result = original(*a, **kw)
        c["pod"]["metadata"]["uid"] = str(uuid4())
        return result

    monkeypatch.setattr(fields, "materialize", change)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: writes.append(1) or pytest.fail("host IO"))
    with pytest.raises(ValueError):
        bind(c, monkeypatch)
    assert not writes and not c["graph"].attempted


@pytest.mark.parametrize("key", sorted(TLS_NAMES))
def test_correct_current_CRI_cannot_hide_different_native_TLS_values(key, monkeypatch):
    c = case()
    bound = bind(c, monkeypatch)
    env = {
        item["name"]: item["value"].replace("$$", "$")
        for item in c["pod"]["spec"]["containers"][0]["env"]
    }
    pair = packet_pair(c["target"], c["pod"], env)
    wrong = deepcopy(bound["gpu"]["runtime_environment"])
    if key == "GPU_PLATFORM_TLS_SERVER_NAME":
        wrong[key] = "other.unit.internal"
    else:
        del wrong[key]
    with pytest.raises(ValueError):
        requests.validate_requests(
            c["target"], c["prepared"], c["pod"], *pair, wrong, api=c["graph"].upstream
        )
