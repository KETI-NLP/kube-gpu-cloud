"""Initial failed installation parent control, not app/native currentness.

Reuse closed original inventory, signed Known pin/link, all current CENTRAL
Owned masks and existing S1 parent Intent/Job/Result. No Program/Ready backfill,
new state/key/accountant, creator, native dispatch or Unknown effect retry.
"""

from contextlib import contextmanager

from gpu_platform_agent.runtime_gpu_current import GPUCurrentError
from gpu_platform_agent.runtime_gpu_owned_graph import _restore_graph
from gpu_platform_agent.runtime_gpu_parent_stop import OriginalGPUParentStop


@contextmanager
def restore_installation_parent(
    journal, plan, *, actor, permission_remotes, clock, link_pin_port, manager
):
    """Only unstarted original parent stop; Known creator stop, no app effects.

    Unknown/existing parent or root effect never receives another native
    controller. After Known parent, close this graph and use restore_root_detach
    with its SAME original signed heads. No root pin is discovered or removed.
    """
    try:
        with _restore_graph(
            journal,
            plan,
            actor=actor,
            permission_remotes=permission_remotes,
            clock=clock,
            link_pin_port=link_pin_port,
            _installation_control_only=True,
        ) as graph:
            control = OriginalGPUParentStop(graph, manager)
            try:
                yield control
            finally:
                control.close()
    except Exception:
        raise GPUCurrentError() from None
