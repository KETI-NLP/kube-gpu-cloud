"""Framework-neutral hashing of actual dense tensor bytes, never model names or files."""

import hashlib
import math
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from gpu_platform_evidence import canonical, digest

ITEM_BYTES = {
    "bool": 1,
    "uint8": 1,
    "int8": 1,
    "int16": 2,
    "int32": 4,
    "int64": 8,
    "float16": 2,
    "bfloat16": 2,
    "float32": 4,
    "float64": 8,
    "complex64": 8,
    "complex128": 16,
}
MAX_CHUNK = 1024 * 1024
DOMAIN = b"gpu-platform:loaded-tensor-inventory:v1\x00"


@dataclass(frozen=True)
class TensorBytes:
    """An adapter supplies C-order, little-endian bytes while holding its mutation barrier.

    Include every named parameter and persistent buffer, including tied aliases. Exotic
    layouts/quantization need a separately versioned adapter; do not guess their encoding.
    """

    name: str
    kind: str
    dtype: str
    shape: tuple[int, ...]
    chunks: Callable[[], Iterable[bytes]]

    def metadata(self):
        if (
            not isinstance(self.name, str)
            or not self.name
            or len(self.name.encode("utf-8")) > 1024
            or any(ord(c) < 32 for c in self.name)
            or self.kind not in {"parameter", "buffer"}
            or self.dtype not in ITEM_BYTES
            or not isinstance(self.shape, tuple)
            or len(self.shape) > 32
            or any(type(d) is not int or not 0 <= d <= 2**40 for d in self.shape)
        ):
            raise ValueError("unsupported tensor metadata")
        size = math.prod(self.shape) * ITEM_BYTES[self.dtype]
        return {
            "name": self.name,
            "kind": self.kind,
            "dtype": self.dtype,
            "shape": list(self.shape),
            "encoding": "dense-c-little-endian-v1",
            "nbytes": size,
        }


@dataclass(frozen=True)
class TensorSummary:
    inventory_sha256: str
    tensor_count: int
    total_bytes: int


def measure_tensors(
    tensors: Iterable[TensorBytes], *, max_bytes: int, max_tensors: int, deadline: float
) -> TensorSummary:
    """Bound metadata and copied chunks; a supervisor must bound blocking adapter calls."""
    if (
        type(max_bytes) is not int
        or not 0 <= max_bytes <= 2**50
        or type(max_tensors) is not int
        or not 1 <= max_tensors <= 100_000
        or not math.isfinite(deadline)
    ):
        raise ValueError("invalid measurement bounds")

    def check_time():
        if time.monotonic() >= deadline:
            raise TimeoutError("tensor measurement deadline exceeded")

    check_time()
    inventory: dict[str, tuple[TensorBytes, dict]] = {}
    total = 0
    for tensor in tensors:
        check_time()
        meta = tensor.metadata()
        if tensor.name in inventory or len(inventory) >= max_tensors:
            raise ValueError("duplicate tensor or inventory limit exceeded")
        total += meta["nbytes"]
        if total > max_bytes:
            raise ValueError("tensor byte budget exceeded")
        inventory[tensor.name] = tensor, meta
    if not inventory:
        raise ValueError("empty loaded inventory")
    root = hashlib.sha256(DOMAIN)
    for name in sorted(inventory):
        check_time()
        tensor, meta = inventory[name]
        content = hashlib.sha256()
        size = 0
        for chunk in tensor.chunks():
            check_time()
            if type(chunk) is not bytes or not 0 < len(chunk) <= MAX_CHUNK:
                raise ValueError("bounded immutable byte chunks required")
            size += len(chunk)
            if size > meta["nbytes"]:
                raise ValueError("tensor stream exceeds declared shape")
            content.update(chunk)
        check_time()
        if size != meta["nbytes"]:
            raise ValueError("incomplete tensor stream")
        record = canonical({**meta, "content_sha256": content.hexdigest()})
        root.update(len(record).to_bytes(8, "big"))
        root.update(record)
    check_time()
    return TensorSummary(
        digest(
            {
                "contract": "loaded-tensor-inventory-v1",
                "entries_sha256": root.hexdigest(),
                "tensor_count": len(inventory),
                "total_bytes": total,
            }
        ),
        len(inventory),
        total,
    )
