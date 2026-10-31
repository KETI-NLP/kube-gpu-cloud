"""Real local FDs/inodes; Pod, central, scratch TMPFS/group and native are TEST."""

import base64
import hashlib
import json
import os
import shutil
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from types import SimpleNamespace

import pytest
import test_runtime_gpu_oci_source as source_f
from gpu_platform_agent import gpu_device_spec
from gpu_platform_agent import runtime_cri_bundle as handoff
from gpu_platform_agent import runtime_member_compile as compiler
from gpu_platform_agent import runtime_pod_mounts as module
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution, _rpc_policy
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.runtime_sandbox_cni import OriginalSandboxCNI
from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation
from gpu_platform_agent.runtime_termination_mount import OriginalTerminationMount
from gpu_platform_agent.scoped_runc import DirectoryPin
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_wire import bind_create_template, message
from test_runtime_member_program_fields import case
from test_runtime_native_mount_inputs import pending
from test_runtime_termination_mount import leaf_for

target = source_f.target
elf = source_f.elf
native_setup = source_f.native_setup
native_os = source_f.native_os
head = source_f.head
handler_setup = source_f.handler_setup
gpu_setup = source_f.gpu_setup
image_native = source_f.image_native
inputs = source_f.inputs
source = source_f.source


def context(tmp_path, monkeypatch, e=None):
    flags = dict(live=True, central=True)
    if e is None:
        e = object.__new__(OriginalGPUHostExecution)
        e.target = case(1)["target"]
        e.value = dict(rpc=dict(pod_name="original-pod"), gpu=dict(mounts=[]))
        e.sandbox_target = SimpleNamespace(container_id="e" * 64)
        e.preparation = object.__new__(OriginalSandboxMemberPreparation)
        e.network = object.__new__(OriginalSandboxCNI)
        e.network.bound_path = lambda cid: (
            "/TEST/netns" if cid == "e" * 64 else pytest.fail("foreign CNI")
        )

        def old_current():
            return None

        sandbox = message("RunPodSandboxRequest")()
        sandbox.runtime_handler = e.target.binding.runtime_class.handler
        sandbox.config.metadata.name = "original-pod"
        sandbox.config.metadata.namespace = e.target.binding.namespace.name
        sandbox.config.metadata.uid = e.target.pod_uid
        create = message("CreateContainerRequest")()
    else:
        old_current = e.current
        sandbox = message("RunPodSandboxRequest").FromString(e.sandbox_wire())
        create = message("CreateContainerRequest").FromString(e.create_template())
    sandbox.config.hostname = e.value["rpc"]["pod_name"]
    sandbox.config.dns_config.servers[:] = ["10.0.0.10"]
    sandbox.config.dns_config.searches[:] = [e.target.binding.namespace.name + ".svc.cluster.local"]
    sandbox.config.dns_config.options[:] = ["ndots:5"]
    e.sandbox_wire = lambda: sandbox.SerializeToString(deterministic=True)
    roots = tmp_path / "pods"
    roots.mkdir(mode=0o750)
    info = roots.stat()
    termination_policy = dict(
        profile="gpu-platform-current-kubelet-termination-file/v1",
        pods_directory=str(roots),
        pods_directory_pin=dict(
            device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode
        ),
    )
    leaf = leaf_for(roots, e.target.pod_uid)
    root = roots / e.target.pod_uid
    scratch = root / "volumes/kubernetes.io~empty-dir/scratch"
    scratch.mkdir(parents=True)
    scratch.chmod(0o2770)
    hosts = root / "etc-hosts"
    hosts.write_bytes(b"127.0.0.1 localhost\n")
    hosts.chmod(0o644)
    for path in ("/tmp", "/etc/hosts", "/dev/termination-log"):
        for i in reversed(range(len(create.config.mounts))):
            if create.config.mounts[i].container_path == path:
                del create.config.mounts[i]
    create.config.mounts.add(container_path="/tmp", host_path=str(scratch))
    create.config.mounts.add(container_path="/etc/hosts", host_path=str(hosts))
    create.config.mounts.add(container_path="/dev/termination-log", host_path=str(leaf))
    create.sandbox_config.CopyFrom(sandbox.config)
    create.ClearField("pod_sandbox_id")
    template = create.SerializeToString(deterministic=True)
    if hasattr(e, "gpu_lease"):
        client = e.gpu_lease._create_rpc
        client.request = bind_create_template(
            template,
            sandbox_id=e.sandbox_target.container_id,
            **_rpc_policy(e.target, e.sandbox_wire()),
        )
        client.request_sha256 = hashlib.sha256(client.request).hexdigest()
        client.sandbox_request = e.sandbox_wire()
        request = client.request
    else:
        create.pod_sandbox_id = e.sandbox_target.container_id
        request = create.SerializeToString(deterministic=True)
    e.create_template = lambda: template
    e.materialized_request, e.materialized_template = request, template
    e.termination_mount = OriginalTerminationMount(termination_policy, e.target.pod_uid, request)
    daemon = tmp_path / "daemon"
    daemon.mkdir(mode=0o700)
    files = daemon / "io.containerd.grpc.v1.cri/sandboxes" / e.sandbox_target.container_id
    files.mkdir(parents=True)
    dns, hostname = files / "resolv.conf", files / "hostname"
    dns.write_bytes(module.dns_bytes(sandbox.config.dns_config))
    hostname.write_bytes((sandbox.config.hostname + "\n").encode())
    dns.chmod(0o644)
    hostname.chmod(0o644)
    e.value["rpc"]["native_pod_mounts"] = dict(
        profile=module.PROFILE,
        daemon_root=str(daemon),
        daemon_root_pin=vars(DirectoryPin.capture(str(daemon))),
    )
    e.value["rpc"]["termination_mount"] = termination_policy
    pod = dict(
        apiVersion="v1",
        kind="Pod",
        metadata=dict(
            name=sandbox.config.hostname,
            namespace=e.target.binding.namespace.name,
            uid=e.target.pod_uid,
        ),
        spec=dict(
            securityContext=dict(fsGroup=e.target.binding.run_as_group),
            volumes=[dict(name="scratch", emptyDir=dict(medium="Memory", sizeLimit="64Mi"))],
            containers=[dict(name="engine", volumeMounts=[dict(name="scratch", mountPath="/tmp")])],
        ),
    )
    e.preparation.observed_pod = lambda _: canonical(pod)
    raw = canonical(e.value)

    def current():
        assert flags["live"] and canonical(e.value) == raw, "TEST current loss"
        old_current()

    e._local = current
    e.preparation.current = lambda: (
        current(),
        flags["central"] or pytest.fail("TEST central revoked"),
    )
    real_stat = os.fstat
    scratch_inode = scratch.stat().st_ino

    def fstat(fd):
        s = real_stat(fd)
        if s.st_ino != scratch_inode:
            return s
        return SimpleNamespace(
            **{k: getattr(s, k) for k in dir(s) if k.startswith("st_")}
            | {"st_gid": e.target.binding.run_as_group}
        )

    monkeypatch.setattr(module.os, "fstat", fstat)
    monkeypatch.setattr(module, "_filesystem", lambda _: 0x01021994)
    e.pod_mounts = None
    return dict(
        e=e,
        flags=flags,
        pod=pod,
        scratch=scratch,
        hosts=hosts,
        leaf=leaf,
        dns=dns,
        hostname=hostname,
        daemon=daemon,
        roots=roots,
    )


@pytest.fixture
def held(tmp_path, monkeypatch):
    c = context(tmp_path, monkeypatch)
    c["e"].pod_mounts = module.OriginalPodMounts(c["e"])
    try:
        yield c
    finally:
        c["e"].pod_mounts.close()
        c["e"].termination_mount.close()


def test_qualified_real_FDs_not_a_global_writable_exception(held):
    e = held["e"]
    m = e.pod_mounts
    values = m.compose(e.value["gpu"]["mounts"])
    assert len(values) == 5 and {v["destination"] for v in values} == module.DESTINATIONS
    for path in (held["scratch"], held["leaf"]):
        with pytest.raises(ValueError):
            provision.source_pin(str(path))
        assert provision.mount_source_pin(str(path), m)
    other = held["roots"] / "foreign-writable"
    other.write_bytes(b"TEST unrelated")
    other.chmod(0o666)
    with pytest.raises(ValueError):
        provision.mount_source_pin(str(other), m)
    held["leaf"].write_bytes(b"TEST application appends normally")
    (held["scratch"] / "TEST-user-file").write_bytes(b"TEST normal writable scratch")
    m.current()
    assert all(
        v["options"][-1] == ("rw" if v["destination"] in {"/tmp", "/dev/termination-log"} else "ro")
        for v in values
    )


@pytest.mark.parametrize("name", ["scratch", "hosts", "leaf", "dns", "hostname"])
def test_missing_name_denies_creation_but_can_close_own_FDs(held, name):
    m = held["e"].pod_mounts
    path = held[name]
    path.rename(path.with_name(path.name + "-retained"))
    with pytest.raises((ValueError, OSError)):
        m.current()
    descriptors = [r[3] for r in m.files if r[0] != "/dev/termination-log"]
    borrowed = held["e"].termination_mount.fd
    m.close()
    for fd in descriptors:
        with pytest.raises(OSError):
            os.fstat(fd)
    os.fstat(borrowed)


@pytest.mark.parametrize("name", ["dns", "hostname"])
def test_sandbox_text_is_exact_original_request_not_host_resolver(held, name):
    held[name].write_bytes(b"TEST changed resolver/hostname\n")
    with pytest.raises(ValueError):
        held["e"].pod_mounts.current()


@pytest.mark.parametrize(
    "fault", ["mode", "alias", "base", "future-target", "current", "Pod", "CID"]
)
def test_loss_never_rebases_original_mount_policy(held, fault):
    e = held["e"]
    if fault == "mode":
        held["scratch"].chmod(0o777)
    elif fault == "alias":
        e.pod_mounts.files = tuple(reversed(e.pod_mounts.files))
        with pytest.raises(ValueError):
            e.pod_mounts.current()
        e.pod_mounts.files = tuple(reversed(e.pod_mounts.files))
        return
    elif fault == "base":
        with pytest.raises(ValueError):
            e.pod_mounts.compose([dict(destination="/tmp")])
        return
    elif fault == "future-target":
        with pytest.raises(ValueError):
            e.pod_mounts.check(
                replace(e.target, generation=e.target.generation + 1), e.pod_mounts.compose([])
            )
        return
    elif fault == "current":
        held["flags"]["live"] = False
    elif fault == "Pod":
        held["pod"]["spec"]["foreign"] = "TEST drift"
    else:
        e.sandbox_target.container_id = "f" * 64
    with pytest.raises((ValueError, AssertionError)):
        e.pod_mounts.current()


def test_32_competitors_keep_borrowed_inode_and_detached_lists(held):
    e = held["e"]
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lambda _: e.pod_mounts.compose([]), range(32)))
    assert len({canonical(v) for v in rows}) == 1 and len({id(v) for v in rows}) == 32
    rows[0][0]["source"] = "/TEST/foreign"
    assert rows[1][0]["source"] != "/TEST/foreign"
    e.termination_mount.current()


def test_actual_fork_cannot_reopen_or_dispose_parent_mounts(held):
    m = held["e"].pod_mounts
    child = os.fork()
    if child == 0:
        try:
            for action in (m.current, m.close):
                try:
                    action()
                except ValueError:
                    continue
                os._exit(1)
            os._exit(0)
        except BaseException:
            os._exit(2)
    assert os.waitpid(child, 0)[1] == 0
    m.current()


def test_original_GPU_producer_uses_same_qualified_files_without_policy_mutation(
    source, tmp_path, monkeypatch
):
    plan, producer, e, _, args, _ = source
    context(tmp_path, monkeypatch, e)
    before = canonical(e.value["gpu"])
    e.pod_mounts = module.OriginalPodMounts(e)
    try:
        args = (*args[:-1], dict(request_sha256=e.gpu_lease._create_rpc.request_sha256))
        result = plan.original_oci(*args)
        body = json.loads(base64.b64decode(result["original_oci"]))
        assert body["hostname"] == e.pod_mounts.hostname
        assert {m["destination"] for m in body["mounts"]} >= module.DESTINATIONS
        assert body["mounts"] == producer.mount_inputs(e.target, e.value["gpu"]["mounts"])["mounts"]
        assert canonical(e.value["gpu"]) == before and "hooks" not in body
        assert plan.target is plan.member is plan.receipt is None and not plan.attempted
    finally:
        e.pod_mounts.close()
        e.termination_mount.close()


@pytest.mark.parametrize("fault", [None, "hostname", "foreign-owner", "mount-drift"])
def test_original_handoff_retains_same_FDs_and_original_OCI(
    source, inputs, tmp_path, monkeypatch, fault
):
    """Real local producer/bundle/FDs; central/CNI/lease are explicit TEST ports."""
    plan, _producer, e, _, args, _ = source
    context(tmp_path, monkeypatch, e)
    e.pod_mounts = module.OriginalPodMounts(e)
    try:
        args = (*args[:-1], dict(request_sha256=e.gpu_lease._create_rpc.request_sha256))
        result = plan.original_oci(*args)
        target, intent = plan._derive(dict(container_id=args[0]))
        kw = inputs[1]
        image = kw["image"]
        bundle = tmp_path / "qualified-original-bundle"
        bundle.mkdir(mode=0o700)
        shutil.move(image.root, bundle / "rootfs")
        image = replace(image, root=str(bundle / "rootfs"))
        body = json.loads(base64.b64decode(result["original_oci"]))
        if fault == "hostname":
            body["hostname"] = "foreign-host"
        raw = canonical(body)
        path = bundle / "config.json"
        path.write_bytes(raw)
        path.chmod(0o644)
        original_inode = path.stat().st_ino
        e.network.application_path = lambda _target, _member: kw["network_namespace"]
        monkeypatch.setattr(handoff, "network_pin", provision.network_pin)  # TEST netns only.
        bound = []
        monkeypatch.setattr(
            OriginalGPUPlanCreationLease, "bind_bundle", lambda _, p: bound.append(p)
        )
        mounts = e.pod_mounts.compose(e.value["gpu"]["mounts"])
        options = dict(
            creation_lease=e.gpu_lease,
            program=ServingProgram.prepare(
                target,
                kw["program"].draft,
                options_sha256=kw["program"].options_sha256,
                runtime_environment=e.value["gpu"]["runtime_environment"],
            ),
            image=image,
            allocation=intent,
            mapping=e.gpu.assembly.handoff["mapping"],
            mounts=mounts,
            network_namespace=e.network,
            network_membership=None,
            api=e.upstream,
            directory=str(bundle),
            directory_pin=DirectoryPin.capture(str(bundle)),
            expected_spec_sha256=hashlib.sha256(raw).hexdigest(),
            anchor_sha256=kw["anchor_sha256"],
            gpu_managed=True,
            pod_mounts=e.pod_mounts,
        )
        # Existing device provider is TEST; source fixture changes boot/scope
        # to the real local pidfd kernel while device metadata stays synthetic.
        monkeypatch.setattr(
            gpu_device_spec,
            "capture_mapping",
            lambda scope, binary, sha: (
                options["mapping"]
                if (scope, binary, sha)
                == (
                    options["mapping"].scope,
                    options["mapping"].binary,
                    options["mapping"].binary_sha256,
                )
                else pytest.fail("foreign TEST mapping")
            ),
        )
        if fault == "foreign-owner":
            options["api"] = object()
        elif fault == "mount-drift":
            options["mounts"] = mounts[:-1]
        if fault is not None:
            with pytest.raises(provision.ProvisionError):
                handoff.handoff_bundle(target, **options)
            assert not bound and path.stat().st_mode & 0o777 == 0o644
            return
        try:
            prepared = handoff.handoff_bundle(target, **options)
        except provision.ProvisionError as error:
            cause = error.__context__
            locations = []
            while cause is not None:
                locations.extend(traceback.extract_tb(cause.__traceback__))
                cause = cause.__context__
            pytest.fail(str(locations))
        assert prepared.pod_mounts is e.pod_mounts and bound == [prepared]
        assert prepared.current() is prepared
        assert path.read_bytes() == raw and path.stat().st_ino == original_inode
        assert path.stat().st_mode & 0o777 == 0o600
        body["hostname"] = "foreign-host"
        path.write_bytes(canonical(body))
        with pytest.raises(provision.ProvisionError):
            prepared.current()
    finally:
        e.pod_mounts.close()
        e.termination_mount.close()


@pytest.mark.parametrize(
    "fault", ["source", "missing", "duplicate", "tmpfs", "hardlink", "symlink", "root"]
)
def test_capture_failure_closes_only_own_descriptors(tmp_path, monkeypatch, fault):
    c = context(tmp_path, monkeypatch)
    e = c["e"]
    if fault in {"source", "missing", "duplicate"}:
        request = message("CreateContainerRequest").FromString(e.materialized_request)
        if fault == "source":
            request.config.mounts[0].host_path = "/TEST/foreign"
        elif fault == "missing":
            del request.config.mounts[0]
        else:
            request.config.mounts.add().CopyFrom(request.config.mounts[0])
        e.materialized_request = request.SerializeToString(deterministic=True)
    elif fault == "tmpfs":
        monkeypatch.setattr(module, "_filesystem", lambda _: 0xEF53)
    elif fault == "hardlink":
        os.link(c["dns"], c["dns"].with_name("TEST-other-link"))
    elif fault == "symlink":
        c["hosts"].unlink()
        c["hosts"].symlink_to(c["dns"])
    else:
        c["daemon"].chmod(0o755)
    before = set(os.listdir("/proc/self/fd"))
    try:
        with pytest.raises((ValueError, OSError)):
            module.OriginalPodMounts(e)
        assert set(os.listdir("/proc/self/fd")) == before
        e.termination_mount.current()
    finally:
        e.termination_mount.close()


def test_hardlink_after_capture_denies_use_not_metadata_close(held):
    m = held["e"].pod_mounts
    os.link(held["dns"], held["dns"].with_name("TEST-second-link"))
    with pytest.raises(ValueError):
        m.current()
    m.close()


@pytest.mark.parametrize("closed", [False, True])
def test_original_execution_never_recaptures_a_replacement(held, closed):
    e = held["e"]
    if closed:
        e.pod_mounts.close()
    with pytest.raises(ValueError):
        module.OriginalPodMounts(e)
    if closed:
        with pytest.raises(ValueError):
            e.pod_mounts.current()


@pytest.mark.parametrize(
    "fault", ["profile", "extra", "root", "pin", "owner", "mode", "config-root"]
)
def test_explicit_recipe_preflight_before_member_or_IO(monkeypatch, fault):
    c = case()
    doc, _ = pending(c)
    policy = dict(
        profile=module.PROFILE,
        daemon_root="/TEST/original-cache",
        daemon_root_pin=dict(device=1, inode=2, owner=os.getuid(), mode=0o40700),
    )
    doc["execution"]["rpc"]["native_pod_mounts"] = policy
    raw = base64.b64decode(doc["runtime_config_base64"])
    doc["runtime_config_base64"] = base64.b64encode(
        b'root = "/TEST/original-cache"\n' + raw
    ).decode()
    compiler.prepare_template(doc)
    if fault == "profile":
        policy["profile"] = "foreign"
    elif fault == "extra":
        policy["adopt"] = True
    elif fault == "root":
        policy["daemon_root"] += "/../foreign"
    elif fault == "pin":
        policy["daemon_root_pin"]["inode"] = 0
    elif fault == "owner":
        policy["daemon_root_pin"]["owner"] = os.getuid() + 20000
    elif fault == "mode":
        policy["daemon_root_pin"]["mode"] |= 0o020
    else:
        policy["daemon_root"] = "/TEST/other-cache"
    before = canonical(doc)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("host IO"))
    with pytest.raises((ValueError, KeyError)):
        compiler.prepare_template(doc)
    assert canonical(doc) == before
