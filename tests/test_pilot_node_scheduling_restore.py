"""Synthetic metadata/CAS only; not cluster recovery or physical GPU evidence."""

from copy import deepcopy

import pytest

from scripts import pilot_node_scheduling_restore as module
from scripts.release_pilot_kubernetes_bundle import _write_new

UID = "3b7cf6ae-2634-45f6-9296-55f72f24035e"
BOOT = "740756ad-e5bb-4547-8f43-85c3dba85604"
TIME = "2026-10-15T06:30:04Z"


def scenario():
    original = dict(
        metadata=dict(name="pilot-node", uid=UID, resourceVersion="before"),
        spec=dict(providerID="fixture://node", taints=[dict(key="retain", effect="NoExecute")]),
    )
    current = deepcopy(original)
    current["metadata"]["resourceVersion"] = "current"
    current["spec"].update(unschedulable=True)
    current["spec"]["taints"].append(
        dict(key="node.kubernetes.io/unschedulable", effect="NoSchedule", timeAdded=TIME)
    )
    current["status"] = dict(
        nodeInfo=dict(bootID=BOOT), conditions=[dict(type="Ready", status="True")]
    )
    observed = deepcopy(current)
    observed["metadata"]["resourceVersion"] = "after"
    observed["spec"].pop("unschedulable")
    return original, current, observed


def call(fn, *values):
    return fn(*values, node_uid=UID, boot_id=BOOT, cordon_time=TIME)


@pytest.mark.parametrize("explicit_false", [False, True])
@pytest.mark.parametrize("derived", ["timestamp", "no_timestamp", "removed"])
def test_exact_patch_and_readback_default_false_no_alias(explicit_false, derived):
    original, current, observed = scenario()
    if explicit_false:
        original["spec"]["unschedulable"] = observed["spec"]["unschedulable"] = False
    if derived == "no_timestamp":
        observed["spec"]["taints"][-1].pop("timeAdded")
    elif derived == "removed":
        observed["spec"]["taints"].pop()
    before = deepcopy((original, current, observed))
    patch = call(module.restore_patch, original, current)
    assert patch == [
        dict(op="test", path="/metadata/uid", value=UID),
        dict(op="test", path="/metadata/resourceVersion", value="current"),
        dict(op="test", path="/status/nodeInfo/bootID", value=BOOT),
        dict(op="test", path="/spec/unschedulable", value=True),
        dict(op="replace", path="/spec/unschedulable", value=False),
    ]
    assert call(module.verify_restore, original, current, observed) is None
    assert (original, current, observed) == before
    patch[-1]["value"] = "tampered"
    assert call(module.restore_patch, original, current)[-1]["value"] is False


@pytest.mark.parametrize(
    "path,value",
    [
        (("metadata", "uid"), "different"),
        (("metadata", "name"), "different-node"),
        (("metadata", "resourceVersion"), ""),
        (("spec", "unschedulable"), False),
        (("spec", "unschedulable"), 1),
        (("spec", "providerID"), "changed"),
        (("status", "nodeInfo", "bootID"), "different"),
        (("status", "conditions"), [dict(type="Ready", status="False")]),
        (("status", "conditions"), [dict(type="Ready", status="True")] * 2),
    ],
)
def test_changed_current_rejected_before_any_effect(path, value):
    original, current, _ = scenario()
    target = current
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ValueError, match="PilotSchedulingRestoreRejected"):
        call(module.restore_patch, original, current)


@pytest.mark.parametrize("change", ["time", "effect", "value", "duplicate", "other"])
def test_no_new_or_changed_taint_is_adopted(change):
    original, current, _ = scenario()
    taints = current["spec"]["taints"]
    if change == "time":
        taints[-1]["timeAdded"] = "2026-10-16T00:00:00Z"
    elif change == "effect":
        taints[-1]["effect"] = "NoExecute"
    elif change == "value":
        taints[-1]["value"] = "new"
    elif change == "duplicate":
        taints.append(deepcopy(taints[-1]))
    else:
        taints.append(dict(key="foreign", effect="NoSchedule"))
    with pytest.raises(ValueError, match="PilotSchedulingRestoreRejected"):
        call(module.restore_patch, original, current)


@pytest.mark.parametrize("value", [0, None, "false", True])
def test_false_like_readback_not_false(value):
    original, current, observed = scenario()
    observed["spec"]["unschedulable"] = value
    with pytest.raises(ValueError, match="PilotSchedulingRestoreRejected"):
        call(module.verify_restore, original, current, observed)


def test_missing_false_and_empty_taints_are_valid_api_defaults():
    original, current, observed = scenario()
    original["spec"].pop("taints")
    current["spec"]["taints"] = current["spec"]["taints"][-1:]
    observed["spec"]["taints"] = []
    assert call(module.verify_restore, original, current, observed) is None


@pytest.mark.parametrize("field", ["uid", "boot", "rv", "old_value"])
def test_synthetic_concurrent_change_fails_atomic_tests(field):
    original, current, _ = scenario()
    patch = call(module.restore_patch, original, current)
    racing = deepcopy(current)
    if field == "uid":
        racing["metadata"]["uid"] = "replacement"
    elif field == "boot":
        racing["status"]["nodeInfo"]["bootID"] = "replacement"
    elif field == "rv":
        racing["metadata"]["resourceVersion"] = "new-RV"
    else:
        racing["spec"]["unschedulable"] = False
    before = deepcopy(racing)

    # Model API test-before-write atomicity, not an actual Kubernetes server.
    def lookup(path):
        value = racing
        for key in path.split("/")[1:]:
            value = value[key]
        return value

    assert any(lookup(op["path"]) != op["value"] for op in patch if op["op"] == "test")
    assert racing == before


def test_lost_reply_readback_no_repatch_and_restart_intent_exclusive(tmp_path):
    original, current, observed = scenario()
    path = tmp_path / "intent.json"
    _write_new(path, b"original-effect-intent", 0o600)
    assert call(module.verify_restore, original, current, observed) is None
    with pytest.raises(FileExistsError):
        _write_new(path, b"resend-after-restart", 0o600)
    assert path.read_bytes() == b"original-effect-intent"
    # Restored node cannot be used as another pre-effect current snapshot.
    with pytest.raises(ValueError, match="PilotSchedulingRestoreRejected"):
        call(module.restore_patch, original, observed)


def test_changed_posteffect_spec_or_boot_is_not_success():
    original, current, observed = scenario()
    for path in [("spec", "providerID"), ("status", "nodeInfo", "bootID")]:
        changed = deepcopy(observed)
        target = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = "replacement"
        with pytest.raises(ValueError, match="PilotSchedulingRestoreRejected"):
            call(module.verify_restore, original, current, changed)


def test_cannot_claim_original_was_uncordoned_when_it_was_not():
    original, current, _ = scenario()
    original["spec"]["unschedulable"] = True
    with pytest.raises(ValueError, match="PilotSchedulingRestoreRejected"):
        call(module.restore_patch, original, current)
