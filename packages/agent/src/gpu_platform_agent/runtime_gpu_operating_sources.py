"""Original operating source installation; no ALL-driver or incoming factory.

Retain the existing source before member IO, select BEFORE AllocationAttempt,
then bind its concrete producer after original Open. No new keys or accounting.
"""

import json
import os
from dataclasses import asdict
from typing import cast

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import sha, shape, uuid
from gpu_platform_evidence.operational_release import CAPABILITY

from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator
from gpu_platform_agent.runtime_gpu_allocation import OriginalGPUAllocationIssuer
from gpu_platform_agent.runtime_gpu_node import GPUNode
from gpu_platform_agent.runtime_gpu_operational_fact import OriginalGPUOperationalReleaseFactIssuer
from gpu_platform_agent.runtime_gpu_release_fact import check
from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource
from gpu_platform_agent.runtime_release_source import inputs as source_inputs

PROFILE = "runtime-gpu-original-operating-source/v1"


def inputs(value, *, owner_uid=None):
    value = json.loads(canonical(value))
    shape(value, "profile session_id source")
    check(value["profile"] == PROFILE)
    uuid(value["session_id"])
    source_inputs(value["source"], owner_uid=owner_uid)
    return value


class OriginalGPUOperatingSources:
    def __init__(self, owner, value):
        check(type(owner) is OriginalDaemonCreator)
        self.owner, self.pid, self.raw = owner, os.getpid(), canonical(inputs(value))
        self.source = None
        self.source_pin = None
        self.node_pin = None
        self.closed = False
        self.pin = owner, self.pid, self.raw
        with owner.metadata:
            owner.current()
            check(owner.gpu_release_sources is None and owner.gpu_driver_inventory is None)
            owner.gpu_release_sources = self  # Retain partial custody before credential IO.
            self.source = self.source_pin = RuntimeReleaseSource(
                json.loads(self.raw)["source"], threadsafe=True
            )
            r = self.source.box.registered["registration"]
            check(r["capabilities"] == [CAPABILITY] and r["scope"] == asdict(owner.scope))
            self.current()

    def __repr__(self):
        return "OriginalGPUOperatingSources()"

    def current(self):
        check(
            type(self) is OriginalGPUOperatingSources
            and self.pid == os.getpid()
            and not self.closed
        )
        check(self.pin == (self.owner, self.pid, self.raw))
        check(self.owner.gpu_release_sources is self and self.owner.gpu_driver_inventory is None)
        check(type(self.source) is RuntimeReleaseSource and self.source is self.source_pin)
        self.owner.current()
        cast(RuntimeReleaseSource, self.source).current()

    def _node(self, node, bootstrap_sha256):
        check(type(node) is GPUNode)
        sha(bootstrap_sha256)
        self.current()
        allocation = node.handler.authority.gpu_allocation_issuer
        check(
            type(allocation) is OriginalGPUAllocationIssuer
            and allocation.creation_lease.owner is self.owner
        )
        allocation._binding()
        check(
            cast(RuntimeReleaseSource, self.source).remote.token != allocation.reader.remote.token
        )
        if self.node_pin is None:
            self.node_pin = node, node.target_sha256, bootstrap_sha256
        check(self.node_pin == (node, node.target_sha256, bootstrap_sha256))
        return allocation

    def select(self, node, bootstrap_sha256):
        check(self.pid == os.getpid())
        with self.owner.metadata, node.handler.authority.lease(node.handler.native.target, "state"):
            allocation = self._node(node, bootstrap_sha256)
            check(allocation.driver_lifecycle is None)
            allocation.select_operational_release(
                self.source, session_id=json.loads(self.raw)["session_id"]
            )
            self.current()

    def bind(self, node, bootstrap_sha256):
        check(self.pid == os.getpid())
        with self.owner.metadata, node.handler.authority.lease(node.handler.native.target, "state"):
            allocation = self._node(node, bootstrap_sha256)
            allocation._claimed()
            original = node.handler.authority.gpu_operational_fact_issuer
            if original is None:
                original = OriginalGPUOperationalReleaseFactIssuer(
                    node,
                    self.source,
                    session_id=json.loads(self.raw)["session_id"],
                    bootstrap_sha256=bootstrap_sha256,
                )
            check(
                type(original) is OriginalGPUOperationalReleaseFactIssuer
                and original.source is self.source
            )
            check(original.node is node and original.policy["bootstrap_sha256"] == bootstrap_sha256)
            check(original.policy["session_id"] == json.loads(self.raw)["session_id"])
            original._binding()
            self.current()

    def close(self):
        check(self.pid == os.getpid())
        if self.source is not None:
            self.source.close()
        self.closed = True
