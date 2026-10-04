"""Original TERM/KILL journal and local ELF; NOT actual CRI/GPU/fence authority."""

import shutil
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_runtime_cri as f
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri as cri

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
cri_elf = f.cri_elf
setup = f.setup


def terminate(h, signal="15"):
    argv = f.args(h, "kill")
    argv[-1] = signal
    return cri.invoke(argv, resolve_handler=lambda _: h)[0]


@pytest.mark.parametrize("signal", ["15", "TERM", "SIGTERM"])
def test_signal_normalization_and_distinct_original_native_operation(setup, signal):
    h = setup[0]
    result = terminate(h, signal)
    assert result["native_invoked"] and result["native_exit_code"] == 0
    assert not terminate(h)["native_invoked"]
    assert f.invoke(h, "kill")[0]["native_invoked"]
    assert f.calls(setup) == ["terminate", "kill"]
    ops = setup[1].journal.state()["operations"]
    assert ops["terminate"]["operation_id"] != ops["kill"]["operation_id"]
    assert not any(
        result[k]
        for k in (
            "allocation_authority_verified",
            "independent_deadline_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )


@pytest.mark.parametrize("signal", ["0", "2", "19", "INT", "SIGSTOP", "-15", "015"])
def test_other_signals_are_not_generic_native_passthrough(setup, signal):
    with pytest.raises(cri.CRIRuntimeError):
        terminate(setup[0], signal)
    assert not f.calls(setup)


def test_competing_terminate_has_one_original_effect(setup):
    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(lambda _: terminate(setup[0]), range(32)))
    assert sum(v["native_invoked"] for v in values) == 1
    assert f.calls(setup) == ["terminate"]


@pytest.mark.parametrize("lost", [False, True])
def test_restart_keeps_TERM_result_without_overwriting_KILL_and_missing_launch_state(
    setup,
    tmp_path,
    lost,
):
    h = setup[0]
    digest, directory = f.retained(setup, tmp_path)
    original = setup[1].journal.append
    if lost:

        def fail(kind, *args):
            if kind == "Receipt":
                raise OSError("private fixture detail")
            return original(kind, *args)

        setup[1].journal.append = fail
        with pytest.raises(cri.CRIRuntimeError):
            terminate(h)
        setup[1].journal.append = original
    else:
        terminate(h)
    shutil.move(h.native.bundle, h.native.bundle + "-retained")
    setup[5][0] = replace(
        setup[5][0],
        allocation_current=False,
        source_current=False,
        independent_deadline_current=False,
        launch_fenced=True,
    )
    setup[4].remote = None
    setup[1].close()
    with bootstrap.restore(
        directory,
        digest,
        current_reader=lambda *_: setup[5][0],
        head_reader=setup[4],
        os_reader=setup[3].reader,
        clock=lambda: setup[6][0],
    ) as restored:
        if lost:
            with pytest.raises(cri.CRIRuntimeError):
                terminate(restored)
        else:
            assert not terminate(restored)["native_invoked"]
        assert f.invoke(restored, "kill")[0]["native_invoked"]
        assert f.invoke(restored, "delete")[0]["native_invoked"]
        ops = restored.authority.journal.state()["operations"]
        assert ops["terminate"]["exit_code"] == (None if lost else 0)
        assert ops["kill"]["exit_code"] == 0
    assert f.calls(setup) == ["terminate", "kill", "delete"]


@pytest.mark.parametrize("previous", ["kill", "delete"])
def test_new_TERM_after_force_cleanup_cannot_weaken_history(setup, previous):
    f.invoke(setup[0], previous)
    with pytest.raises(cri.CRIRuntimeError):
        terminate(setup[0])
    assert "terminate" not in setup[1].journal.state()["operations"]
    assert f.calls(setup) == [previous]


@pytest.mark.parametrize("loss", ["permission_current", "ownership_current"])
def test_current_permission_and_owned_custody_still_required_for_TERM(setup, loss):
    setup[5][0] = replace(setup[5][0], **{loss: False})
    with pytest.raises(cri.CRIRuntimeError):
        terminate(setup[0])
    assert not f.calls(setup)


@pytest.mark.parametrize("operation", ["create", "start"])
def test_TERM_intent_fences_later_new_launch(setup, operation):
    terminate(setup[0])
    with pytest.raises(cri.CRIRuntimeError):
        f.invoke(setup[0], operation)
    assert f.calls(setup) == ["terminate"]


@pytest.mark.parametrize("setup", [{"kill_all": False}, {"kill_all": True}], indirect=True)
def test_same_installed_all_flag_for_both_signals(setup):
    terminate(setup[0])
    f.invoke(setup[0], "kill")
    assert f.calls(setup) == ["terminate", "kill"]
