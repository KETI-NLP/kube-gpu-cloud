"""Fixed first inference profile; a validated plan never reserves resources or starts serving."""

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
PROFILE = "qwen25-05b-lws-v1"
IMAGES = {
    "amd64": "docker.io/vllm/vllm-openai@sha256:3e10e8189823e0f7ae4620c271bcdaaf64127ec7d0edc351591a508498b7684a",
    "arm64": "docker.io/vllm/vllm-openai@sha256:31caef6cba711dd69656afe988b8e85f976cd866061964489543f73bddd6bead",
}


def plan(project_id, max_allocated_seconds):
    if type(max_allocated_seconds) is not int or not 60 <= max_allocated_seconds <= 1800:
        raise ValueError("serving trial duration must be 60..1800 seconds")
    return {
        "project_id": str(project_id),
        "profile": PROFILE,
        "state": "PlannedNotAdmitted",
        "model": {"id": MODEL, "revision": REVISION, "trust_remote_code": False},
        "runtime": {
            "volcano": "1.15.2",
            "lws": "0.10.0",
            "vllm": "0.29.0-cu129",
            "images": IMAGES.copy(),
            "tensor_parallel_size": 1,
            "pipeline_parallel_size": 2,
            "dtype": "float16",
        },
        "resources": {
            "replica_groups": 1,
            "nodes_per_group": 2,
            "gpu_per_node": 1,
            "cpu_millicores_per_node": 2000,
            "memory_bytes_per_node": 8589934592,
        },
        "max_allocated_seconds": max_allocated_seconds,
        "resource_upper_bound": {"gpu_seconds": 2 * max_allocated_seconds},
        "reservation_created": False,
        "credit_quote": None,
        "endpoint": None,
        "execution_enabled": False,
        "required_checks": [
            "CurrentClusterAndNodeIdentity",
            "ImageAndModelCapacity",
            "DistributedEngineCompatibility",
            "AtomicQuotaAndCreditAdmission",
            "DurableGroupDeadlineAndRelease",
            "AuthenticatedInferenceGateway",
        ],
    }
