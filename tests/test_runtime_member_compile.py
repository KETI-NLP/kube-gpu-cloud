"""Official offline CLI/real private exports; central/Pod/native are TEST only."""

import base64
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from gpu_platform_agent import runtime_member_compile as module
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.runtime_cdi_annotations import PREFIX as CDI_PREFIX
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_daemon_process import runtime_handler_options
from gpu_platform_agent.runtime_gpu_host_execution import inputs
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_member_requests import pod_view
from gpu_platform_agent.runtime_member_sandbox_policy import compile_opaque
from gpu_platform_agent.scoped_runc import file_identity
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_cri_policy import create_policy, sandbox_policy
from gpu_platform_evidence.runtime_cri_wire import message
from gpu_platform_evidence.runtime_kubelet_annotations import PROFILE as ANNOTATIONS
from runtime_member_fixture import member_fixture
from test_runtime_cri_options import PREFIX, config
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_gpu_host_execution_startup import startup
from test_runtime_member_container_metadata import metadata_case
from test_runtime_member_create_policy import BASE


def case(declaration):
    value, member, _, _, prepared, _, _, remote, queries = metadata_case(declaration)
    value["native"]["cri"] = CRINativeOptions(
        PREFIX + "/native", no_pivot=True, no_new_keyring=True
    ).record()
    value["sandbox_member_fields"] = {"pod_log_root": "/var/log/pods", "cgroup_driver": "systemd"}
    value["rpc"].update(
        kubelet_annotations={"profile": ANNOTATIONS}, cdi_annotations={"key_prefix": CDI_PREFIX}
    )
    for section, key in [
        ("sandbox", "options_base64"),
        ("gpu", "options_base64"),
        ("rpc", "sandbox_opaque_base64"),
        ("rpc", "create_opaque_base64"),
    ]:
        value[section][key] = ""
    create = deepcopy(BASE)
    del create["log_path"]
    create["linux"]["security_context"].update(
        readonly_rootfs=True,
        run_as_user={"value": member.binding.run_as_user},
        run_as_group={"value": member.binding.run_as_group},
        namespace_options={"pid": 1},
    )
    create["CDI_devices"] = [
        {"name": "nvidia.com/gpu=" + d} for d in value["allocation_plan"]["device_uuids"]
    ]
    sandbox = {
        "dns_config": {"servers": ["10.0.0.10"], "options": ["ndots:5"]},
        "linux": {
            "security_context": {"namespace_options": {"pid": 1}},
            "resources": {"cpu_period": 100000},
        },
    }
    record = prepared.record()
    template = record["template"]
    template["metadata"]["labels"]["gpu-platform.dev/group-attempt"] = member.group_id
    template["metadata"]["annotations"] = {
        "gpu-platform.dev/revision": member.binding.revision_sha256,
        "gpu-platform.dev/deadline": member.binding.deadline.isoformat(),
    }
    quantities = {"cpu": "1000m", "memory": "256Mi"}
    template["spec"]["containers"][0]["resources"] = {"requests": quantities, "limits": quantities}
    record["template_sha256"] = digest(template)
    prepared = PreparedRuntimeMember(member.sha256, canonical(record).decode())
    graph, _, objects, _ = member_fixture(member, prepared)
    pod = next(v for v in objects.values() if v["kind"] == "Pod")
    pod["spec"]["containers"][0].update(
        terminationMessagePath="/dev/termination-log", terminationMessagePolicy="File"
    )
    pod["metadata"]["annotations"] = deepcopy(template["metadata"]["annotations"])
    original = remote.resolve_member

    def resolve(selector, *, current):
        original(selector, current=current)
        return member, prepared

    remote.resolve_member = resolve
    remote.prepare_member = lambda *_a, **_kw: prepared
    args = dict(
        sandbox_config=sandbox,
        create_config=create,
        runtime_config=config(),
        prefix=PREFIX,
        handler="TEST-independent",
    )
    return value, args, member, prepared, graph, pod, remote, queries


def document(c):
    value, args = c[:2]
    return dict(
        execution=value,
        **{k: v for k, v in args.items() if k != "runtime_config"},
        runtime_config_base64=base64.b64encode(args["runtime_config"]).decode(),
    )


def private_template(tmp_path, c):
    tmp_path.chmod(0o700)
    path = tmp_path / "template.json"
    path.write_bytes(canonical(document(c)))
    path.chmod(0o600)
    return path


def test_pure_compiler_fills_only_four_empty_slots_without_IO_or_identity(declaration, monkeypatch):
    value, args, _, _, _, _, _, _ = case(declaration)
    before = (
        canonical(value),
        canonical({k: v for k, v in args.items() if k != "runtime_config"}),
        args["runtime_config"],
    )
    monkeypatch.setattr(os, "open", lambda *_a, **_k: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_k: pytest.fail("RPC"))
    result = module.compile_member(value, **args)
    assert resolution.declaration(result) == result
    options = base64.b64encode(
        runtime_handler_options(config(), PREFIX, "TEST-independent")
    ).decode()
    assert result["sandbox"]["options_base64"] == result["gpu"]["options_base64"] == options
    assert base64.b64decode(result["rpc"]["sandbox_opaque_base64"]) == sandbox_policy(
        args["sandbox_config"]
    )
    assert base64.b64decode(result["rpc"]["create_opaque_base64"]) == create_policy(
        args["create_config"]
    )
    for section, key in [
        ("sandbox", "options_base64"),
        ("gpu", "options_base64"),
        ("rpc", "sandbox_opaque_base64"),
        ("rpc", "create_opaque_base64"),
    ]:
        result[section][key] = ""
    assert canonical(result) == before[0]
    assert (
        canonical(value),
        canonical({k: v for k, v in args.items() if k != "runtime_config"}),
        args["runtime_config"],
    ) == before
    assert value["native"]["root"] != value["native"]["cri"]["shim_root"]


def test_compiled_native_CDI_and_both_recipes_use_same_central_current_Pod(
    declaration, monkeypatch
):
    value, args, member, prepared, graph, pod, remote, queries = case(declaration)
    compiled = module.compile_member(value, **args)
    before = canonical(compiled), pod_view(pod)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    bound = resolution.bind_execution(compiled, remote, current=lambda: None)
    assert inputs(bound) == bound and queries == [value["member_selector"]]
    assert "sandbox_member_fields" not in bound and "create_member_fields" not in bound
    raw = base64.b64decode(bound["rpc"]["sandbox_opaque_base64"])
    assert raw == compile_opaque(
        value["sandbox_member_fields"],
        sandbox_policy(args["sandbox_config"]),
        target=member,
        prepared=prepared,
        pod=pod,
        pod_name="original-pod",
    )
    create = message("CreateContainerRequest").FromString(
        base64.b64decode(bound["rpc"]["create_opaque_base64"])
    )
    assert (
        create.config.log_path == "engine/0.log"
        and create.config.annotations["io.kubernetes.container.restartCount"] == "0"
    )
    assert [d.name for d in create.config.CDI_devices] == [
        d["name"] for d in args["create_config"]["CDI_devices"]
    ]
    assert bound["native"] == value["native"] and bound["caller"] == value["caller"]
    assert (canonical(compiled), pod_view(pod)) == before


@pytest.mark.parametrize(
    "section,key",
    [
        ("sandbox", "options_base64"),
        ("gpu", "options_base64"),
        ("rpc", "sandbox_opaque_base64"),
        ("rpc", "create_opaque_base64"),
    ],
)
@pytest.mark.parametrize("existing", [None, False, "existing-approved-bytes"])
def test_no_silent_overwrite_or_slot_coercion(declaration, section, key, existing):
    value, args, *_ = case(declaration)
    value[section][key] = existing
    before = canonical(value)
    with pytest.raises(ValueError):
        module.compile_member(value, **args)
    assert canonical(value) == before


@pytest.mark.parametrize(
    "bad",
    [
        "root",
        "pivot",
        "keyring",
        "config",
        "prefix",
        "handler",
        "metadata",
        "Run-UID",
        "CDI",
        "resource",
        "profile",
        "source",
        "layout",
    ],
)
def test_inconsistent_independent_inputs_rejected_without_startup(declaration, bad):
    value, args, *_ = case(declaration)
    if bad == "root":
        value["native"]["cri"]["shim_root"] = "/different"
    elif bad == "pivot":
        value["native"]["cri"]["no_pivot"] = False
    elif bad == "keyring":
        value["native"]["cri"]["no_new_keyring"] = False
    elif bad == "config":
        args["runtime_config"] = config().replace(b"NoPivotRoot = true", b"NoPivotRoot = false", 1)
    elif bad == "prefix":
        args["prefix"] += "-other"
    elif bad == "handler":
        args["handler"] = "missing"
    elif bad == "metadata":
        args["create_config"]["metadata"] = {"name": "received-engine"}
    elif bad == "Run-UID":
        args["sandbox_config"]["metadata"] = {"uid": "received-uid"}
    elif bad == "CDI":
        args["create_config"]["CDI_devices"][0]["name"] += "-unapproved"
    elif bad == "resource":
        value["allocation_plan"]["cpu"] = True
    elif bad == "profile":
        value["profile"] = "unknown"
    elif bad == "source":
        value["permission"]["token_file"] = value["source"]["transport"]["token_file"]
    else:
        value["gpu"]["layout"]["directory"] = value["sandbox"]["layout"]["directory"]
    with pytest.raises(ValueError):
        module.compile_member(value, **args)


@pytest.mark.parametrize(
    "argv",
    [
        ["relative"],
        ["/bad/../caller"],
        ["/bad//caller"],
        ["/caller\0"],
        ["/caller", "x" * 32768],
        ["/caller", "\ud800"],
    ],
)
def test_same_original_caller_policy_rejects_before_central_query(declaration, argv):
    value, args, _, _, _, _, remote, queries = case(declaration)
    value["caller"]["argv_prefix"] = argv
    with pytest.raises(ValueError):
        module.compile_member(value, **args)
    # A separately authored declaration has the same BEFORE-query rejection.
    good = case(declaration)
    compiled = module.compile_member(good[0], **good[1])
    compiled["caller"]["argv_prefix"] = argv
    with pytest.raises(ValueError):
        resolution.bind_execution(compiled, remote, current=lambda: None)
    assert queries == []


def test_32_compilers_and_two_fresh_interpreters_same_no_cached_policy(declaration):
    value, args, *_ = case(declaration)
    expected = canonical(module.compile_member(value, **args))
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert set(
            pool.map(lambda _: canonical(module.compile_member(value, **args)), range(32))
        ) == {expected}
    code = "import base64,json,sys;from gpu_platform_agent.runtime_member_compile import compile_member;from gpu_platform_evidence import canonical;v=json.load(sys.stdin);v['runtime_config']=base64.b64decode(v.pop('runtime_config_base64'));e=v.pop('execution');sys.stdout.buffer.write(canonical(compile_member(e,**v)))"
    for _ in range(2):
        assert (
            subprocess.check_output(
                [sys.executable, "-I", "-B", "-c", code],
                input=canonical(document(case(declaration))),
            )
            == expected
        )


def test_official_CLI_private_output_sanitized_and_restart_never_adopts(declaration, tmp_path):
    c = case(declaration)
    c[0]["gpu"]["runtime_environment"]["TEST_PRIVATE"] = "TEST-not-a-real-secret"
    path = private_template(tmp_path, c)
    output = tmp_path / "compiled.json"
    command = [
        sys.executable,
        "-I",
        "-B",
        "-m",
        "gpu_platform_agent.runtime_member_compile",
        "--template",
        str(path),
        "--output",
        str(output),
    ]
    first = subprocess.run(command, capture_output=True)
    assert first.returncode == 0 and not first.stderr
    metadata = json.loads(first.stdout)
    assert metadata["published"] and metadata["bytes"] == output.stat().st_size
    assert "TEST-not-a-real-secret" not in first.stdout.decode()
    expected = canonical(module.compile_member(c[0], **c[1]))
    assert (
        output.read_bytes() == expected
        and output.stat().st_mode & 0o777 == 0o600
        and output.stat().st_nlink == 1
    )
    before = file_identity(output.stat())
    for _ in range(2):
        reopened = subprocess.run(command, capture_output=True)
        assert (
            reopened.returncode == 2
            and json.loads(reopened.stdout)
            == {"error": "RuntimeIndependentMemberCompilationFailed"}
            and not reopened.stderr
        )
        assert file_identity(output.stat()) == before and output.read_bytes() == expected
    assert not list(tmp_path.glob(".node-export-*"))


def test_32_exporters_exactly_one_immutable_output(declaration, tmp_path):
    c = case(declaration)
    path = private_template(tmp_path, c)
    output = tmp_path / "compiled.json"

    def publish(_):
        try:
            return module.publish(str(path), str(output))
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(publish, range(32)))
    assert len([r for r in results if r is not None]) == 1
    assert output.read_bytes() == canonical(module.compile_member(c[0], **c[1])) and not list(
        tmp_path.glob(".node-export-*")
    )


@pytest.mark.parametrize(
    "bad",
    [
        "input-mode",
        "input-symlink",
        "input-hardlink",
        "duplicate",
        "nonfinite",
        "extra",
        "output-symlink",
        "parent-mode",
    ],
)
def test_private_ambiguous_or_existing_output_rejected_and_originals_preserved(
    declaration, tmp_path, bad
):
    c = case(declaration)
    path = private_template(tmp_path, c)
    output = tmp_path / "compiled.json"
    if bad == "input-mode":
        path.chmod(0o644)
    elif bad == "input-symlink":
        path.rename(tmp_path / "original")
        path.symlink_to(tmp_path / "original")
    elif bad == "input-hardlink":
        os.link(path, tmp_path / "original")
    elif bad == "duplicate":
        path.write_bytes(b'{"execution":{},"execution":{}}')
    elif bad == "nonfinite":
        path.write_bytes(b'{"execution":NaN}')
    elif bad == "extra":
        doc = document(c)
        doc["authority"] = True
        path.write_bytes(canonical(doc))
    elif bad == "output-symlink":
        output.symlink_to(path)
    else:
        tmp_path.chmod(0o755)
    before = path.read_bytes()
    with pytest.raises((ValueError, OSError, ProtocolError)):
        module.publish(str(path), str(output))
    assert path.read_bytes() == before and (not output.exists() or output.is_symlink())
    assert not list(tmp_path.glob(".node-export-*"))


def test_input_replacement_during_compile_blocks_export(declaration, tmp_path, monkeypatch):
    c = case(declaration)
    path = private_template(tmp_path, c)
    output = tmp_path / "compiled.json"
    original = module.compile_member

    def changed(*args, **kwargs):
        value = original(*args, **kwargs)
        path.rename(tmp_path / "original")
        path.write_bytes(canonical(document(c)))
        path.chmod(0o600)
        return value

    monkeypatch.setattr(module, "compile_member", changed)
    with pytest.raises(ValueError):
        module.publish(str(path), str(output))
    assert not output.exists()


def test_parent_replacement_cannot_redirect_original_FD_export(declaration, tmp_path, monkeypatch):
    from gpu_platform_agent import node_journal

    tmp_path.chmod(0o700)
    parent = tmp_path / "destination"
    parent.mkdir(mode=0o700)
    c = case(declaration)
    path = private_template(tmp_path, c)
    output = parent / "compiled.json"
    old = tmp_path / "retained"
    original = node_journal.write_new

    def changed(destination, raw):
        parent.rename(old)
        parent.mkdir(mode=0o700)
        original(destination, raw)

    monkeypatch.setattr(node_journal, "write_new", changed)
    with pytest.raises(ValueError):
        module.publish(str(path), str(output))
    assert not output.exists() and (old / "compiled.json").read_bytes() == canonical(
        module.compile_member(c[0], **c[1])
    )


@pytest.mark.parametrize("stage", ["file", "parent"])
def test_existing_atomic_export_fsync_failure_and_restart_preserve_originals(
    declaration, tmp_path, monkeypatch, stage
):
    c = case(declaration)
    path = private_template(tmp_path, c)
    output = tmp_path / "compiled.json"
    original = os.fsync
    calls = 0

    def fail(fd):
        nonlocal calls
        calls += 1
        if calls == (1 if stage == "file" else 2):
            raise OSError("TEST disk failure")
        return original(fd)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", fail)
        with pytest.raises(OSError):
            module.publish(str(path), str(output))
    assert not list(tmp_path.glob(".node-export-*"))
    if stage == "file":
        assert not output.exists()
    else:
        before = file_identity(output.stat())
        expected = canonical(module.compile_member(c[0], **c[1]))
        assert output.read_bytes() == expected
        with pytest.raises(FileExistsError):
            module.publish(str(path), str(output))
        assert file_identity(output.stat()) == before and output.read_bytes() == expected


@pytest.mark.parametrize("bad", [None, False, [], "received input", {}])
def test_non_declaration_input_rejected_without_coercion(declaration, bad):
    _, args, *_ = case(declaration)
    with pytest.raises(ValueError):
        module.compile_member(bad, **args)


@pytest.mark.parametrize("argv", [["relative"], ["/caller", "x" * 32768], ["/caller", "\ud800"]])
def test_legacy_bound_readonly_Unknown_does_not_require_NEW_caller_policy(
    declaration, tmp_path, monkeypatch, argv
):
    from gpu_platform_agent import runtime_cri_peer
    from gpu_platform_agent import runtime_gpu_host_runtime as runtime
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal

    value = deepcopy(declaration)
    value["caller"]["argv_prefix"] = argv
    # Same legacy bound shape can still inspect its signed original Unknown;
    # this is not admission and never calls the original native dispatcher.
    assert canonical(inputs(value)) == canonical(value)
    envelope = startup(tmp_path, value)
    writer = S1InstallJournal(**envelope["journal"])
    assert writer.begin_create(writer.items[0]) == "IntentDurable"
    before = writer.durable_status()
    assert before["unknown_request_outcome"]
    writer.close()
    original = tmp_path / "install" / "s1-install.sqlite"
    retained = original.read_bytes()
    monkeypatch.setattr(
        runtime_cri_peer, "_caller_policy", lambda *_: pytest.fail("NEW caller gate")
    )
    monkeypatch.setattr(
        runtime, "_validate_launch_envelope", lambda *_: pytest.fail("NEW launch gate")
    )
    for _ in range(2):
        reader, manager, host, _ = runtime._configured(envelope, readonly=True)
        try:
            assert reader.durable_status() == before and manager is host is None
        finally:
            reader.close()
    assert original.read_bytes() == retained
