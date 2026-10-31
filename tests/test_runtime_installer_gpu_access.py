"""TEST Pod/API device requests; real local child pipes, not GPU authority."""

# ruff: noqa: F811
import copy
from uuid import uuid4

import pytest
from test_runtime_installer_transport import factory  # noqa: F401

from scripts import runtime_installer_gpu_access as m
from scripts.runtime_installer_transport import OriginalInstallerTransport

GPU = "GPU-11111111-1111-4111-8111-111111111111"


def klass():
    return dict(
        apiVersion="node.k8s.io/v1",
        kind="RuntimeClass",
        metadata=dict(name="nvidia", uid=str(uuid4())),
        handler="nvidia",
    )


def pod():
    return dict(
        apiVersion="v1",
        kind="Pod",
        metadata=dict(name="test-holder", namespace="test-system"),
        spec=dict(
            nodeName="test-node",
            hostPID=True,
            automountServiceAccountToken=False,
            restartPolicy="Never",
            securityContext=dict(runAsUser=0, runAsGroup=0),
            containers=[
                dict(
                    name="installer",
                    image="TEST-only",
                    command=["TEST-no-real-GPU"],
                    resources=dict(limits=dict(cpu="1", memory="1Gi")),
                    securityContext=dict(
                        privileged=False,
                        allowPrivilegeEscalation=False,
                        readOnlyRootFilesystem=True,
                        appArmorProfile=dict(type="Unconfined"),
                        seccompProfile=dict(type="RuntimeDefault"),
                        capabilities=dict(drop=["ALL"], add=sorted(m.CAPS)),
                    ),
                    volumeMounts=[
                        dict(
                            name="stage",
                            mountPath="/host/var/lib/gpu-platform/runtime-first-stage-test",
                        ),
                        dict(name="host", mountPath="/host", readOnly=True),
                        dict(name="parent", mountPath="/host/var/lib/gpu-platform"),
                    ],
                )
            ],
            volumes=[
                dict(name="stage", emptyDir=dict(medium="Memory", sizeLimit="256Mi")),
                dict(name="host", hostPath=dict(path="/", type="Directory")),
                dict(name="parent", hostPath=dict(path="/var/lib/gpu-platform", type="Directory")),
            ],
        ),
    )


@pytest.mark.parametrize("native", [False, True])
def test_plan_changes_only_explicit_device_request_and_preserves_original_boundaries(native):
    original = pod()
    row = klass()
    if native:
        original["spec"]["containers"][0]["securityContext"]["capabilities"]["add"] = sorted(
            m.NATIVE_CAPS
        )
    before = copy.deepcopy(original)
    result = m.plan(original, row, GPU)
    assert original == before and result is not original
    assert result["spec"]["runtimeClassName"] == "nvidia"
    m.readback(result, row)
    assert m.plan(result, row, GPU) == result
    stripped = copy.deepcopy(result)
    stripped["metadata"].pop("annotations")
    stripped["spec"].pop("runtimeClassName")
    stripped["spec"]["containers"][0].pop("env")
    assert stripped == original
    assert all(
        not k.startswith("nvidia.com/")
        for k in result["spec"]["containers"][0]["resources"]["limits"]
    )


@pytest.mark.parametrize(
    "gpu",
    [
        None,
        True,
        "all",
        "0",
        "GPU-0",
        GPU + ",GPU-22222222-2222-4222-8222-222222222222",
        GPU + " ",
        GPU.replace("11111111", "AAAAAAAA"),
    ],
)
def test_no_wildcard_index_or_truthy_GPU_selector(gpu):
    with pytest.raises(ValueError):
        m.plan(pod(), klass(), gpu)


@pytest.mark.parametrize(
    "fault", ["uid", "deleted", "name", "handler", "namespace", "scheduling", "overhead", "api"]
)
def test_class_replacement_or_unsupported_admission_never_becomes_a_plan(fault):
    row = klass()
    if fault == "uid":
        row["metadata"]["uid"] = "TEST-not-uuid"
    elif fault == "deleted":
        row["metadata"]["deletionTimestamp"] = "TEST"
    elif fault == "name":
        row["metadata"]["name"] = "nvidia-legacy"
    elif fault == "handler":
        row["handler"] = "runc"
    elif fault == "namespace":
        row["metadata"]["namespace"] = "foreign"
    elif fault in {"scheduling", "overhead"}:
        row[fault] = {"TEST": "not-reviewed"}
    else:
        row["apiVersion"] = "TEST"
    with pytest.raises(ValueError):
        m.plan(pod(), row, GPU)


@pytest.mark.parametrize(
    "fault",
    [
        "privileged",
        "escalate",
        "rwroot",
        "hostnet",
        "hostipc",
        "token",
        "restart",
        "init",
        "extra-cap",
        "duplicates",
        "drop",
        "resource",
        "request",
        "runtime",
        "visible",
        "capability",
    ],
)
def test_unsupported_or_already_claimed_envelope_is_not_silently_rewritten(fault):
    original = pod()
    spec = original["spec"]
    c = spec["containers"][0]
    security = c["securityContext"]
    if fault == "privileged":
        security["privileged"] = True
    elif fault == "escalate":
        security["allowPrivilegeEscalation"] = True
    elif fault == "rwroot":
        security["readOnlyRootFilesystem"] = False
    elif fault == "hostnet":
        spec["hostNetwork"] = True
    elif fault == "hostipc":
        spec["hostIPC"] = True
    elif fault == "token":
        spec["automountServiceAccountToken"] = True
    elif fault == "restart":
        spec["restartPolicy"] = "Always"
    elif fault == "init":
        spec["initContainers"] = [dict(name="foreign")]
    elif fault == "extra-cap":
        security["capabilities"]["add"].append("BPF")
    elif fault == "duplicates":
        security["capabilities"]["add"].append("SYS_ADMIN")
    elif fault == "drop":
        security["capabilities"]["drop"] = []
    elif fault == "resource":
        c["resources"]["limits"]["nvidia.com/gpu"] = "1"
    elif fault == "request":
        c["resources"]["requests"] = {"nvidia.com/gpu": "1"}
    elif fault == "runtime":
        spec["runtimeClassName"] = "runc"
    else:
        c["env"] = [
            dict(
                name="NVIDIA_VISIBLE_DEVICES"
                if fault == "visible"
                else "NVIDIA_DRIVER_CAPABILITIES",
                value="all",
            )
        ]
    before = copy.deepcopy(original)
    with pytest.raises(ValueError):
        m.plan(original, klass(), GPU)
    assert original == before


@pytest.mark.parametrize(
    "fault", ["profile", "uuid", "class", "runtime", "visible", "caps", "duplicate", "valueFrom"]
)
def test_marker_is_request_identity_not_a_bypass_for_modified_readback(fault):
    row = klass()
    value = m.plan(pod(), row, GPU)
    annotations = value["metadata"]["annotations"]
    c = value["spec"]["containers"][0]
    if fault == "profile":
        annotations[m.MARK] = "TEST"
    elif fault == "uuid":
        annotations[m.DEVICE] = "GPU-not-uuid"
    elif fault == "class":
        annotations[m.CLASS] = str(uuid4())
    elif fault == "runtime":
        value["spec"]["runtimeClassName"] = "runc"
    elif fault == "visible":
        c["env"][0]["value"] = "all"
    elif fault == "caps":
        c["env"][1]["value"] = "all"
    elif fault == "duplicate":
        c["env"].append(copy.deepcopy(c["env"][0]))
    else:
        c["env"][0] = dict(
            name="NVIDIA_VISIBLE_DEVICES", valueFrom=dict(secretKeyRef=dict(name="TEST"))
        )
    with pytest.raises(ValueError):
        m.readback(value, row)


@pytest.mark.parametrize(
    "name",
    [
        "NVIDIA_MIG_CONFIG_DEVICES",
        "NVIDIA_MIG_MONITOR_DEVICES",
        "NVIDIA_IMEX_CHANNELS",
        "NVIDIA_DISABLE_REQUIRE",
        "NVIDIA_REQUIRE_CUDA",
        "NVIDIA_UNREVIEWED_OPTION",
    ],
)
def test_unreviewed_vendor_controls_cannot_activate_with_the_selected_runtime(name):
    original = pod()
    row = klass()
    original["spec"]["containers"][0]["env"] = [dict(name=name, value="all")]
    before = copy.deepcopy(original)
    with pytest.raises(ValueError):
        m.plan(original, row, GPU)
    assert original == before
    selected = m.plan(pod(), row, GPU)
    selected["spec"]["containers"][0]["env"].append(dict(name=name, value="all"))
    with pytest.raises(ValueError):
        m.readback(selected, row)


def test_native_parent_names_exactly_match_existing_GPU_and_image_envelope():
    from gpu_platform_agent.runtime_daemon_process import NATIVE_IMAGES, execution_capabilities
    from gpu_platform_agent.runtime_gpu_current import GPU_ADMISSION_CAPS

    bits = {
        "CHOWN": 0,
        "DAC_OVERRIDE": 1,
        "FOWNER": 3,
        "FSETID": 4,
        "KILL": 5,
        "SETGID": 6,
        "SETUID": 7,
        "SETPCAP": 8,
        "NET_ADMIN": 12,
        "NET_RAW": 13,
        "SYS_CHROOT": 18,
        "SYS_PTRACE": 19,
        "SYS_ADMIN": 21,
        "MKNOD": 27,
    }
    assert len(m.NATIVE_CAPS) == 14 and m.NATIVE_CAPS == bits.keys()
    assert sum(1 << bits[n] for n in m.NATIVE_CAPS) == (
        GPU_ADMISSION_CAPS | execution_capabilities(NATIVE_IMAGES)
    )
    assert "SETFCAP" not in m.NATIVE_CAPS and "BPF" not in m.NATIVE_CAPS


@pytest.mark.parametrize("missing", sorted(m.NATIVE_CAPS))
def test_native_missing_capability_is_not_a_declaration_or_automatic_plan_rewrite(missing):
    original = pod()
    original["spec"]["containers"][0]["securityContext"]["capabilities"]["add"] = sorted(
        m.NATIVE_CAPS - {missing}
    )
    before = copy.deepcopy(original)
    with pytest.raises(ValueError):
        m.plan(original, klass(), GPU)
    assert original == before


def test_inspection_only_device_plan_is_valid_but_not_native_bootstrap_permission():
    row = klass()
    value = m.plan(pod(), row, GPU)
    before = copy.deepcopy(value)
    m.readback(value, row)
    with pytest.raises(ValueError):
        m.native_readback(value, row)
    assert value == before


def transport(factory):
    old, row, events, expected = factory()
    rc = klass()
    native = pod()
    native["spec"]["containers"][0]["securityContext"]["capabilities"]["add"] = sorted(
        m.NATIVE_CAPS
    )
    planned = m.plan(native, rc, GPU)
    row["spec"] = copy.deepcopy(planned["spec"])
    row["metadata"].update(planned["metadata"])
    holder = dict(old.holder, object=planned)

    def current_class():
        events.append("RuntimeClassGET")
        return copy.deepcopy(rc)

    args = (
        old.base,
        old.pass_fds,
        holder,
        old.read_current,
        old.check_exec,
        old.prefix,
        old.directory.parent / str(uuid4()),
    )
    return old, row, events, expected, rc, args, current_class


@pytest.mark.parametrize("fault", ["inspection-only", "old13", "extra", "duplicate"])
def test_native_transport_rejects_incomplete_or_broader_declared_caps_before_any_child(
    factory, fault
):
    _, row, events, expected, _, args, reader = transport(factory)
    selected = args[2]["object"]
    caps = selected["spec"]["containers"][0]["securityContext"]["capabilities"]
    if fault == "inspection-only":
        caps["add"] = sorted(m.CAPS)
    elif fault == "old13":
        caps["add"].remove("FSETID")
    elif fault == "extra":
        caps["add"].append("SETFCAP")
    else:
        caps["add"].append("FSETID")
    row["spec"] = copy.deepcopy(selected["spec"])
    value = OriginalInstallerTransport(*args, read_gpu_runtime_class=reader)
    with pytest.raises(ValueError):
        value.launch_once(lambda: None, expected)
    assert value.child is value.startup is None and not value.attempted
    assert not (value.directory / "launch-intent.json").exists()
    assert events == ["GET", "RuntimeClassGET"]


def test_planned_transport_requires_explicit_current_class_reader_before_any_effect(factory):
    *_, args, _ = transport(factory)
    with pytest.raises(ValueError):
        OriginalInstallerTransport(*args)
    assert not args[-1].exists()


@pytest.mark.parametrize("fault", ["uid", "handler", "deleted", "callback", "SSAR-race"])
def test_changed_runtime_class_or_reader_rejected_before_Popen_or_intent(factory, fault):
    _, _, events, expected, rc, args, reader = transport(factory)
    value = OriginalInstallerTransport(*args, read_gpu_runtime_class=reader)
    if fault == "uid":
        rc["metadata"]["uid"] = str(uuid4())
    elif fault == "handler":
        rc["handler"] = "runc"
    elif fault == "deleted":
        rc["metadata"]["deletionTimestamp"] = "TEST"
    elif fault == "callback":
        value.read_gpu_runtime_class = lambda: rc
    else:
        access = value.check_exec

        def changed():
            rc["metadata"]["uid"] = str(uuid4())
            return access()

        value.check_exec = changed
        value.pin = value._policy()  # TEST trusted SSAR hook.
    with pytest.raises(ValueError):
        value.launch_once(lambda: None, expected)
    assert value.child is None and not value.attempted
    assert not (value.directory / "launch-intent.json").exists()
    assert "GET" in events or fault == "callback"


def test_class_gets_bracket_SSAR_then_same_original_child_is_not_restarted(factory):
    old, _, events, expected, _, args, reader = transport(factory)
    value = OriginalInstallerTransport(*args, read_gpu_runtime_class=reader)
    try:
        startup = value.launch_once(lambda: None, expected)
        assert startup.port.child is value.child and value.child.poll() is None
        assert events == ["GET", "RuntimeClassGET", "SSAR", "GET", "RuntimeClassGET"]
        with pytest.raises(ValueError):
            value.launch_once(lambda: None, expected)
        assert old.child is None and value.child.poll() is None
    finally:
        if value.child is not None:
            value.child.stdin.close()
            value.child.wait(timeout=5)
            value.child.stdout.close()
