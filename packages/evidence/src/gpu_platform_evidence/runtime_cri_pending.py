"""Unissued read identity, not a protobuf config/request or native grant.

No serialization to CRI. The agent binds this to the original current Pod before
listener readiness. It exists only while there is NO Run and NO CID/Create.
"""

from dataclasses import dataclass

from gpu_platform_evidence.node_observation import require, uuid


@dataclass(frozen=True)
class PendingPodMetadata:
    name: str
    uid: str
    namespace: str
    attempt: int = 0

    def validate(self):
        require(
            all(
                type(v) is str and 0 < len(v.encode()) <= 253 and "\0" not in v
                for v in (self.name, self.uid, self.namespace)
            )
        )
        uuid(self.uid)
        require(type(self.attempt) is int and self.attempt == 0)


@dataclass(frozen=True)
class PendingPodConfig:
    metadata: PendingPodMetadata
    label_items: tuple[tuple[str, str], ...]
    annotation_items: tuple[tuple[str, str], ...]

    @property
    def labels(self):
        return dict(self.label_items)

    @property
    def annotations(self):
        return dict(self.annotation_items)

    def validate(self):
        require(type(self.metadata) is PendingPodMetadata)
        self.metadata.validate()
        for items in (self.label_items, self.annotation_items):
            require(type(items) is tuple and len(items) <= 256)
            require(
                all(
                    type(v) is tuple
                    and len(v) == 2
                    and all(
                        type(s) is str and len(s.encode()) <= 32768 and "\0" not in s for s in v
                    )
                    and bool(v[0])
                    for v in items
                )
            )
            require(len(dict(items)) == len(items))


@dataclass(frozen=True)
class PendingSandboxIdentity:
    config: PendingPodConfig
    runtime_handler: str

    def validate(self):
        require(type(self.config) is PendingPodConfig)
        self.config.validate()
        require(
            type(self.runtime_handler) is str
            and 0 < len(self.runtime_handler.encode()) <= 253
            and "\0" not in self.runtime_handler
        )
