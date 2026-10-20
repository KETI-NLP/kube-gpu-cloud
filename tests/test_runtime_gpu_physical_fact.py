"""Real original journal/outbox/PG/mTLS; GPU/kernel/driver proofs are TEST.

No actual pilot physical authority, claim release or settlement is asserted.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
import test_runtime_gpu_fence_fact as fixtures
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_agent.runtime_gpu_driver import OriginalGPUDriverInventory
from gpu_platform_agent.runtime_gpu_physical_fact import (
    GPUPhysicalFactError,
    OriginalGPUPhysicalReleaseFactIssuer,
)
from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource
from gpu_platform_evidence import digest, generate
from gpu_platform_evidence import runtime_gpu_driver as driver_contract
from gpu_platform_evidence import runtime_gpu_physical_fact as contract
from test_release_outbox import Remote
from test_runtime_allocation_source import record
from test_runtime_allocation_source_install import current as registered_response
from test_runtime_gpu_infrastructure import declared as infrastructure_declaration
from test_user_serving_metering import metered_user  # noqa: F401

elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared
setup = fixtures.setup
certificates = fixtures.certificates
deadline_installed = fixtures.deadline_installed
fence_installed = fixtures.installed


@pytest.fixture
def target(tmp_path, request):
    value = fixtures.target.__wrapped__(tmp_path, request)
    if (
        request.node.name
        == "test_existing_real_API_accepts_physical_raw_not_settlement_then_revokes"
    ):
        group = request.getfixturevalue("metered_user")["group"]
        value = replace(
            value,
            group_id=str(group["id"]),
            binding=value.binding.model_copy(update={"attempt_id": group["attempt_id"]}),
        )
    return value


def TEST_driver(setup, monkeypatch):
    owner = setup[2].creation_lease.owner
    driver = object.__new__(OriginalGPUDriverInventory)
    driver.owner, driver.closed = owner, False
    driver.is_rm = False
    mapping = setup[1].handler.native.gpu_spec.mapping
    driver.mapping = mapping
    infrastructure = infrastructure_declaration()
    infrastructure["scope"] = asdict(owner.scope)
    for p in infrastructure["participants"]:
        p["process"]["boot_id"] = owner.scope.boot_id
    driver.infrastructure = SimpleNamespace(declaration=lambda: deepcopy(infrastructure))
    owner.gpu_driver_inventory = driver
    driver.TEST_samples, driver.TEST_controls = [], {}

    def TEST_current(self):
        assert self is driver
        if self.closed or self.TEST_controls.get("driver_fault"):
            raise OSError("TEST original driver unavailable")

    def TEST_inventory(self):
        TEST_current(self)
        self.TEST_samples.append("TEST ALL driver query")
        value = dict(
            profile=driver_contract.INVENTORY,
            declaration=dict(
                profile=driver_contract.PROFILE,
                scope=asdict(owner.scope),
                library="/usr/lib/TEST-nvml.so",
                library_sha256="a" * 64,
                driver_version="610.43.02",
            ),
            mapping_sha256=digest(mapping.record()),
            observer_pid=os.getpid(),
            observer_sha256=owner.creator_identity.sha256,
            mode=3,
            devices=[dict(uuid=g, major=195, minor=n, processes=[]) for g, n in mapping.gpus],
        )
        if self.TEST_controls.get("driver_changing"):
            value["mapping_sha256"] = digest(
                ("TEST changed retained inventory", len(self.TEST_samples))
            )
        return value

    def TEST_quiescent(self):
        value = self.inventory()
        driver_contract.quiescent(
            value, self.infrastructure.declaration(), creator_sha256=owner.creator_identity.sha256
        )
        return value

    monkeypatch.setattr(OriginalGPUDriverInventory, "current", TEST_current)
    monkeypatch.setattr(OriginalGPUDriverInventory, "inventory", TEST_inventory)
    monkeypatch.setattr(OriginalGPUDriverInventory, "quiescent", TEST_quiescent)
    return driver


@pytest.fixture
def ended(setup, monkeypatch):
    value = fixtures.ended.__wrapped__(setup, monkeypatch)
    # Same original TEST provider exists BEFORE Close, not retroactive proof.
    TEST_driver(setup, monkeypatch)
    return value


@pytest.fixture
def installed(fence_installed, tmp_path, monkeypatch):
    setup, fence_source, fence, samples, _, controls, *_ = fence_installed
    owner = fence.creation_lease.owner
    driver = owner.gpu_driver_inventory
    if driver is None:
        # Explicit legacy/late-provider negative fixture; cannot issue v2 facts.
        driver = TEST_driver(setup, monkeypatch)
    driver.TEST_preclose_samples = driver.TEST_samples
    driver_samples = driver.TEST_samples = []
    driver.TEST_controls = controls
    key, pub = generate()
    registered = deepcopy(fence_source.box.registered)
    registered["registration"].update(
        source_id=str(uuid4()),
        epoch=str(uuid4()),
        public_key=pub,
        principal="TEST-physical-" + uuid4().hex,
        capabilities=["physical_release"],
        profile="physical-release-v1",
    )
    parent = tmp_path / "physical-credentials"
    parent.mkdir(mode=0o700)
    box = ReleaseOutbox(parent / "raw", registered, key)
    box.close()
    declared = record(parent / "raw", registered, key, str(uuid4()), parent)
    declared["profile"] = "gpu-platform-runtime-release-source/v1"
    del declared["session_id"], declared["max_age_us"]
    source = RuntimeReleaseSource(declared, threadsafe=True)
    remote = Remote(registered)
    source.remote.get_registration = lambda: registered_response(registered)
    for name in ("list_sessions", "get_session", "get_receipt", "append_fact"):
        monkeypatch.setattr(source.remote, name, getattr(remote, name))
    issuer = OriginalGPUPhysicalReleaseFactIssuer(
        setup[1], source, session_id=str(uuid4()), bootstrap_sha256=setup[-1]
    )
    try:
        yield setup, source, issuer, samples, driver_samples, controls, remote, declared
    finally:
        source.close()


def test_same_original_closed_claim_driver_and_independent_source_mTLS_exact_raw(
    installed, certificates
):
    from test_runtime_control_transport import endpoint

    setup, source, issuer, samples, driver_samples, _, remote, _ = installed
    node = setup[1]
    claims, effects = dict(setup[3].gpu_claims), len(setup[5])
    request = dict(
        operation="release-physical",
        target_sha256=node.target_sha256,
        custody_sha256=node.custody_sha256,
    )
    with endpoint(node, certificates) as (client, *_):
        result = client.dispatch(request)
        assert result["retained"] == 1
        assert client.dispatch(request | {"operation": "release-physical-recover"})["retained"] == 1
    assert samples and len(driver_samples) == 3
    raw = issuer._rows()[0]["fact"]
    assert raw["capability"] == "physical_release"
    assert raw["evidence"]["released_at"] == raw["allocation"]["ended_at"]
    assert raw["evidence"]["checked_at"] == raw["observed_at"]
    assert issuer.flush()["acknowledged"] == 1 and len(remote.values) == 1
    assert issuer.observe()["retained"] == 1
    assert setup[3].gpu_claims == claims and len(setup[5]) == effects
    assert all(
        result[k] is False
        for k in (
            "physical_release_verified",
            "release_verified",
            "settlement_authorized",
            "accounting_eligible",
            "execution_enabled",
        )
    )
    assert source.box.status()["acknowledged"] == 1


def test_32_races_same_fact_and_fork_denies_before_original_lock(installed):
    _, _, issuer, _, driver_samples, *_ = installed
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert all(r["retained"] == 1 for r in pool.map(lambda _: issuer.observe(), range(32)))
    assert len(driver_samples) == 3
    pid = os.fork()
    if pid == 0:
        try:
            issuer.observe()
        except GPUPhysicalFactError:
            os._exit(91)
        os._exit(92)
    assert os.waitpid(pid, 0)[1] == 91 << 8


@pytest.mark.parametrize("where", ["journal", "outbox"])
@pytest.mark.parametrize("committed", [False, True])
def test_response_loss_copies_only_committed_raw_without_driver_recheck(
    installed, where, committed
):
    _, source, issuer, _, driver_samples, *_ = installed
    obj = issuer.authority.journal if where == "journal" else source.box
    append = obj.append

    def lose(*a, **kw):
        if committed:
            append(*a, **kw)
        raise OSError("TEST response lost")

    obj.append = lose
    try:
        with pytest.raises(GPUPhysicalFactError):
            issuer.observe()
    finally:
        obj.append = append
    before = len(driver_samples)
    issuer.driver.closed = True
    expected = 0 if where == "journal" and not committed else 1
    assert issuer.recover()["retained"] == expected and len(driver_samples) == before


@pytest.mark.parametrize(
    "change",
    [
        "driver_closed",
        "driver_fault",
        "callback",
        "driver_type",
        "slot",
        "claim",
        "permission",
        "registration",
        "end",
        "descriptor",
        "manager",
    ],
)
def test_incomplete_or_replaced_current_original_never_journals(installed, change):
    setup, source, issuer, _, _, controls, *_ = installed
    if change == "driver_closed":
        issuer.driver.closed = True
    elif change == "driver_fault":
        controls["driver_fault"] = True
    elif change == "callback":
        issuer.driver.quiescent = lambda: {}
    elif change == "driver_type":
        issuer.driver = SimpleNamespace()
    elif change == "slot":
        setup[3].gpu_driver_inventory = None
    elif change == "claim":
        setup[3].gpu_claims.clear()
    elif change == "permission":
        setup[0][7][3][0] = replace(setup[0][7][3][0], permission_current=False)
    elif change == "registration":
        source.remote.get_registration = lambda: {"current_registration": False}
    elif change == "end":
        controls["fault"] = True
    elif change == "descriptor":
        issuer.descriptor["changed"] = True
    else:
        issuer.authority.gpu_installation_reader_pin.manager = SimpleNamespace()
    with pytest.raises(GPUPhysicalFactError):
        issuer.observe()
    assert issuer._rows() == [] and source.box.status()["retained"] == 0


@pytest.mark.parametrize(
    "change",
    [
        "source",
        "allocation",
        "kernel",
        "boundary",
        "deny",
        "anchor",
        "driver",
        "mode",
        "minor",
        "foreign",
        "missing",
        "time",
        "flags",
        "extra",
    ],
)
def test_closed_physical_contract_rejects_drift_or_caller_positive(installed, change):
    _, _, issuer, *_ = installed
    issuer.observe()
    row = deepcopy(issuer._rows()[0])
    state = issuer.authority.journal.state()
    if change == "source":
        row["source"]["registered"]["registration"]["principal"] = state["gpu_allocation_open"][
            "registered"
        ]["registration"]["principal"]
    elif change == "allocation":
        row["fact"]["allocation"]["rank"] += 1
    elif change == "kernel":
        row["kernel_sha256"] = "f" * 64
    elif change == "boundary":
        row["end"]["boundary"]["parent"]["inode"] += 1
    elif change == "deny":
        row["end"]["deny_program"]["program_id"] += 1
    elif change == "anchor":
        row["end"]["anchor_sha256"] = "f" * 64
    elif change == "driver":
        row["driver"]["declaration"]["scope"]["node_uid"] = str(uuid4())
    elif change == "mode":
        row["driver"]["mode"] = 1
    elif change == "minor":
        row["driver"]["devices"][0]["minor"] = 255
    elif change == "foreign":
        row["driver"]["devices"][0]["processes"] = [
            dict(
                pid=999,
                used_memory=0,
                protected_memory=0,
                gpu_instance=2**32 - 1,
                compute_instance=2**32 - 1,
            )
        ]
    elif change == "missing":
        row["driver"]["devices"].pop()
    elif change == "time":
        row["fact"]["evidence"]["checked_at"] = "2000-01-01T00:00:00+00:00"
    elif change == "flags":
        row["fact"]["release_verified"] = True
    else:
        row["positive"] = True
    with pytest.raises((ValueError, TypeError, KeyError)):
        contract.validate(
            row,
            issuer.authority.journal.binding,
            state["operations"],
            state["gpu_allocation_open"],
            state["gpu_allocation_close"],
            state["deadline_kernel"],
            None,
        )


def test_current_permission_loss_after_remote_IO_never_commits(installed):
    setup, source, issuer, *_ = installed
    current = source.remote.get_registration

    def revoke():
        result = current()
        setup[0][7][3][0] = replace(setup[0][7][3][0], permission_current=False)
        return result

    source.remote.get_registration = revoke
    with pytest.raises(GPUPhysicalFactError):
        issuer.observe()
    assert issuer._rows() == []


def test_safe_census_churn_does_not_require_global_host_freeze(installed):
    setup, _, issuer, _, _, controls, *_ = installed
    controls["changing"] = True
    issuer.observe()
    setup[0][5][0] += timedelta(seconds=1)
    issuer.observe()
    assert len(issuer._rows()) == 2


def test_driver_inventory_change_between_complete_samples_never_commits(installed):
    _, source, issuer, _, _, controls, *_ = installed
    controls["driver_changing"] = True
    with pytest.raises(GPUPhysicalFactError):
        issuer.observe()
    assert issuer._rows() == [] and source.box.status()["retained"] == 0


@pytest.mark.parametrize("member_state", ["Retired", "Empty"])
def test_retired_end_contract_uses_positive_original_pidfd_and_member_identity(
    installed, member_state
):
    from gpu_platform_evidence.runtime_gpu_allocation import RETIRED_PROFILE

    _, _, issuer, *_ = installed
    issuer.observe()
    row = deepcopy(issuer._rows()[0])
    state = issuer.authority.journal.state()
    closed = deepcopy(state["gpu_allocation_close"])
    closed["profile"] = RETIRED_PROFILE
    kernel = state["deadline_kernel"]
    proof = row["end"]
    proof.update(
        original_anchor=deepcopy(kernel),
        anchor_exit=dict(
            profile="original-pidfd-exit/v1",
            original_sha256=digest(
                {"profile": "runtime-cri-shim-incarnation/v1", **kernel["anchor"]}
            ),
            device=1,
            inode=2,
            mode=0o600,
            exited=True,
        ),
        member_end=dict(state=member_state, identity=deepcopy(kernel["cgroup"])),
    )
    if member_state == "Retired":
        proof["deny_program"] = None
    contract.validate(
        row,
        issuer.authority.journal.binding,
        state["operations"],
        state["gpu_allocation_open"],
        closed,
        kernel,
        None,
    )
    proof["anchor_exit"]["exited"] = False
    with pytest.raises(ValueError):
        contract.validate(
            row,
            issuer.authority.journal.binding,
            state["operations"],
            state["gpu_allocation_open"],
            closed,
            kernel,
            None,
        )


def test_same_creator_reopens_original_source_and_recovers_without_fresh_driver(installed):
    _, source, issuer, _, samples, _, _, declared = installed
    issuer.observe()
    original, before = deepcopy(issuer._rows()), len(samples)
    source.close()
    reopened = RuntimeReleaseSource(declared, threadsafe=True)
    issuer.driver.closed = True
    try:
        issuer.authority.gpu_physical_fact_issuer = (
            None  # Explicit TEST metadata restore, not owner adoption.
        )
        new = OriginalGPUPhysicalReleaseFactIssuer(
            issuer.node,
            reopened,
            session_id=issuer.policy["session_id"],
            bootstrap_sha256=issuer.policy["bootstrap_sha256"],
        )
        new.driver.closed = True
        assert new.recover()["retained"] == 1 and new._rows() == original and len(samples) == before
    finally:
        reopened.close()


def test_existing_real_API_accepts_physical_raw_not_settlement_then_revokes(installed, h):
    from conftest import query
    from gpu_platform_agent.authority_relay import AuthorityRemote
    from test_release_authority import register
    from test_runtime_allocation_head_api import APITransport

    setup, source, issuer, *_ = installed
    before = {
        t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"]
        for t in ("ledger", "usage_intervals")
    }
    register(h, source.box.registered, token=source.remote.token)
    for name in ("get_registration", "list_sessions", "get_session", "get_receipt", "append_fact"):
        setattr(source.remote, name, getattr(AuthorityRemote, name).__get__(source.remote))
    source.remote.http = APITransport(h.client)
    issuer.observe()
    assert issuer.flush()["acknowledged"] == 1
    assert {t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"] for t in before} == before
    with h.db.uow() as u:
        u.release_authority.revoke(source.box.registered["registration"]["source_id"], 1)
        u.commit()
    setup[0][5][0] += timedelta(seconds=1)
    with pytest.raises(GPUPhysicalFactError):
        issuer.observe()
    assert len(issuer._rows()) == 1
