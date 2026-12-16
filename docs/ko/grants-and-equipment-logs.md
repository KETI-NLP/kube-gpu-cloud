# 연구 과제(Grant) & i-Tube 22컬럼 장비일지 가이드

> **언어 선택**: [English](../guide/grants-and-equipment-logs.md) · **한국어**

국가연구개발사업 과제 정산과 국가연구시설장비(**i-Tube 22컬럼 표준 엑셀**) 사용일지 제출을 플랫폼에서 자동화하는 가이드입니다.

---

## 1. 서버별 커스텀 태그 & 태그 타겟 스케줄링

관리자는 **장비일지 · 노드 태그 → + Configure Node Tag / Policy** (`PUT /api/v1/clusters/{cid}/nodes/{node}/governance`)에서 노드마다 커스텀 태그(`benchmark`, `itube-tracked` 등), 장비명·장비번호·장비구분(`주장비`/`부장비`) 및 필수 장비일지 템플릿을 바인딩할 수 있습니다.

연구원은 작업 제출·할당·MCP 호출 시 `"required_node_tags": ["benchmark"]`만 넣으면 해당 서버군으로 정확히 스케줄링됩니다.

---

## 2. i-Tube 22컬럼 장비일지 & 2단계 자동 기록

- **기본 제공 템플릿**:
  - `tpl-itube-v1`: 공식 **i-Tube 22컬럼 표준** (Sheet2 콤보박스 드롭다운, `내부`/`내부 타부서`/`외부`/`간접지원` 조건부 규칙, 숫자 전용 사업자등록번호, 동일 연도·62일 이내 기간 검증 내장)
  - `tpl-basic-lab`: 경량 R&D 장비일지
  - 관리자 커스텀 템플릿 추가 지원 (`POST /api/v1/equipment-logs/templates`)
- **사용자 기본값 프로필 (`My Equipment Log Default Profile`)**:
  - 한 번만 기본값(`사용목적`, `활용유형`, `세부지원공개여부`, `기본 과제번호`)을 저장해 두면 이후 모든 작업/할당/워크스페이스 제출 시 자동 병합됩니다.
- **2단계 생명주기**:
  1. 작업 시작 시 `InProgress` 초안 자동 생성
  2. 작업 종료·할당 해제·워크스페이스 종료 시 종료일 및 실제 사용시간(`usage_hours`) 자동 계산 후 `Completed` 확정
  3. 원클릭 `.xlsx` (`GET /api/v1/equipment-logs/export?fmt=xlsx`) 또는 `.csv` 다운로드

---

## 3. 연구 과제(`Grant`) 관리 & 통합 정산 리포트

**장비일지 · 노드 태그 → + Register Grant** (`POST /api/v1/grants`)에서 과제번호(예: `IITP-2026-LLM`), 과제명, 과제책임자(PI), 지원기관(IITP/NRF 등), 예산(µC), GPU-시간 쿼터를 등록합니다.

작업·워크스페이스·장비일지에 `grant_code`를 부여하면 언제든 원클릭 정산 리포트를 받을 수 있습니다:
- **JSON**: `GET /api/v1/grants/{grant_code}/report?fmt=json`
- **Excel (`.xlsx`)**: `GET /api/v1/grants/{grant_code}/report?fmt=xlsx`
- **CSV**: `GET /api/v1/grants/{grant_code}/report?fmt=csv`
