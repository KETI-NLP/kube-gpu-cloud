"""Fixed CUDA DDP acceptance program; embedded in pinned rank Jobs, no user source."""

PROGRAM = """
import os
os.environ.update(NCCL_IB_DISABLE="1", NCCL_NET="Socket", NCCL_DEBUG="INFO", NCCL_SOCKET_IFNAME="eth0", NCCL_P2P_DISABLE="1", NCCL_SHM_DISABLE="1", TORCH_NCCL_ASYNC_ERROR_HANDLING="1", HOME="/tmp")
import datetime, json, platform, time
import torch
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel
rank = RANK
assert torch.cuda.is_available() and torch.cuda.device_count() == 1
torch.set_num_threads(1)
torch.cuda.set_device(0)
dist.init_process_group("nccl", init_method=RENDEZVOUS, rank=rank, world_size=2, timeout=datetime.timedelta(seconds=25))
model = torch.nn.Linear(1, 1, bias=False).cuda()
with torch.no_grad(): model.weight.zero_()
model = DistributedDataParallel(model, device_ids=[0])
optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
x = torch.tensor([[float(rank + 1)]], device="cuda")
y = 2 * x
steps = []
for step in range(3):
    optimizer.zero_grad()
    loss = (model(x) - y).square().mean()
    loss.backward()
    gradient = model.module.weight.grad.item()
    expected_gradient = -10.0 / (2 ** step)
    assert abs(gradient - expected_gradient) < 0.0001, (rank, step, gradient)
    optimizer.step()
    steps.append({"step": step, "gradient": gradient, "weight": model.module.weight.item()})
weight = model.module.weight.detach().reshape(1)
peers = [torch.empty_like(weight) for _ in range(2)]
dist.all_gather(peers, weight)
assert all(abs(p.item() - 1.75) < 0.0001 for p in peers)
torch.cuda.synchronize()
print(json.dumps({"profile":"ddp-smoke-v1", "rank":rank, "world_size":2, "architecture":platform.machine(), "torch":torch.__version__, "cuda":torch.version.cuda, "nccl":torch.cuda.nccl.version(), "device":torch.cuda.get_device_name(0), "compute_capability":torch.cuda.get_device_capability(0), "steps":steps, "weights":[p.item() for p in peers]}), flush=True)
dist.destroy_process_group()
time.sleep(HOLD_SECONDS)
"""


def command(rank, rendezvous, hold_seconds):
    return (
        PROGRAM.replace("rank = RANK", f"rank = {rank}")
        .replace("RENDEZVOUS", repr(rendezvous))
        .replace("HOLD_SECONDS", str(hold_seconds))
    )
