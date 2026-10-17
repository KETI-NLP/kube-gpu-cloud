"""LOCAL bootstrap control-flow contracts; no native/physical/accounting grant."""

import hashlib
from pathlib import Path

import pytest
import test_runtime_sandbox_rpc as f
from gpu_platform_agent import runtime_sandbox_service as m

target = f.target
elf = f.elf
base = f.base
oracle = f.oracle
original_go_manager = f.original_go_manager
setup = f.setup


def entries(obj):
    result = []
    for name in ("directory", "source_root", "launch_root"):
        root = Path(getattr(obj.layout, name))
        for path in sorted(root.rglob("*")):
            info = path.lstat()
            result.append(
                (
                    name,
                    str(path.relative_to(root)),
                    info.st_dev,
                    info.st_ino,
                    info.st_mode,
                    hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None,
                )
            )
    return result


@pytest.mark.parametrize("stage", ["two-ports", "complete-composition"])
@pytest.mark.parametrize("kind", ["interrupt", "exit", "ordinary"])
def test_bootstrap_cleanup_keeps_control_flow_original_custody_and_history(
    setup, monkeypatch, stage, kind
):
    failure = (
        KeyboardInterrupt()
        if kind == "interrupt"
        else SystemExit(73)
        if kind == "exit"
        else ValueError("TEST private bootstrap input never render")
    )
    expected = m.SandboxServiceError if kind == "ordinary" else type(failure)
    listen, current, close = (
        m.OriginalSandboxService._listen,
        m.OriginalSandboxService.current,
        m.OriginalSandboxService.close,
    )
    observed, raised = [], []

    def inject():
        assert not raised
        raised.append(failure)
        raise failure

    def listeners(obj, name):
        retained = Path(obj.layout.source_root, "TEST-retained.json")
        if not retained.exists():
            retained.write_bytes(b'{"TEST":"original retained bytes, NOT authority"}\n')
            retained.chmod(0o600)
        listen(obj, name)
        if stage == "two-ports" and len(obj.ports) == 2:
            inject()

    def validation(obj):
        current(obj)
        if stage == "complete-composition" and obj.composition is not None:
            inject()

    def cleanup(obj):
        if obj.closed:
            return close(obj)
        before = entries(obj)
        borrowed = (obj.creator, obj.daemon_handle)
        originals = [(handle.fd, handle.inspect()) for handle in borrowed]
        ports = tuple(obj.ports.values())
        close(obj)
        assert obj.closed and all(port[0].fileno() == -1 for port in ports)
        assert entries(obj) == before
        assert [(handle.fd, handle.inspect()) for handle in borrowed] == originals
        assert obj.factory["creation_lease"]._lost
        assert not obj.factory["preparation"].graph.attempted
        if obj.plan is not None:
            assert obj.plan.closed and obj.plan.member is None
            assert obj.owner.closed and obj.owner.published is None
        observed.append(obj)

    monkeypatch.setattr(m.OriginalSandboxService, "_listen", listeners)
    monkeypatch.setattr(m.OriginalSandboxService, "current", validation)
    monkeypatch.setattr(m.OriginalSandboxService, "close", cleanup)
    with pytest.raises(expected) as caught:
        with f.original(setup):
            pytest.fail("interrupted constructor returned a usable service")
    assert raised == [failure] and len(observed) == 1
    obj = observed[0]
    assert len(obj.ports) == (2 if stage == "two-ports" else 4)
    if kind == "ordinary":
        assert type(caught.value) is m.SandboxServiceError
        assert "private" not in str(caught.value) and caught.value.__suppress_context__
    else:
        assert caught.value is failure
    with pytest.raises(m.SandboxServiceError):
        obj.start()  # Never rearm the SAME consumed/closed original preparation.
    obj.close()  # Idempotent after loss; never touches the borrowed handles again.
    assert len(observed) == 1
    f.service_f.launch.unclaimed(setup)
