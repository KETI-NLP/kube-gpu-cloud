"""Fixed one-GPU CUDA smoke profile, sharing immutable Job reconciliation with CPU."""

from gpu_platform_agent.cpu_jobs import CpuJobs


class GpuJobs(CpuJobs):
    runtime = "kubernetes-gpu-experimental"
    gpu_units = 1
    cpu_millicores = 1000
    memory_bytes = 2147483648
    container_name = "gpu"
    command = "import torch; assert torch.cuda.is_available(); assert torch.cuda.device_count()==1; x=torch.arange(1024,device='cuda',dtype=torch.float32).reshape(32,32); y=x@x.T; torch.cuda.synchronize(); assert torch.isfinite(y).all().item(); print({'profile':'gpu-smoke','cuda':torch.version.cuda,'device':torch.cuda.get_device_name(0),'sum':y.sum().item()},flush=True)"

    def __init__(self, api, config):
        super().__init__(api, config)
        hold = config.values.get("gpu_smoke_hold_seconds", 0)
        # Operator-pinned, bounded validation option. Default v1 manifests remain byte-identical.
        if hold:
            self.command = self.command + f"; import time; time.sleep({hold})"

    def preflight(self):
        super().preflight()
        node = self.api.request("GET", "/api/v1/nodes/" + self.config["node_name"])
        if int(node.get("status", {}).get("allocatable", {}).get("nvidia.com/gpu", "0")) < 1:
            from gpu_platform_agent.journal import ProtocolError

            raise ProtocolError("selected node has no allocatable NVIDIA GPU")
