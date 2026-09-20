"""CPU/Gloo lifecycle probe: user-owned delay/failure, never changes node state."""

import json
import os
import time
from datetime import timedelta

import torch
import torch.distributed as dist
from gpu_platform_sdk.user_reporting import Reporter


def main():
    mode = os.environ["TRAINING_CASE"]
    if mode not in {"cancel", "deadline", "rank-failure", "restart"}:
        raise ValueError("bounded probe case required")
    rank = int(os.environ["RANK"])
    if int(os.environ["WORLD_SIZE"]) != 2:
        raise ValueError("two ranks required")
    torch.set_num_threads(1)
    dist.init_process_group("gloo", timeout=timedelta(seconds=20))
    value = torch.tensor([float(rank + 1)])
    dist.all_reduce(value)
    if value.item() != 3:
        raise ValueError("collective mismatch")
    print("USER_CPU_FAULT_READY " + json.dumps({"case": mode, "rank": rank, "sum": 3}), flush=True)
    count = 15 if mode == "restart" else 30
    reporter = Reporter()
    reporter.report(0, count, phase="hold")
    for step in range(1, count + 1):
        time.sleep(2)
        reporter.report(step, count, phase="hold")
        if mode == "rank-failure" and rank == 1 and step == 6:
            reporter.close()
            raise RuntimeError("deliberate user rank1 failure after CPU collective")
    reporter.close()
    print("USER_CPU_FAULT_COMPLETE " + json.dumps({"case": mode, "rank": rank}), flush=True)
    dist.destroy_process_group()


if __name__ == "__main__":
    main()
