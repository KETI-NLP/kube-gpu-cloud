import pytest
import test_runtime_rm_resource_graph as original
from gpu_platform_agent import runtime_rm_resource_history as m
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace


def ports(mode="rm_dma"):
    if mode == "rm_exported_private":
        from test_runtime_rm_export_private import reader

        trace, state = reader()
    else:
        trace, state = original.reader(mode)

    def read(fd, key, size):
        return trace._read(fd, key, size // 8)

    def sample():
        return RMOSBlockTrace.sample(trace)

    return trace, state, sample, read


@pytest.mark.parametrize("mode", sorted(m.MODES))
def test_shared_decoder_matches_exact_live_implementation_for_all_typed_ABIs(mode):
    trace, _, sample, read = ports(mode)
    assert m.verify(sample, read, trace._next_key, (21, 19, 23), mode) == trace._history()


@pytest.mark.parametrize("mode", sorted(m.MODES))
@pytest.mark.parametrize("pending", [False, True])
def test_reused_pointer_retains_both_original_generations(mode, pending):
    trace, state, sample, read = ports(mode)
    state.count = 2
    state.raw[1:6] = [2, 2, 2, 1 if pending else 2, 1 if pending else 2]
    row = list(state.rows[1])
    row[1] = 33
    row[2] = 3 if pending else 27
    state.rows[2] = row
    state.master[0x6000] = 33 if pending else 35
    result = m.verify(sample, read, trace._next_key, (21, 19, 23), mode)
    assert result == trace._history()
    assert len(result[1]) == 2 and len(result[2]) == 1


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "changed-stamp",
        "bad-phase",
        "old-pending",
        "bool",
        "row-size",
        "counter-race",
        "counter-drift",
        "master-repeat",
    ],
)
def test_partial_corrupt_or_raced_private_history_is_not_a_recovery_success(fault):
    trace, state, sample, read = ports()
    original_read = read
    if fault == "missing":
        state.master.clear()
    elif fault == "changed-stamp":
        state.rows[1][1] = 33
    elif fault == "bad-phase":
        state.rows[1][2] = 1
    elif fault == "old-pending":
        state.rows[1][2] = 3
        state.raw[4:6] = [0, 0]
        state.count = 2
        state.raw[1:4] = [2, 2, 2]
        state.rows[2] = [0x6000, 33, 3, 0x8000, 4, 0, 0, 0, 0]
        state.master[0x6000] = 33
    elif fault == "master-repeat":
        trace._next_key = lambda previous: 0x6000
    elif fault == "counter-drift":
        state.count = 2
    else:
        calls = []

        def read(fd, key, size):
            row = original_read(fd, key, size)
            if fd == 23 and fault == "bool":
                return (True, *row[1:])
            if fd == 23 and fault == "row-size":
                return row[:-1]
            if fd == 21 and fault == "counter-race":
                calls.append(1)
                if len(calls) > 1:
                    return (2,)
            return row

    with pytest.raises((ValueError, KeyError)):
        m.verify(sample, read, trace._next_key, (21, 19, 23), "rm_dma")


@pytest.mark.parametrize("pin", [[], (21, 19), (21, 19, 19), (21, True, 23)])
def test_decoder_never_accepts_an_open_or_aliased_map_shape(pin):
    trace, _, sample, read = ports()
    with pytest.raises(ValueError):
        m.verify(sample, read, trace._next_key, pin, "rm_dma")
