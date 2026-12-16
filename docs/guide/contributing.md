# Local Development, Testing & Contributing Guide

> **English** · [한국어](../ko/contributing.md)

This guide explains how to set up a local development environment for **Kube GPU Cloud**, add features or bug fixes safely, and pass every static, contract, and regression gate before opening a pull request.

---

## 1. Monorepo Layout

```text
packages/
├── contracts/     # Shared contract schemas and limit constants
├── evidence/      # Signed evidence and receipt models
├── client/        # Python HTTP/TLS client (gpu-platform-client)
├── training-sdk/  # Distributed training progress & checkpoint SDK
├── cli/           # Official CLI (gpuctl / gpu-platform)
├── agent/         # Node execution agent & DRA/NRI metering instrumentation
└── server/        # FastAPI Control Plane API, APEX v5 scheduler, ledger, engines, Web UI
deploy/
├── gpu-platform/  # Universal Helm chart (CNPG, PrometheusRule, Grafana, CronJob)
└── prod/          # Zero-mock production runtime (start_prod.py, Dockerfile.prod)
docs/              # English (default) & Korean (docs/ko/) bilingual documentation portal
tests/             # Unit, integration, 80-GPU scale, Helm, and v4.17–v4.36 regression suites
```

---

## 2. Local Environment Setup

```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud

# Create Python 3.12 virtualenv and sync all workspace packages
uv venv --python 3.12
uv sync
```

---

## 3. Required Pre-PR Quality Gates

Every change must pass all 6 gates with zero errors:

```bash
# 1) Code formatting & linting
.venv/bin/ruff format --check packages tests scripts
.venv/bin/ruff check packages tests scripts

# 2) Full static type checking (0 errors)
.venv/bin/mypy packages

# 3) Modular dashboard JS syntax check
node --check packages/server/src/gpu_platform/transport/v436_ops_module.js

# 4) OpenAPI, Proto & documentation link contract checks
.venv/bin/python scripts/openapi.py --check
.venv/bin/python scripts/podresources_proto.py --check
.venv/bin/python scripts/nri_proto.py --check
.venv/bin/python scripts/check_design.py

# 5) Helm chart lint
helm lint deploy/gpu-platform

# 6) Core v4.35–v4.36 commercial regression tests
PYTHONPATH=. .venv/bin/python -m pytest -q \
  tests/test_platform_v4_35_full_adoption_and_ops_suite.py \
  tests/test_platform_v4_36_autonomous_distributed_and_hardening.py
```

---

## 4. Local Documentation Preview (MkDocs Material)

```bash
pip install mkdocs-material
mkdocs serve
# Open http://127.0.0.1:8000 (English default) or http://127.0.0.1:8000/ko/ (Korean)
```

---

## 5. Extension & Architecture Rules

1. **Core Schema Immutability**: Never modify existing SQL migrations `001..068` or break `verify_schema() == 68`. Persist new extension state through `PlatformStateStore` (`packages/server/src/gpu_platform/application/state_store.py`) backed by PostgreSQL `platform_ext.kv_records` or SQLite WAL.
2. **Headless-First Parity**: New features must work cleanly across REST API, `gpuctl` CLI, the 82 MCP tools, and the Web UI without requiring browser interaction.
3. **Zero-Mock Production Rule**: Production entrypoints (`deploy/prod/start_prod.py`) and live cluster actuation paths must never inject demo or mock fixtures.
4. **OpenAPI Snapshot Discipline**: Update core public contracts deliberately via `scripts/openapi.py --update` and pair every new endpoint with consistent `Problem` error responses and automated tests.
