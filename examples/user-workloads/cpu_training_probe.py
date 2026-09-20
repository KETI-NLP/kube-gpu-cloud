"""Small user-owned CPU/Gloo DDP program; no CUDA, network downloads or persistence."""

import json
import os
from datetime import timedelta

import torch
import torch.distributed as dist
from gpu_platform_sdk.user_reporting import Reporter
from torch.nn.parallel import DistributedDataParallel


def main():
    torch.set_num_threads(1)
    rank = int(os.environ["RANK"])
    target = int(os.environ["TRAINING_TARGET"])
    if target not in (2, 3) or int(os.environ["WORLD_SIZE"]) != 2:
        raise ValueError("bounded two-rank probe required")
    dist.init_process_group("gloo", timeout=timedelta(seconds=20))
    try:
        model = torch.nn.Linear(1, 1, bias=False, device="cpu")
        with torch.no_grad():
            model.weight.zero_()
        model = DistributedDataParallel(model)
        optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
        x = torch.tensor([[float(rank + 1)]], device="cpu")
        reporter = Reporter()
        reporter.report(0, 3, phase="fit")
        for step in range(1, 4):
            optimizer.zero_grad()
            loss = ((model(x) - target * x) ** 2).mean()
            loss.backward()
            optimizer.step()
            reporter.report(step, 3, phase="fit")
        weight = model.module.weight.detach().item()
        expected = target * (1 - 0.5**3)
        if abs(weight - expected) > 1e-6:
            raise ValueError("distributed gradient/result mismatch")
        values = [torch.zeros(1) for _ in range(2)]
        dist.all_gather(values, torch.tensor([weight]))
        if any(abs(v.item() - expected) > 1e-6 for v in values):
            raise ValueError("all-rank numerical result mismatch")
        reporter.close()
        print(
            "USER_CPU_TRAINING_RESULT "
            + json.dumps(
                {
                    "rank": rank,
                    "world_size": 2,
                    "target": target,
                    "weight": weight,
                    "expected": expected,
                    "steps": 3,
                    "device": "cpu",
                    "backend": dist.get_backend(),
                }
            ),
            flush=True,
        )
    finally:
        dist.destroy_process_group()


if __name__ == "__main__":
    main()
