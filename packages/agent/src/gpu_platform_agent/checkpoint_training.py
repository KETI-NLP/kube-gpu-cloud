"""Versioned fixed DDP checkpoint acceptance program, separate from v1/v2."""

from importlib.resources import files

PROGRAM = """
import io, random, time, datetime
os.environ.update(NCCL_IB_DISABLE="1", NCCL_NET="Socket", NCCL_DEBUG="INFO", NCCL_SOCKET_IFNAME="eth0", NCCL_P2P_DISABLE="1", NCCL_SHM_DISABLE="1", TORCH_NCCL_ASYNC_ERROR_HANDLING="1", HOME="/tmp")
trace_start = time.monotonic()
def trace(stage): print("\\nGPU_PLATFORM_CHECKPOINT_TIMING " + json.dumps({"stage":stage,"elapsed":time.monotonic()-trace_start}), flush=True)
trace("before-torch")
import torch
trace("torch-imported")
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel
cfg = CONFIG
rank = cfg["rank"]
pod_uid = os.environ["GPU_PLATFORM_POD_UID"]
random.seed(1200 + rank)
torch.manual_seed(3400 + rank)
assert torch.cuda.is_available() and torch.cuda.device_count() == 1
torch.cuda.set_device(0)
torch.set_num_threads(1)
torch.cuda.manual_seed(5600 + rank)
trace("cuda-ready")
dist.init_process_group("nccl", init_method=cfg["rendezvous"], rank=rank, world_size=2, timeout=datetime.timedelta(seconds=25))
trace("collective-ready")
model = torch.nn.Linear(1, 1, bias=False).cuda()
with torch.no_grad(): model.weight.zero_()
model = DistributedDataParallel(model, device_ids=[0])
optimizer = torch.optim.SGD(model.parameters(), lr=0.05, momentum=0.9)
scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=2, gamma=0.8)
start = 0
if cfg["mode"] == "restore":
    expected = cfg["restore"]
    assert expected["binding_digest"] == cfg["binding_digest"]
    raw = CheckpointStore('/checkpoint', expected["source_attempt"], create=False).restore(expected, rank)
    saved = torch.load(io.BytesIO(raw), map_location='cpu', weights_only=True)
    assert saved["step"] == 2 and saved["rank"] == rank and saved["format"] == FORMAT
    model.module.load_state_dict(saved["model"], strict=True)
    optimizer.load_state_dict(saved["optimizer"])
    scheduler.load_state_dict(saved["scheduler"])
    torch.set_rng_state(saved["cpu_rng"])
    torch.cuda.set_rng_state(saved["cuda_rng"], 0)
    random.setstate(saved["python_rng"])
    start = saved["step"]
trace("state-ready")
steps = []
stop = 2 if cfg["mode"] == "save" else 6
for step in range(start, stop):
    # Exercise CPU RNG, rank-local CUDA RNG and Python RNG; resumed draws must match baseline.
    trace("step-start-"+str(step))
    cpu_draw = torch.rand(1).item()
    cuda_draw = torch.rand(1, device='cuda').item()
    python_draw = random.random()
    x = torch.tensor([[float(rank+1) + cpu_draw + cuda_draw + python_draw]], device='cuda')
    y = 2 * x
    optimizer.zero_grad()
    loss = (model(x)-y).square().mean()
    loss.backward()
    optimizer.step()
    scheduler.step()
    torch.cuda.synchronize()
    steps.append({'step':step+1,'weight':model.module.weight.item(),'momentum':optimizer.state[model.module.weight]['momentum_buffer'].item(),'lr':optimizer.param_groups[0]['lr'],'draws':[cpu_draw,cuda_draw,python_draw]})
if cfg["mode"] == "save":
    buffer = io.BytesIO()
    torch.save({'format':FORMAT,'rank':rank,'step':2,'model':model.module.state_dict(),'optimizer':optimizer.state_dict(),'scheduler':scheduler.state_dict(),'cpu_rng':torch.get_rng_state(),'cuda_rng':torch.cuda.get_rng_state(0),'python_rng':random.getstate()}, buffer)
    store = CheckpointStore('/checkpoint', cfg['attempt'])
    shard = store.shard(rank, pod_uid, buffer.getvalue())
    shards = [None, None]
    dist.all_gather_object(shards, shard)
    manifest = {'format':FORMAT,'source_attempt':cfg['attempt'],'binding_digest':cfg['binding_digest'],'step':2,'world_size':2,'shards':shards}
    committed = store.commit(manifest, rank)
    # No receipt is emitted until both ranks have fsynced and re-read their committed shard.
    dist.barrier()
    print('\\n' + MARKER + json.dumps({'rank':rank,'pod_uid':pod_uid,'manifest':manifest,'manifest_digest':committed}), flush=True)
weights = [torch.empty(1, device='cuda') for _ in range(2)]
dist.all_gather(weights, model.module.weight.detach().reshape(1))
assert abs(weights[0].item()-weights[1].item()) < 1e-6
print('\\nGPU_PLATFORM_CHECKPOINT_RESULT ' + json.dumps({'rank':rank,'mode':cfg['mode'],'start_step':start,'end_step':stop,'steps':steps,'weights':[x.item() for x in weights],'scheduler_last_epoch':scheduler.last_epoch,'torch':torch.__version__,'cuda':torch.version.cuda}), flush=True)
trace("result-complete")
dist.destroy_process_group()
"""


def command(config):
    import json

    source = files("gpu_platform_sdk").joinpath("checkpoint_v1.py").read_text()
    return source + "\n" + PROGRAM.replace("CONFIG", repr(json.loads(json.dumps(config))))
