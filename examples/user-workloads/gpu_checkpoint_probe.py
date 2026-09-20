"""User-owned CUDA/NCCL model: uninterrupted four steps versus save at two and restore."""

import json
import os
from datetime import timedelta

import torch
import torch.distributed as dist
from gpu_platform_sdk.user_checkpoint import restore, save
from gpu_platform_sdk.user_reporting import Reporter
from torch.nn.parallel import DistributedDataParallel


def main():
    torch.set_num_threads(1)
    if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
        raise ValueError("exactly one assigned CUDA device required")
    torch.cuda.set_device(0)
    rank = int(os.environ["RANK"])
    if int(os.environ["WORLD_SIZE"]) != 2:
        raise ValueError("two ranks required")
    resumed = bool(os.environ.get("GPU_PLATFORM_RESTORE_MANIFEST"))
    mode = "restore" if resumed else os.environ["CHECKPOINT_CASE"]
    start, weight = 0, 0.0
    if resumed:
        state = json.loads(restore("user-linear-json-v1"))
        if state != {"rank": rank, "step": 2, "weight": 1.5, "learning_rate": 0.1}:
            raise ValueError("checkpoint user-state mismatch")
        start, weight = state["step"], state["weight"]
    stop = 2 if mode == "save" else 4
    dist.init_process_group("nccl", timeout=timedelta(seconds=20))
    try:
        model = torch.nn.Linear(1, 1, bias=False, device="cuda")
        with torch.no_grad():
            model.weight.fill_(weight)
        model = DistributedDataParallel(model, device_ids=[0])
        optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
        x = torch.tensor([[float(rank + 1)]], device="cuda")
        reporter = Reporter()
        progress = reporter.report(start, 4, phase="fit")
        for step in range(start + 1, stop + 1):
            optimizer.zero_grad()
            ((model(x) - 2 * x) ** 2).mean().backward()
            optimizer.step()
            progress = reporter.report(step, 4, phase="fit")
        weight = model.module.weight.detach().item()
        expected = 2 * (1 - 0.5**stop)
        peers = [torch.zeros(1, device="cuda") for _ in range(2)]
        dist.all_gather(peers, torch.tensor([weight], device="cuda"))
        if any(abs(value.item() - expected) > 1e-6 for value in peers):
            raise ValueError("all-rank training mismatch")
        if mode in {"save", "restore"}:
            save(
                json.dumps(
                    {"rank": rank, "step": stop, "weight": weight, "learning_rate": 0.1},
                    sort_keys=True,
                ).encode(),
                "user-linear-json-v1",
                progress,
            )
        reporter.close()
        print(
            "USER_CHECKPOINT_RESULT "
            + json.dumps(
                {
                    "rank": rank,
                    "mode": mode,
                    "start": start,
                    "stop": stop,
                    "weight": weight,
                    "device": "cuda",
                    "backend": dist.get_backend(),
                }
            ),
            flush=True,
        )
    finally:
        dist.destroy_process_group()


if __name__ == "__main__":
    main()
