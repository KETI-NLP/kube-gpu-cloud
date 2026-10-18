"""Pure replay shape/order/counter MODELS, never kernel/source qualification."""

import hashlib
from copy import deepcopy
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_gsp_diagnostic as c


@pytest.mark.parametrize("stage", ["begin", "ready", "read"])
def test_cleanup_cannot_precede_an_original_End(stage):
    states, base = prefix(stage)
    with pytest.raises(ValueError):
        event("GSPDiagnosticCleanup", base | dict(resources_closed=True), states)


@pytest.mark.parametrize("closed", [False, True])
def test_cleanup_is_append_only_report_after_Gap_not_a_changed_End_or_grant(closed):
    states, base = prefix()
    event("GSPDiagnosticRaw", raw(base), states)
    ended = base | dict(reason="Gap", resources_closed=False, links=links())
    event("GSPDiagnosticEnd", ended, states)
    event("GSPDiagnosticCleanup", base | dict(resources_closed=closed), states)
    entry = states[base["mode"]]
    assert entry["end"] == ended and entry["cleanup"]["resources_closed"] is closed
    assert all(entry["cleanup"][name] is False for name in c.FALSE.split())
    with pytest.raises(ValueError):
        event("GSPDiagnosticRaw", raw(base), states)
    with pytest.raises(ValueError):
        event("GSPDiagnosticCleanup", base | dict(resources_closed=closed), states)


@pytest.mark.parametrize(
    "field,value",
    [
        ("resources_closed", 1),
        ("physical_authority", True),
        ("accounting_eligible", True),
        ("original_source_authenticated", True),
        ("extra_kernel_pointer", "ffffffff81000000"),
    ],
)
def test_even_validly_signed_cleanup_cannot_expand_closed_shape_or_authority(field, value):
    states, base = prefix()
    event(
        "GSPDiagnosticEnd", base | dict(reason="Gap", resources_closed=False, links=links()), states
    )
    with pytest.raises(ValueError):
        event("GSPDiagnosticCleanup", base | dict(resources_closed=True) | {field: value}, states)


def links():
    return [
        dict(
            kind=kind,
            link_id=i + 1,
            program_id=i + 11,
            program_tag="a" * 16,
            kernel_probe_missed=0,
            BPF_recursion_missed=0,
        )
        for i, kind in enumerate(("return", "entry"))
    ]


def context():
    group = dict(device=1, inode=2, owner=0, mode=0o40700)
    opened = dict(cgroup=group)
    ready = dict(capture=dict(cgroup=group | dict(group=0)))
    begin = dict(
        profile=c.PROFILE,
        mode="allocation-request",
        capture_epoch=str(uuid4()),
        open_sha256=digest(opened),
        ready_sha256=digest(ready),
        **{name: False for name in c.FALSE.split()},
    )
    return opened, ready, begin


def event(kind, payload, states, *, operations=None, opened=None, ready=None):
    if opened is None or ready is None:
        opened, ready, _ = context()
    c.replay_event(kind, payload, {}, opened, ready, operations or {}, states)


def prefix(stage="read"):
    opened, ready, begin = context()
    states = {}
    event("GSPDiagnosticBegin", begin, states, opened=opened, ready=ready)
    base = {name: begin[name] for name in ("profile", "mode", "capture_epoch", *c.FALSE.split())}
    base["begin_sha256"] = digest(begin)
    if stage == "begin":
        return states, base
    event("GSPDiagnosticReady", base | dict(links=links()), states)
    if stage == "ready":
        return states, base
    event("GSPDiagnosticRead", base, states)
    return states, base


def status(mode="allocation-request"):
    return dict(
        scope_matches=True,
        armed=True,
        phase=2 if mode == "allocation-request" else 4,
        depth=0,
        errors=0,
        pending_fields_clear=True,
        last_copy_matches=True,
        worker_ids=[41 << 32 | 42] * (1 if mode == "allocation-request" else 2),
    )


def raw(base):
    frames = [bytes(112).hex(), bytes(112).hex()]
    return base | dict(
        frames=frames,
        raw_sha256=hashlib.sha256(bytes(224)).hexdigest(),
        links=links(),
        current_after_read=True,
        status=status(),
    )


@pytest.mark.parametrize(
    "operation",
    [
        "create",
        "start",
        "kill",
        "delete",
        "terminate",
        "device-deny",
        "deadline-stop-anchor",
        "deadline-stop-timer",
        "deadline-stop-helper",
    ],
)
def test_cannot_begin_retroactively_after_native_effect_or_stop(operation):
    states = {}
    opened, ready, begin = context()
    with pytest.raises(ValueError):
        event(
            "GSPDiagnosticBegin",
            begin,
            states,
            operations={operation: {}},
            opened=opened,
            ready=ready,
        )
    assert states == {}


@pytest.mark.parametrize(
    "field,value",
    [
        ("profile", "wrong"),
        ("mode", "unknown"),
        ("mode", True),
        ("capture_epoch", "bad"),
        ("open_sha256", "0" * 64),
        ("ready_sha256", "0" * 64),
        ("execution_enabled", True),
        ("release_verified", 1),
        ("physical_authority", True),
        ("all_target_GPU_resources_proven", True),
        ("extra", "unexpected"),
    ],
)
def test_begin_closed_original_context_shape(field, value):
    opened, ready, begin = context()
    begin[field] = value
    with pytest.raises(ValueError):
        event("GSPDiagnosticBegin", begin, {}, opened=opened, ready=ready)


def test_one_epoch_per_mode_no_rearm_and_no_cross_mode_link_alias():
    states, base = prefix("ready")
    opened, ready, other = context()
    other["mode"] = "free-copies"
    other["capture_epoch"] = states["allocation-request"]["begin"]["capture_epoch"]
    with pytest.raises(ValueError):
        event("GSPDiagnosticBegin", other, states, opened=opened, ready=ready)
    other["capture_epoch"] = str(uuid4())
    event("GSPDiagnosticBegin", other, states, opened=opened, ready=ready)
    second = {name: other[name] for name in ("profile", "mode", "capture_epoch", *c.FALSE.split())}
    second |= dict(begin_sha256=digest(other), links=links())
    with pytest.raises(ValueError):
        event("GSPDiagnosticReady", second, states)
    for row in second["links"]:
        row["link_id"] += 100
        row["program_id"] += 100
    event("GSPDiagnosticReady", second, states)
    with pytest.raises(ValueError):
        event("GSPDiagnosticReady", second, states)


@pytest.mark.parametrize("stage", ["begin", "ready"])
def test_raw_requires_ready_AND_durable_read_intent(stage):
    states, base = prefix(stage)
    with pytest.raises(ValueError):
        event("GSPDiagnosticRaw", raw(base), states)


@pytest.mark.parametrize(
    "field,value",
    [
        ("link_id", 0),
        ("link_id", True),
        ("program_id", 2**32),
        ("program_tag", "A" * 16),
        ("kernel_probe_missed", -1),
        ("BPF_recursion_missed", True),
    ],
)
def test_probe_custody_fields_closed(field, value):
    rows = links()
    rows[0][field] = value
    with pytest.raises(ValueError):
        c.links(rows)


@pytest.mark.parametrize(
    "change", ["link", "program", "tag", "decreasing-miss", "duplicate-link", "duplicate-program"]
)
def test_link_substitution_or_counter_loss_cannot_be_hidden(change):
    old, new = links(), links()
    if change == "link":
        new[0]["link_id"] = 999
    elif change == "program":
        new[0]["program_id"] = 999
    elif change == "tag":
        new[0]["program_tag"] = "b" * 16
    elif change == "decreasing-miss":
        old[0]["kernel_probe_missed"] = 1
    elif change == "duplicate-link":
        new[0]["link_id"] = new[1]["link_id"]
    else:
        new[0]["program_id"] = new[1]["program_id"]
    with pytest.raises(ValueError):
        c.links(new, old)


def test_malformed_RPC_bytes_still_durable_NO_semantic_acceptance_or_missed_counter_reset():
    states, base = prefix()
    value = raw(base)  # Not even an RPC header; storage must precede interpretation.
    value["links"][0]["kernel_probe_missed"] = 1
    event("GSPDiagnosticRaw", value, states)
    assert states["allocation-request"]["raw"]["frames"] == [bytes(112).hex()] * 2
    assert all(value[name] is False for name in c.FALSE.split())
    end = base | dict(reason="Planned", resources_closed=True, links=deepcopy(value["links"]))
    with pytest.raises(ValueError):
        event("GSPDiagnosticEnd", end, states)
    end["links"][0]["kernel_probe_missed"] = 0
    with pytest.raises(ValueError):
        event("GSPDiagnosticEnd", end, states)
    end["links"] = deepcopy(value["links"])
    end["reason"] = "Gap"
    event("GSPDiagnosticEnd", end, states)
    with pytest.raises(ValueError):
        event("GSPDiagnosticRaw", value, states)


@pytest.mark.parametrize("stage", ["begin", "ready", "read"])
def test_planned_stop_needs_raw_and_missing_owner_does_not_resume(stage):
    states, base = prefix(stage)
    payload = base | dict(
        reason="Planned", resources_closed=True, links=[] if stage == "begin" else links()
    )
    with pytest.raises(ValueError):
        event("GSPDiagnosticEnd", payload, states)
    payload["reason"] = "OwnerLost"
    payload["resources_closed"] = False
    event("GSPDiagnosticEnd", payload, states)
    assert states["allocation-request"]["end"]["reason"] == "OwnerLost"
    with pytest.raises(ValueError):
        event("GSPDiagnosticRead", base, states)


@pytest.mark.parametrize(
    "change", ["epoch", "begin-sha", "frame-type", "frame-size", "raw-sha", "unknown-kind"]
)
def test_raw_reference_scope_shape_and_kind_do_not_adopt(change):
    states, base = prefix()
    value = raw(base)
    kind = "GSPDiagnosticRaw"
    if change == "epoch":
        value["capture_epoch"] = str(uuid4())
    elif change == "begin-sha":
        value["begin_sha256"] = "0" * 64
    elif change == "frame-type":
        value["frames"] = [bytes(112)]
    elif change == "frame-size":
        value["frames"] = ["ff" * 328]
    elif change == "raw-sha":
        value["raw_sha256"] = "0" * 64
    else:
        kind = "GSPDiagnosticUnknown"
    with pytest.raises(ValueError):
        event(kind, value, states)


@pytest.mark.parametrize(
    "field,value",
    [
        ("phase", True),
        ("phase", 5),
        ("depth", 9),
        ("errors", 2),
        ("scope_matches", 1),
        ("armed", 1),
        ("worker_ids", [0xFFFF800012340000]),
        ("worker_ids", [42]),
        ("worker_ids", [41 << 32]),
        ("worker_ids", []),
        ("extra", "kernel-map"),
    ],
)
def test_status_cannot_export_pointer_or_noncanonical_context(field, value):
    candidate = status()
    candidate[field] = value
    with pytest.raises(ValueError):
        c.capture_status("allocation-request", candidate)
