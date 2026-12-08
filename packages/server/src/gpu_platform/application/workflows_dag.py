"""DAG Dependency Pipelines (after_ok/after_fail/after_any), OOM Auto-Mitigation Retries, and Slurm-Style Job Arrays."""

from __future__ import annotations

import re
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_DAGS = "v2_3_workflow_dags"
_NS_ARRAYS = "v2_3_job_arrays"
_ARRAY_SPEC_RE = re.compile(r"^(\d+)-(\d+)(?::(\d+))?(?:%(\d+))?$")
_VALID_CONDITIONS = frozenset({"after_ok", "after_fail", "after_any"})
_SKU_ESCALATION: dict[str, str] = {
    "NVIDIA-L4-24GB": "NVIDIA-A100-40GB",
    "NVIDIA-A100-40GB": "NVIDIA-A100-80GB",
    "NVIDIA-A100-80GB": "NVIDIA-H100-80GB",
    "NVIDIA-H100-80GB": "NVIDIA-H200-141GB",
}


def parse_job_array_spec(spec: str) -> tuple[list[int], int]:
    """Parse Slurm-style array spec such as '0-15%4' or '1-10:2%3' -> (indices, max_concurrent)."""
    m = _ARRAY_SPEC_RE.fullmatch(spec.strip())
    if not m:
        raise ValueError("Invalid array spec; expected '<start>-<end>[:<step>][%<max_concurrent>]'")
    start, end = int(m.group(1)), int(m.group(2))
    step = int(m.group(3) or "1")
    if step <= 0 or end < start:
        raise ValueError("Array spec requires end >= start and step >= 1")
    indices = list(range(start, end + 1, step))
    if len(indices) > 1000:
        raise ValueError("Job array supports at most 1000 tasks per array")
    max_conc = int(m.group(4) or str(len(indices)))
    if max_conc < 1:
        raise ValueError("max_concurrent must be >= 1")
    return indices, min(max_conc, len(indices))


def _validate_acyclic(nodes: list[dict[str, Any]]) -> list[str]:
    """Kahn's topological sort verifying zero cycles and valid dependency references."""
    by_id: dict[str, dict[str, Any]] = {}
    for n in nodes:
        nid = str(n.get("id", "")).strip()
        if not nid or nid in by_id:
            raise ValueError(f"Each DAG node requires a unique non-empty id (got '{nid}')")
        by_id[nid] = n
    indeg: dict[str, int] = {nid: 0 for nid in by_id}
    children: dict[str, list[str]] = {nid: [] for nid in by_id}
    for nid, n in by_id.items():
        for dep in n.get("depends_on") or []:
            dep_id = str(dep)
            if dep_id not in by_id:
                raise ValueError(f"Node '{nid}' depends on unknown node '{dep_id}'")
            indeg[nid] += 1
            children[dep_id].append(nid)
    queue = [nid for nid, d in indeg.items() if d == 0]
    order: list[str] = []
    while queue:
        cur = queue.pop(0)
        order.append(cur)
        for ch in children[cur]:
            indeg[ch] -= 1
            if indeg[ch] == 0:
                queue.append(ch)
    if len(order) != len(by_id):
        raise ValueError("CyclicDependency: DAG contains a dependency cycle")
    return order


class WorkflowDagManager:
    """Durable manager for DAG dependency pipelines, OOM auto-mitigation retries, and Job Arrays."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        metrics_registry=None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._metrics = metrics_registry

    # --- DAG Dependency Pipelines ---
    def create_dag(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        name: str,
        nodes: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if not name.strip() or not nodes:
            raise ValueError("name and non-empty nodes list are required")
        topo_order = _validate_acyclic(nodes)
        dag_id = f"dag_{uuid4().hex[:16]}"
        node_map: dict[str, dict[str, Any]] = {}
        for raw in nodes:
            nid = str(raw["id"]).strip()
            deps = [str(d) for d in (raw.get("depends_on") or [])]
            cond = str(raw.get("condition", "after_ok")).strip().lower()
            if cond not in _VALID_CONDITIONS:
                raise ValueError(
                    f"Unsupported condition '{cond}'; expected {sorted(_VALID_CONDITIONS)}"
                )
            oom_pol = dict(raw.get("oom_retry_policy") or {})
            env = dict(raw.get("env") or {})
            node_map[nid] = {
                "id": nid,
                "depends_on": deps,
                "condition": cond,
                "gpus": int(raw.get("gpus", 1)),
                "gpu_sku": str(raw.get("gpu_sku", "NVIDIA-A100-80GB")),
                "image": str(raw.get("image", "")),
                "command": list(raw.get("command") or []),
                "env": env,
                "oom_retry_policy": {
                    "max_retries": int(oom_pol.get("max_retries", 0)),
                    "scale_batch_factor": float(oom_pol.get("scale_batch_factor", 0.5)),
                    "escalate_vram_sku": bool(oom_pol.get("escalate_vram_sku", False)),
                },
                "retries_used": 0,
                "state": "Ready" if not deps else "Waiting",
                "last_error": "",
            }
        doc: dict[str, Any] = {
            "id": dag_id,
            "tenant_id": tenant_id,
            "owner_id": owner_id,
            "name": name.strip(),
            "state": "Running",
            "topological_order": topo_order,
            "nodes": node_map,
            "created_at": datetime.now(UTC).isoformat(),
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_DAGS, dag_id, doc, tenant_id=tenant_id)
        return doc

    def get_dag(self, dag_id: str, *, tenant_id: str) -> dict[str, Any] | None:
        doc = self._store.get(_NS_DAGS, dag_id)
        if doc is None or str(doc.get("tenant_id")) != tenant_id:
            return None
        return doc

    def list_dags(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_DAGS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def update_node_status(
        self,
        dag_id: str,
        node_id: str,
        *,
        tenant_id: str,
        status: str,
        error: str = "",
    ) -> dict[str, Any]:
        norm = status.strip()
        if norm not in {"Succeeded", "Failed", "OomKilled", "Running"}:
            raise ValueError("status must be Succeeded, Failed, OomKilled, or Running")
        with self._lock:
            doc = self._store.get(_NS_DAGS, dag_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                raise KeyError("DagNotFound")
            nodes: dict[str, dict[str, Any]] = doc["nodes"]
            if node_id not in nodes:
                raise KeyError("NodeNotFound")
            node = nodes[node_id]

            # OOM Auto-Mitigation: cut batch size & double grad_accum (and optionally escalate SKU)
            oom_action: dict[str, Any] | None = None
            if norm == "OomKilled":
                pol = node["oom_retry_policy"]
                if int(node["retries_used"]) < int(pol["max_retries"]):
                    node["retries_used"] = int(node["retries_used"]) + 1
                    env = dict(node.get("env") or {})
                    old_bs = int(env.get("BATCH_SIZE", 32))
                    factor = float(pol.get("scale_batch_factor", 0.5))
                    new_bs = max(1, int(round(old_bs * factor)))
                    old_ga = int(env.get("GRAD_ACCUM_STEPS", 1))
                    new_ga = max(1, int(round(old_ga / max(0.1, factor))))
                    env["BATCH_SIZE"] = str(new_bs)
                    env["GRAD_ACCUM_STEPS"] = str(new_ga)
                    node["env"] = env
                    old_sku = str(node["gpu_sku"])
                    if pol.get("escalate_vram_sku") and old_sku in _SKU_ESCALATION:
                        node["gpu_sku"] = _SKU_ESCALATION[old_sku]
                    node["state"] = "RetryingOomMitigated"
                    node["last_error"] = error or "CUDA OutOfMemoryError mitigated automatically"
                    oom_action = {
                        "retry_attempt": node["retries_used"],
                        "batch_size": f"{old_bs} -> {new_bs}",
                        "grad_accum_steps": f"{old_ga} -> {new_ga}",
                        "gpu_sku": node["gpu_sku"],
                    }
                    if self._metrics is not None and hasattr(self._metrics, "inc_oom_retries"):
                        self._metrics.inc_oom_retries()
                else:
                    node["state"] = "Failed"
                    node["last_error"] = error or "OomKilled (retries exhausted)"
            else:
                node["state"] = norm
                if error:
                    node["last_error"] = error
                if (
                    norm == "Succeeded"
                    and self._metrics is not None
                    and hasattr(self._metrics, "inc_dag_nodes_completed")
                ):
                    self._metrics.inc_dag_nodes_completed()

            # Propagate readiness or cascading skip across topological order
            terminal_states = {"Succeeded", "Failed", "SkippedUpstreamFailed"}
            for nid in doc["topological_order"]:
                cur = nodes[nid]
                if cur["state"] != "Waiting":
                    continue
                dep_states = [nodes[d]["state"] for d in cur["depends_on"]]
                if not all(s in terminal_states for s in dep_states):
                    continue
                cond = cur["condition"]
                if cond == "after_ok":
                    cur["state"] = (
                        "Ready"
                        if all(s == "Succeeded" for s in dep_states)
                        else "SkippedUpstreamFailed"
                    )
                elif cond == "after_fail":
                    cur["state"] = (
                        "Ready"
                        if any(s == "Failed" for s in dep_states)
                        else "SkippedUpstreamFailed"
                    )
                else:  # after_any
                    cur["state"] = "Ready"

            all_states = {n["state"] for n in nodes.values()}
            if all_states <= terminal_states:
                doc["state"] = "Failed" if "Failed" in all_states else "Succeeded"
            else:
                doc["state"] = "Running"
            doc["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_DAGS, dag_id, doc, tenant_id=tenant_id)
            return {
                "dag": doc,
                "oom_mitigation": oom_action,
                "ready_nodes": [
                    nid
                    for nid, n in nodes.items()
                    if n["state"] in {"Ready", "RetryingOomMitigated"}
                ],
            }

    # --- Slurm-Style Job Arrays ---
    def create_job_array(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        name: str,
        array_spec: str,
        gpus_per_task: int = 1,
        command_template: str = "",
    ) -> dict[str, Any]:
        if not name.strip() or gpus_per_task < 1:
            raise ValueError("name and gpus_per_task >= 1 are required")
        indices, max_conc = parse_job_array_spec(array_spec)
        array_id = f"arr_{uuid4().hex[:16]}"
        tasks: list[dict[str, Any]] = []
        for pos, idx in enumerate(indices):
            tasks.append(
                {
                    "index": idx,
                    "state": "Running" if pos < max_conc else "Pending",
                    "command": command_template.replace("{TASK_ID}", str(idx))
                    if command_template
                    else "",
                }
            )
        doc: dict[str, Any] = {
            "id": array_id,
            "tenant_id": tenant_id,
            "owner_id": owner_id,
            "name": name.strip(),
            "array_spec": array_spec.strip(),
            "max_concurrent": max_conc,
            "gpus_per_task": int(gpus_per_task),
            "state": "Running",
            "tasks": tasks,
            "summary": {
                "total": len(tasks),
                "running": min(max_conc, len(tasks)),
                "pending": max(0, len(tasks) - max_conc),
                "succeeded": 0,
                "failed": 0,
            },
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_ARRAYS, array_id, doc, tenant_id=tenant_id)
        return doc

    def get_job_array(self, array_id: str, *, tenant_id: str) -> dict[str, Any] | None:
        doc = self._store.get(_NS_ARRAYS, array_id)
        if doc is None or str(doc.get("tenant_id")) != tenant_id:
            return None
        return doc

    def complete_array_task(
        self, array_id: str, task_index: int, *, tenant_id: str, succeeded: bool = True
    ) -> dict[str, Any]:
        with self._lock:
            doc = self._store.get(_NS_ARRAYS, array_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                raise KeyError("JobArrayNotFound")
            target = next((t for t in doc["tasks"] if int(t["index"]) == int(task_index)), None)
            if target is None:
                raise KeyError("TaskIndexNotFound")
            target["state"] = "Succeeded" if succeeded else "Failed"
            running_count = sum(1 for t in doc["tasks"] if t["state"] == "Running")
            promoted: list[int] = []
            for t in doc["tasks"]:
                if running_count >= int(doc["max_concurrent"]):
                    break
                if t["state"] == "Pending":
                    t["state"] = "Running"
                    running_count += 1
                    promoted.append(int(t["index"]))
            summary = {
                "total": len(doc["tasks"]),
                "running": sum(1 for t in doc["tasks"] if t["state"] == "Running"),
                "pending": sum(1 for t in doc["tasks"] if t["state"] == "Pending"),
                "succeeded": sum(1 for t in doc["tasks"] if t["state"] == "Succeeded"),
                "failed": sum(1 for t in doc["tasks"] if t["state"] == "Failed"),
            }
            doc["summary"] = summary
            if summary["running"] == 0 and summary["pending"] == 0:
                doc["state"] = "Failed" if summary["failed"] > 0 else "Succeeded"
            self._store.put(_NS_ARRAYS, array_id, doc, tenant_id=tenant_id)
            return {"array": doc, "promoted_task_indices": promoted}


def register_workflow_dag_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    manager: WorkflowDagManager | None = None,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> WorkflowDagManager:
    mgr = (
        manager
        if manager is not None
        else WorkflowDagManager(state_store=state_store, metrics_registry=metrics_registry)
    )
    app.state.workflow_dag_manager = mgr

    @app.post("/api/v1/workflows/dags", include_in_schema=False)
    async def create_dag_route(request: Request, authorization: str | None = Header(default=None)):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            doc = mgr.create_dag(
                tenant_id=tid,
                owner_id=owner,
                name=str(body["name"]),
                nodes=list(body.get("nodes") or []),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/workflows/dags", include_in_schema=False)
    def list_dags_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": mgr.list_dags(tid)})

    @app.get("/api/v1/workflows/dags/{dag_id}", include_in_schema=False)
    def get_dag_route(dag_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        doc = mgr.get_dag(dag_id, tenant_id=tid)
        if doc is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "DAG not found"}}, status_code=404
            )
        return JSONResponse(doc)

    @app.post("/api/v1/workflows/dags/{dag_id}/nodes/{node_id}/status", include_in_schema=False)
    async def update_dag_node_route(
        dag_id: str,
        node_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            res = mgr.update_node_status(
                dag_id,
                node_id,
                tenant_id=tid,
                status=str(body["status"]),
                error=str(body.get("error", "")),
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "DAG or node not found"}}, status_code=404
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/workflows/arrays", include_in_schema=False)
    async def create_array_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            doc = mgr.create_job_array(
                tenant_id=tid,
                owner_id=owner,
                name=str(body["name"]),
                array_spec=str(body["array_spec"]),
                gpus_per_task=int(body.get("gpus_per_task", 1)),
                command_template=str(body.get("command_template", "")),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/workflows/arrays/{array_id}", include_in_schema=False)
    def get_array_route(array_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        doc = mgr.get_job_array(array_id, tenant_id=tid)
        if doc is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job array not found"}}, status_code=404
            )
        return JSONResponse(doc)

    @app.post(
        "/api/v1/workflows/arrays/{array_id}/tasks/{task_index}/complete", include_in_schema=False
    )
    async def complete_array_task_route(
        array_id: str,
        task_index: int,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            raw = await request.body()
            body = await request.json() if raw else {}
            res = mgr.complete_array_task(
                array_id, task_index, tenant_id=tid, succeeded=bool(body.get("succeeded", True))
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job array or task not found"}},
                status_code=404,
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    return mgr
