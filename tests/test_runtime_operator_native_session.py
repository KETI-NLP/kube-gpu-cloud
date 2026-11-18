"""Local CPU pipes with synthetic S1 replies and real ephemeral certificates."""

import hashlib
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from gpu_platform_contracts.serving_placements import ServingPlacementProfile
from gpu_platform_contracts.workload_bindings import ObjectRef
from test_author_original_native_template import authoring as authoring
from test_author_original_native_template import root_pins
from test_prepare_original_native_inputs import now
from test_prepare_original_native_inputs import preparation as preparation
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_operating_member_path import planned as planned
from test_runtime_operator_native_pair_owner import rows as rows

from scripts import author_original_native_template as author
from scripts import runtime_operator_native_session as module
from scripts import runtime_ssh_installer_transport as ssh
from scripts.runtime_operator_execution_current import ExecutionCurrent
from scripts.runtime_original_installer_startup import OriginalInstallerStartup
from scripts.runtime_sudo_authentication import markers

PEER = """
import hashlib,json,os,sys,time
def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
os.write(2,bytes.fromhex(sys.argv[1]))
assert sys.stdin.buffer.readline()==b'TEST-password\\n'
os.write(1,bytes.fromhex(sys.argv[2]))
if not sys.stdin.buffer.readline():sys.exit(0)
v=json.loads(sys.stdin.buffer.readline())
assert v['native_token']=='TEST-native'
assert v['operating_tls']['hostname']=='original-operating-'+v['target']['node']+'.local'
t=v['target']
j=dict(directory='/TEST/private/'+v['attempt_id'],attempt_id=v['attempt_id'],host_bootstrap=dict(target=t))
def peer(pid):
    return dict(pid=pid,parent_pid=1 if pid!=1 else 0,start_ticks=pid,boot_id=t['boot_id'],
        uid=0,gid=0,executable_sha256='a'*64,cgroup='/',namespaces=[[1,2],[3,4],[5,6]])
r=dict(actor=peer(120),init=peer(1),kubelet=peer(121),primary=peer(122),startup=dict(journal=j),
    original_route_prepared_before_reserve=True,original_child_images_prepared_before_reserve=True,
    native_kubernetes={k:v['template']['execution']['kubernetes'][k] for k in ('cluster_uid','namespace','namespace_uid')},
    executor_subject=v['executor_subject'],prepared_template=v['template'],prepared_template_sha256=digest(v['template']),
    bootstrap_journal=dict(contract='runtime-first-pre-admission-s1-journal/v1',directory=j['directory'],
        directory_pin=dict(device=1,inode=2,owner=0,mode=16832),
        header_sha256=digest(dict(attempt_id=j['attempt_id'],manifest_digest=digest(j['host_bootstrap']),
            host_bootstrap=j['host_bootstrap'],**{k:t[k] for k in ('cluster_uid','node_uid','boot_id')})),
        event_head='a'*64,runtime_attempted=False,allocation_fence_release_accounting_authority=False))
print(json.dumps(dict(event='NativeExecutionBootstrapRetained',originals=r,originals_sha256=digest(r),
    same_private_FDs=True,originals_alive=True,prepared_before_reserve=True,
    bootstrap_journal_prepared=True,no_runtime_attempt=True,physical_or_settlement_authority=False)),flush=True)
sys.stdin.buffer.read()
"""


@pytest.fixture
def run(authoring, tmp_path, monkeypatch):
    from scripts.runtime_first_bootstrap_journal import PROFILE

    root_pins(authoring)
    boot_ca, native_ca = b"TEST-bootstrap-ca", b"TEST-native-ca"
    for node in authoring["nodes"].values():
        node["target"]["ca_sha256"] = hashlib.sha256(boot_ca).hexdigest()
        node["native"]["ca_sha256"] = hashlib.sha256(native_ca).hexdigest()
    started = now(authoring)
    prepared = author.author_pair(authoring, observed_at=started, remote_root=True)
    processes, issued, validity = [], [], [True]
    response = [
        module.BootstrapCredentials(
            boot_ca,
            "TEST-bootstrap",
            "TEST-operator",
            native_ca,
            "TEST-native",
            started + timedelta(minutes=5),
        )
    ]
    popen = subprocess.Popen

    def launch(_argv, **kwargs):
        transport = list(session._pair.transports.values())[-1]
        prompt, ready = markers(transport.sudo_token)
        code = PEER.replace("runtime-first-pre-admission-s1-journal/v1", PROFILE)
        child = popen([sys.executable, "-I", "-B", "-c", code, prompt.hex(), ready.hex()], **kwargs)
        processes.append(child)
        return child

    def issue(placement, executor):
        issued.append((placement.profile_id, executor.uid))
        return response[0]

    monkeypatch.setattr(ssh, "_spawn", launch)
    session = module.OriginalNativeOperatorSession(
        prepared,
        tmp_path / "session",
        management=SimpleNamespace(native_current=lambda row: True),
        check_execution=lambda placement, executor: validity[0],
        issue_credentials=issue,
        fresh_identity=lambda row: None,
        observer=SimpleNamespace(
            preflight=lambda: None,
            prepare=lambda: None,
            ready=lambda: False,
            advance_once=lambda uid: None,
        ),
        password_reader=lambda _: "TEST-password",
        clock=lambda: started,
    )
    yield SimpleNamespace(
        session=session, processes=processes, issued=issued, validity=validity, response=response
    )
    for child in processes:
        child.stdin.close()
        child.wait(timeout=5)
        child.stdout.close()
        child.stderr.close()


def auth(run):
    for _ in range(2):
        assert "authenticated_node" in run.session.terminal_step("authenticate")


def test_operator_real_pipes_issue_after_two_auth_and_retain_same_driver(run, tmp_path):
    with pytest.raises(ValueError):
        run.session.bootstrap_once()
    assert not run.issued
    auth(run)
    assert len(run.processes) == 2 and not run.issued
    assert run.session.terminal_step("bootstrap") == {"bootstrap_packets_sent": 2}
    with pytest.raises(ValueError):
        run.session.driver_for_admission()
    result = run.session.terminal_step("observe-s1")
    assert len(result["ready"]) == 2 and all(
        not result[k] for k in ("pending", "unsent", "uncertain")
    )
    driver = run.session.driver_for_admission()
    assert [startup.port.child for startup in driver.startups.values()] == run.processes
    assert not driver.admission_attempted
    with pytest.raises(ValueError):
        run.session.bootstrap_once()
    assert len(run.issued) == 1
    for path in (tmp_path / "session").rglob("*.json"):
        assert b"TEST-native" not in path.read_bytes()


@pytest.mark.parametrize("fault", ["revoked", "wrong-ca", "expired"])
def test_failed_current_or_credentials_cannot_send_or_reissue(run, fault):
    from dataclasses import replace

    auth(run)
    if fault == "revoked":
        run.validity[0] = False
    elif fault == "wrong-ca":
        run.response[0] = replace(run.response[0], native_ca=b"wrong")
    else:
        run.response[0] = replace(
            run.response[0], expires_at=run.response[0].expires_at - timedelta(minutes=6)
        )
    with pytest.raises(ValueError):
        run.session.bootstrap_once()
    run.validity[0] = True
    with pytest.raises(ValueError):
        run.session.bootstrap_once()
    assert len(run.issued) == (0 if fault == "revoked" else 1)
    assert all(not v.write_attempted for v in run.session._pair.startups.values())


def test_partial_send_retains_first_pipe_and_reports_uncertain_second(run, monkeypatch):
    auth(run)
    first, second = run.session._pair.startups.values()
    original_send = OriginalInstallerStartup.send

    def fail_second(startup, raw):
        if startup is second:
            startup.write_attempted = True
            raise TimeoutError("TEST second send")
        original_send(startup, raw)

    monkeypatch.setattr(OriginalInstallerStartup, "send", fail_second)
    with pytest.raises(ValueError, match="RejectedOrUncertain"):
        run.session.bootstrap_once()
    assert run.session.observe_s1_once() == dict(
        ready=[first.expected["node_uid"]],
        pending=[],
        unsent=[],
        uncertain=[second.expected["node_uid"]],
    )
    with pytest.raises(ValueError):
        run.session.driver_for_admission()
    with pytest.raises(ValueError):
        run.session.bootstrap_once()
    assert len(run.issued) == 1 and first.port.child is run.processes[0]


@pytest.mark.parametrize(
    "fault",
    [None, "absent", "expired-policy", "reserved", "generation", "scope-pin", "replaced-executor"],
)
def test_execution_current_checks_pinned_central_and_kubernetes_identity(authoring, fault):
    node = next(iter(authoring["nodes"].values()))
    start = datetime.now(UTC)
    node["placement"]["runtime"].update(
        issued_at=(start - timedelta(minutes=1)).isoformat(),
        expires_at=(start + timedelta(minutes=10)).isoformat(),
    )
    profile = ServingPlacementProfile.model_validate(node["placement"])
    executor = ObjectRef.model_validate(node["executor_service_account"])
    rt = profile.runtime
    draft = dict(
        id=str(profile.deployment_id),
        state="Draft",
        revision=profile.revision - 1,
        reservation_created=False,
        plan=dict(revision_sha256=rt.revision_sha256),
    )
    scope = dict(
        scope_id=str(rt.scope_id),
        cluster_uid=str(rt.cluster_uid),
        state="Ready",
        executor_service_account=executor.name,
        expires_at=rt.expires_at.isoformat(),
        objects=[
            dict(kind=kind, name=ref.name, state="Ready", observed_uid=str(ref.uid))
            for kind, ref in (("Namespace", rt.namespace), ("ServiceAccount", executor))
        ],
    )
    policy = dict(policy_sha256=rt.policy_sha256, policy=dict(expires_at=rt.expires_at.isoformat()))
    approval = dict(state="Approved", generation=2, profile=profile.model_dump(mode="json"))
    ns = "/api/v1/namespaces/" + rt.namespace.name
    account = ns + "/serviceaccounts/" + executor.name
    objects = {
        ns: dict(kind="Namespace", metadata=rt.namespace.model_dump(mode="json")),
        account: dict(
            kind="ServiceAccount",
            metadata=executor.model_dump(mode="json") | dict(namespace=rt.namespace.name),
        ),
    }
    if fault == "absent":
        scope["state"] = "Absent"
    elif fault == "expired-policy":
        policy["policy"]["expires_at"] = start.isoformat()
    elif fault == "reserved":
        draft["reservation_created"] = True
    elif fault == "generation":
        approval["generation"] = 3
    elif fault == "scope-pin":
        scope["objects"][1]["observed_uid"] = str(rt.namespace.uid)
    elif fault == "replaced-executor":
        objects[account]["metadata"]["uid"] = str(rt.namespace.uid)
    guard = ExecutionCurrent(
        SimpleNamespace(serving_deployment=lambda _: draft),
        SimpleNamespace(serving_scope=lambda *_: scope, user_workload_policy=lambda *_: policy),
        SimpleNamespace(user_serving_placement=lambda *_: approval),
        objects.__getitem__,
        generation=2,
    )
    if fault is None:
        assert guard(profile, executor) is True
    else:
        with pytest.raises(ValueError, match="NotCurrent"):
            guard(profile, executor)
