# 로컬 개발 · 테스트 · 기여 가이드

> [English](../guide/contributing.md) · **한국어**

**Kube GPU Cloud**에 기능을 추가하거나 버그를 수정하고, 모든 정적·계약·회귀 게이트를 로컬에서 검증하는 방법을 안내합니다.

---

## 1. 저장소 구조 (Monorepo)

```text
packages/
├── contracts/     # 공유 계약 스키마 및 제한 상수
├── evidence/      # 서명된 증거 및 영수증 모델
├── client/        # Python HTTP/TLS 클라이언트 (gpu-platform-client)
├── training-sdk/  # 분산 학습 진행률·체크포인트 SDK
├── cli/           # 공식 CLI (gpuctl / gpu-platform)
├── agent/         # 노드 실행 에이전트 및 DRA/NRI 계측기
└── server/        # FastAPI Control Plane API, 스케줄러(APEX v5), 원장, 확장 엔진, Web UI
deploy/
├── gpu-platform/  # 범용 통합 Helm 차트 (CNPG, PrometheusRule, Grafana, CronJob)
└── prod/          # 프로덕션 제로-목 런타임 (start_prod.py, Dockerfile.prod)
docs/              # 영문(기본) 및 한국어(docs/ko/) 이중언어 문서 포털
tests/             # 단위·통합·부하(80-GPU)·Helm·v4.17–v4.36 회귀 테스트 스위트
```

---

## 2. 로컬 개발 환경 구성

```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud

uv venv --python 3.12
uv sync
```

---

## 3. PR 전 필수 검증 게이트 (Quality Gates)

```bash
# 1) 코드 포맷 및 린트
.venv/bin/ruff format --check packages tests scripts
.venv/bin/ruff check packages tests scripts

# 2) 전체 정적 타입 검사 (0 errors)
.venv/bin/mypy packages

# 3) 모듈형 대시보드 JS 문법 검사
node --check packages/server/src/gpu_platform/transport/v436_ops_module.js

# 4) OpenAPI · Proto · 문서 링크 무결성 계약 검사
.venv/bin/python scripts/openapi.py --check
.venv/bin/python scripts/podresources_proto.py --check
.venv/bin/python scripts/nri_proto.py --check
.venv/bin/python scripts/check_design.py

# 5) Helm 차트 린트
helm lint deploy/gpu-platform

# 6) v4.35–v4.36 핵심 회귀 테스트
PYTHONPATH=. .venv/bin/python -m pytest -q \
  tests/test_platform_v4_35_full_adoption_and_ops_suite.py \
  tests/test_platform_v4_36_autonomous_distributed_and_hardening.py
```

---

## 4. 문서 로컬 미리보기 (MkDocs Material)

```bash
pip install mkdocs-material
mkdocs serve
# http://127.0.0.1:8000 (영문 기본) · http://127.0.0.1:8000/ko/ (한국어)
```

---

## 5. 확장 기능 개발 규칙

1. **코어 스키마 불변성 유지**: SQL 마이그레이션 `001..068`과 `verify_schema() == 68` 계약을 수정하지 않습니다. 신규 상태는 `PlatformStateStore`(`platform_ext.kv_records` / SQLite WAL)에 영속화합니다.
2. **헤드리스 우선(Headless-First)**: 신규 기능은 REST API, `gpuctl` CLI, MCP 도구(82개), Web UI에서 일관되게 동작해야 합니다.
3. **Zero-Mock 프로덕션 원칙**: `deploy/prod/start_prod.py`와 라이브 클러스터 경로에서는 데모/더미 데이터를 주입하지 않습니다.
