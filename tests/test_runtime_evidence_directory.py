"""Real private durable directories and CPU fixture handles, not native authority."""

# ruff: noqa: F811

import hashlib
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from test_admit_user_serving import admission_case as admission_case  # noqa: F401
from test_admit_user_serving import journey as journey  # noqa: F401
from test_admit_user_serving import posts
from test_runtime_first_pilot_driver import pilot as pilot  # noqa: F401
from test_runtime_first_serving import scenario as scenario  # noqa: F401
from test_runtime_installer_transport import factory as transport_factory  # noqa: F401
from test_runtime_original_installer_startup import factory as factory  # noqa: F401
from test_runtime_submitted_members import submitted as submitted  # noqa: F401

from scripts import runtime_evidence_directory as module
from scripts.runtime_first_pilot_driver import FirstPilotDriver
from scripts.runtime_first_serving import OriginalServingSequence
from scripts.runtime_installer_transport import OriginalInstallerTransport
from scripts.runtime_scheduled_observer_factory import ScheduledObserverFactory


@pytest.fixture
def durable():
    # Actual non-/tmp filesystem selected for this local-only test; own temporary
    # child only. Never change the repository's or existing evidence's modes.
    parent = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix=".runtime-directory-test-", dir=parent) as value:
        assert not Path(value).is_relative_to("/tmp")
        yield Path(value)


def test_non_tmp_private_creation_fsync_and_no_implicit_resume(durable, monkeypatch):
    synced = []
    real = os.fsync
    monkeypatch.setattr(
        module.os, "fsync", lambda fd: (synced.append(os.fstat(fd).st_ino), real(fd))
    )
    p = module.create_directory(durable / "first")
    pin = module.directory_pin(p)
    assert p.stat().st_mode & 0o777 == 0o700 and len(synced) == 2
    module.current_directory(p, pin)
    (p / "original.intent").write_bytes(b"TEST original intent, not FD custody")
    with pytest.raises(FileExistsError):
        module.create_directory(p)
    assert (p / "original.intent").read_bytes() == b"TEST original intent, not FD custody"


@pytest.mark.parametrize(
    "fault", ["public-parent", "symlink-parent", "symlink-leaf", "relative", "dotdot"]
)
def test_untrusted_or_noncanonical_output_rejected_without_repair(durable, fault):
    p = durable / "first"
    if fault == "public-parent":
        durable.chmod(0o755)
    elif fault == "symlink-parent":
        (durable / "alias").symlink_to(durable, target_is_directory=True)
        p = durable / "alias" / "first"
    elif fault == "symlink-leaf":
        p.symlink_to(durable, target_is_directory=True)
    elif fault == "relative":
        p = Path("TEST-relative-directory")
    else:
        p = durable / ".." / durable.name / "first"
    with pytest.raises((ValueError, FileExistsError)):
        module.create_directory(p)
    if fault != "symlink-leaf":
        assert not (durable / "first").exists()


@pytest.mark.parametrize("fault", ["replace", "mode", "symlink", "missing"])
def test_current_never_adopts_a_later_directory(durable, fault):
    p = module.create_directory(durable / "first")
    pin = module.directory_pin(p)
    if fault == "mode":
        p.chmod(0o755)
    else:
        p.rename(durable / "preserved")
        if fault == "replace":
            p.mkdir(mode=0o700)
        elif fault == "symlink":
            p.symlink_to(durable / "preserved", target_is_directory=True)
    with pytest.raises(ValueError):
        module.current_directory(p, pin)


def test_parallel_creators_have_one_winner(durable):
    def create(_):
        try:
            return module.create_directory(durable / "one")
        except FileExistsError:
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        result = list(pool.map(create, range(16)))
    assert sum(p is not None for p in result) == 1


def test_fsync_failure_preserves_partial_and_refuses_restart(durable, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(module.os, "fsync", lambda _: (_ for _ in ()).throw(OSError("TEST")))
        with pytest.raises(OSError):
            module.create_directory(durable / "partial")
    assert (durable / "partial").is_dir()
    with pytest.raises(FileExistsError):
        module.create_directory(durable / "partial")


@pytest.mark.parametrize("kind", ["transport", "driver", "sequence", "observer"])
def test_all_original_components_use_durable_output_and_pin_before_IO(
    durable, transport_factory, pilot, scenario, kind
):
    p = durable / kind
    if kind == "transport":
        t, _, events, _ = transport_factory()
        obj = OriginalInstallerTransport(
            t.base, t.pass_fds, t.holder, t.read_current, t.check_exec, t.prefix, p
        )
        action = obj.current
        forbidden = events
    elif kind == "driver":
        d = pilot.driver
        obj = FirstPilotDriver(d.startups, d.observer, d.boots, p)
        action = obj.preflight
        forbidden = pilot.events
    elif kind == "sequence":
        d = scenario.sequence
        obj = OriginalServingSequence(d.originals, d.observer, d.boot_ids, p)
        action = obj._current
        forbidden = scenario.events
    else:
        ca = b"TEST-public-CA"
        obj = ScheduledObserverFactory(
            p,
            object(),
            object(),
            object(),
            object(),
            object(),
            {
                "TEST-a": dict(api=object(), publisher_api=object()),
                "TEST-b": dict(api=object(), publisher_api=object()),
            },
            durable / "admission",
            {},
            ca,
            hashlib.sha256(ca).hexdigest(),
        )
        action = obj._current
        forbidden = []
    assert p.is_dir() and obj.evidence_pin == module.directory_pin(p)
    before = len(forbidden)
    p.rename(durable / "original-preserved")
    p.mkdir(mode=0o700)
    with pytest.raises(ValueError):
        action()
    assert len(forbidden) == before and not list(p.iterdir())


def test_actual_local_admission_preserves_durable_intents_and_at_most_once(journey, durable):
    journey.output = durable / "admission"
    result = journey.run()
    assert result["start_requested"] and len(posts(journey)) == 4
    assert (journey.output / "reserve-intent.json").is_file()
    assert (journey.output / "complete.json").is_file()
    before = list(journey.calls)
    with pytest.raises(FileExistsError):
        journey.run()
    assert journey.calls == before


def test_admission_storage_loss_before_reserve_cannot_reach_HTTP_mutation(journey, durable):
    journey.output = durable / "admission"

    # Existing before_effect is earlier than every mutation. A lost output
    # between prerequisite reads and reserve is rejected by durable intent IO.
    def lost():
        journey.output.rename(durable / "preserved")
        journey.output.mkdir(mode=0o700)

    with pytest.raises(ValueError):
        journey.run(before_effect=lost)
    assert posts(journey) == []
    assert not list(journey.output.iterdir())
