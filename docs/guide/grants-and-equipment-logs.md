# Research Grants (`과제`) & i-Tube Equipment Usage Logs

> **Language**: **English** · [한국어 (Korean)](../ko/grants-and-equipment-logs.md)

Designed for national research institutes, universities, and enterprise R&D labs that must pin experiments to specific servers and submit formal equipment usage logs (including Korea's official **22-column i-Tube standard**).

---

## 1. Per-Node Custom Tags & Tag-Targeted Scheduling

Admins can attach custom tags and equipment metadata (`장비명`, `장비번호`, `장비구분`) to any node (`PUT /api/v1/clusters/{cid}/nodes/{node}/governance` or **Equipment Logs & Tags → + Configure Node Tag / Policy**):

```json
{
  "tags": ["benchmark", "itube-tracked"],
  "equipment_name": "DGX B200 SuperNode",
  "equipment_number": "KETI-EQ-2026-09",
  "equipment_type": "주장비",
  "require_equipment_log": true,
  "log_template_id": "tpl-itube-v1",
  "sync_k8s_labels": true
}
```

Researchers target tagged hardware cleanly in Smart Allocator, Scheduler, or MCP:
```json
{
  "name": "qwen3-eval",
  "gpus": 1,
  "required_node_tags": ["benchmark"]
}
```

---

## 2. Configurable Equipment Usage Logs & 2-Phase Lifecycle

Built-in templates:
- **`tpl-itube-v1`**: Official 22-column **i-Tube** standard with Sheet2 combo-box dropdowns, conditional validation rules (`내부` vs `내부 타부서` vs `외부` vs `간접지원`), digits-only business registration numbers, and same-year / ≤62-day range checks.
- **`tpl-basic-lab`**: Lightweight R&D usage log template.
- **Custom Admin Templates**: Create organization-specific schemas via `POST /api/v1/equipment-logs/templates`.

### Zero-Friction 2-Phase Lifecycle + Default Profiles

1. **Save Defaults Once**: Researchers configure **My Equipment Log Default Profile** (`PUT /api/v1/equipment-logs/defaults` — default `usage_purpose`, `usage_type`, `disclosure`, `grant_code`, and optional `auto_fill_summary: true`).
2. **Auto-Draft on Start**: Submitting a job, allocation, or workspace on a tracked node automatically merges saved defaults and creates an `InProgress` equipment log with the exact start timestamp.
3. **Auto-Finalize on Completion**: When the job finishes, GPU allocation is released, or workspace terminates, the platform automatically computes the exact `end_date` and `usage_hours` and marks the log `Completed`.
4. **1-Click Export**: Download official `.xlsx` (`GET /api/v1/equipment-logs/export?fmt=xlsx`) or UTF-8-BOM `.csv` anytime.

---

## 3. Research Grants (`과제`) & Compliance Reporting

Register grants (`POST /api/v1/grants` or **Equipment Logs & Tags → + Register Grant**) with `grant_code` (e.g. `IITP-2026-LLM`), PI name, funding agency, microcredit budget, and GPU-hour quota.

Tag jobs, workspaces, and equipment logs with `"grant_code": "IITP-2026-LLM"` to generate instant aggregated compliance reports:
- **JSON**: `GET /api/v1/grants/IITP-2026-LLM/report?fmt=json` (total jobs, workspaces, GPU-hrs, CPU-hrs, spend µC, budget & quota utilization %, linked equipment logs)
- **Excel (`.xlsx`)**: `GET /api/v1/grants/IITP-2026-LLM/report?fmt=xlsx`
- **CSV**: `GET /api/v1/grants/IITP-2026-LLM/report?fmt=csv`
