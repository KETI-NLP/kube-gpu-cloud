"""Trusted original three-source installation, no incoming fact/provider factory.

Retained before member IO, bound only to the original host's installed node and
bootstrap AFTER original Open. Never regenerates keys, claims or source history.
"""

import json
import os
from dataclasses import asdict

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import shape, uuid

from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator
from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
from gpu_platform_agent.runtime_gpu_deadline_fact import OriginalGPUDeadlineFactIssuer
from gpu_platform_agent.runtime_gpu_driver import OriginalGPUDriverInventory
from gpu_platform_agent.runtime_gpu_fence_fact import OriginalGPULaunchFenceFactIssuer
from gpu_platform_agent.runtime_gpu_node import GPUNode
from gpu_platform_agent.runtime_gpu_physical_fact import OriginalGPUPhysicalReleaseFactIssuer
from gpu_platform_agent.runtime_gpu_release_fact import check
from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource
from gpu_platform_agent.runtime_release_source import inputs as source_inputs

PROFILE = "runtime-gpu-original-release-sources/v1"
CLASSES = (
    ("independent_deadline", OriginalGPUDeadlineFactIssuer, "gpu_deadline_fact_issuer"),
    ("launch_fence", OriginalGPULaunchFenceFactIssuer, "gpu_fence_fact_issuer"),
    ("physical_release", OriginalGPUPhysicalReleaseFactIssuer, "gpu_physical_fact_issuer"),
)


def inputs(value):
    value = json.loads(canonical(value))
    shape(value, "profile independent_deadline launch_fence physical_release")
    check(value["profile"] == PROFILE)
    for capability, _, _ in CLASSES:
        item = value[capability]
        shape(item, "session_id source")
        uuid(item["session_id"])
        source_inputs(item["source"])
    for name in ("directory", "key_file", "registration_file"):
        check(len({value[c]["source"][name] for c, _, _ in CLASSES}) == 3)
    check(len({value[c]["session_id"] for c, _, _ in CLASSES}) == 3)
    return value


class OriginalGPUReleaseSources:
    def __init__(self, owner, driver, value):
        check(type(owner) is OriginalDaemonCreator and type(driver) is OriginalGPUDriverInventory)
        check(not getattr(driver, "is_rm", False))  # Incomplete RM observation cannot arm sources.
        check(driver is owner.gpu_driver_inventory and driver.owner is owner)
        self.owner, self.driver, self.pid = owner, driver, os.getpid()
        self.raw = canonical(inputs(value))
        self.sources: dict[str, RuntimeReleaseSource] = {}
        self.sources_pin: tuple[tuple[str, RuntimeReleaseSource], ...] = ()
        self.nodes: dict[str, tuple[GPUNode, str]] = {}
        self.nodes_pin: tuple[tuple[str, tuple[GPUNode, str]], ...] = ()
        self.closed = False
        self.pin = owner, driver, self.pid, self.raw
        with owner.metadata:
            check(owner.gpu_release_sources is None)
            # Verify the EXISTING complete inventory backend before opening any
            # release credential/outbox. current() alone only pins identity; it
            # cannot detect an unsupported ALL query/architecture. This sample
            # is NOT quiescence, a pre-Close witness or cached release authority.
            # Call the concrete provider, never an instance-supplied callback.
            OriginalGPUDriverInventory.inventory(driver)
            driver.current()
            check(owner.gpu_release_sources is None and owner.gpu_driver_inventory is driver)
            owner.gpu_release_sources = self  # Retain partial originals before credential IO.
            value = json.loads(self.raw)
            for capability, _, _ in CLASSES:
                source = RuntimeReleaseSource(value[capability]["source"], threadsafe=True)
                self.sources[capability] = source
                self.sources_pin = tuple(self.sources.items())
                source.current()
                registered = source.box.registered["registration"]
                check(registered["capabilities"] == [capability])
                check(registered["scope"] == asdict(owner.scope))
            for name in ("source_id", "principal", "public_key"):
                check(
                    len({s.box.registered["registration"][name] for s in self.sources.values()})
                    == 3
                )
            check(len({s.remote.token for s in self.sources.values()}) == 3)
            self.current()

    def __repr__(self):
        return "OriginalGPUReleaseSources()"

    def _local(self):
        check(self.pid == os.getpid() and not self.closed)
        check(
            type(self) is OriginalGPUReleaseSources
            and self.pin == (self.owner, self.driver, self.pid, self.raw)
        )
        check(
            self.owner.gpu_release_sources is self
            and self.owner.gpu_driver_inventory is self.driver
        )
        check(tuple(self.sources.items()) == self.sources_pin and len(self.sources) == 3)
        check(tuple(self.nodes.items()) == self.nodes_pin)

    def current(self):
        self._local()
        self.owner.current()
        self.driver.current()
        for source in self.sources.values():
            source.current()
        self._local()

    def bind(self, node, bootstrap_sha256):
        self._local()  # Before original locks; no fork adoption.
        check(type(node) is GPUNode)
        with self.owner.metadata, node.handler.authority.lease(node.handler.native.target, "state"):
            self.current()
            allocation = node.handler.authority.gpu_allocation_issuer
            check(
                type(allocation) is OriginalGPUAllocationIssuer
                and allocation.creation_lease.owner is self.owner
            )
            allocation._binding()
            allocation._claimed()
            check(
                all(s.remote.token != allocation.reader.remote.token for s in self.sources.values())
            )
            check(node.handler.native.gpu_spec.mapping == self.driver.mapping)
            target = node.target_sha256
            if target not in self.nodes:
                check(not self.nodes)  # One original execution/session, no reuse across members.
                self.nodes[target] = (node, bootstrap_sha256)
                self.nodes_pin = tuple(self.nodes.items())
            check(self.nodes[target] == (node, bootstrap_sha256))
            value = json.loads(self.raw)
            for capability, cls, slot in CLASSES:
                original = getattr(node.handler.authority, slot)
                if original is None:
                    original = cls(
                        node,
                        self.sources[capability],
                        session_id=value[capability]["session_id"],
                        bootstrap_sha256=bootstrap_sha256,
                    )
                check(
                    type(original) is cls
                    and original.node is node
                    and original.source is self.sources[capability]
                )
                check(
                    original.policy["bootstrap_sha256"] == bootstrap_sha256
                    and original.policy["session_id"] == value[capability]["session_id"]
                )
                original._binding()
            self.current()

    def close(self):
        check(self.pid == os.getpid())
        # Metadata only; same original sources/raw and host/root/claim retained.
        for source in self.sources.values():
            source.close()
        self.closed = True
