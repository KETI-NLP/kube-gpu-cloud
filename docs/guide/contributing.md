# 로컬 개발 · 테스트 · 기여 가이드 (Contributing)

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
└── server/        # FastAPI Control Plane API, 스케줄러, 원장, 확장 엔진
deploy/
└── gpu-platform/  # 범용 통합 Helm 차트 (CNPG, PrometheusRule, Grafana, CronJob 포함)
docs/              # 사용자 가이드, 아키텍처, 레퍼런스, 릴리스 노트, 설계·증거 기록
tests/             # 단위·통합·부하(80-GPU)·Helm·DB 권한 회귀 테스트 스위트
```

---

## 2. 로컬 개발 환경 구성

```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud

# Python 3.12 가상환경 및 전체 워크스페이스 패키지 설치
uv venv --python 3.12
uv sync
```

---

## 3. PR 전 필수 검증 게이트 (Quality Gates)

모든 변경 사항은 커밋 전 아래 6가지 게이트를 0 오류로 통과해야 합니다.

```bash
# 1) 코드 포맷 및 린트
.venv/bin/ruff format --check packages tests scripts
.venv/bin/ruff check packages tests scripts

# 2) 전체 정적 타입 검사 (950+ 소스 파일, 0 errors)
.venv/bin/mypy packages

# 3) OpenAPI · Proto · 문서 링크 무결성 계약 검사
.venv/bin/python scripts/openapi.py --check
.venv/bin/python scripts/podresources_proto.py --check
.venv/bin/python scripts/nri_proto.py --check
.venv/bin/python scripts/check_design.py

# 4) Helm 차트 린트
helm lint deploy/gpu-platform

# 5) 핵심 확장 기능 및 권한 감사 회귀 테스트
PYTHONPATH=. .venv/bin/python -m pytest -q \
  tests/test_platform_v2_0_enterprise_suite.py \
  tests/test_platform_v1_5_hardening.py \
  tests/test_platform_v1_4_complete.py \
  tests/test_platform_v1_3_sota.py \
  tests/test_platform_v1_2_features.py \
  tests/test_platform_v1_1_features.py \
  tests/test_platform_v2_2_final_polish.py \
  tests/test_platform_v2_1_enterprise_polish.py \
  tests/test_platform_v2_usability_and_scale.py
```

---

## 4. 문서 로컬 미리보기 (MkDocs Material)

```bash
pip install mkdocs-material
mkdocs serve
# 브라우저에서 http://127.0.0.1:8000 열기
```

---

## 5. 확장 기능 개발 규칙

1. **코어 스키마 불변성 유지**: 기존 SQL 마이그레이션 `001..068`과 `verify_schema() == 68` 계약을 임의로 수정하지 마세요. 신규 확장 상태는 `PlatformStateStore`(`packages/server/src/gpu_platform/application/state_store.py`)를 통해 PostgreSQL `platform_ext.kv_records` / SQLite WAL에 영속화합니다.
2. **헤드리스 우선(Headless-First)**: 신규 API는 반드시 `gpuctl` CLI 명령(`packages/cli/src/gpu_platform_cli/ext_commands.py`)과 `gp_sk_...` 스코프 인증을 함께 제공하여 `/ui` 없이도 100% 사용할 수 있어야 합니다.
3. **OpenAPI 스냅샷 정책**: 코어 공개 계약을 변경할 때는 `scripts/openapi.py --update`로 명시적 리뷰를 거치고, 확장 엔드포인트는 일관된 에러 모델(`Problem`)과 테스트를 동반합니다.
