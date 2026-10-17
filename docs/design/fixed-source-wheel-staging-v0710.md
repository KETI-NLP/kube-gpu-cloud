# v0.710 — 고정 소스 wheel7 LOCAL 준비, 전수 수용 대기

제품 소스는 `4e970bb43c47bae9fd7e4f7ba4133ba49865a950` / v0.709 / schema062다. 개발710은 이 준비 기록만 변경한다. [완료한 빌드·원문 대조 증거](../evidence/fixed-source-wheel-staging-v0710-2026-10-17.json). 실제 제품690/수용694·후보697 철회와 구분하며 새 후보 버전·배포 수용을 부여하지 않는다.

## 변경과 실제 검증

같은 전체 회귀44636을 재시작하지 않고 main HEAD/소스/깨끗한 상태를 고정했다. 6개 묶음이 종료한 뒤 순수 Python wheel 준비만 별도 `/tmp/gp709-wheel-stage.pWis4i1t`에서 수행했다. Go·Docker·ARM capsule 빌드나 설치·배포는 하지 않았다. 문서 변경도 별도 Git 작업트리에서 검증·커밋하고, 회귀가 실제 종료하기 전에는 main에 통합하지 않는다.

기존 공개 증거로 SHA가 고정된 wheel 빌드 절차를 재사용했다. 같은 hatchling backend·캐시 빌드 도구161개 SHA를 빌드 전후 대조했고 새 의존성 설치/다운로드·uv.lock 변경0이다. agent/cli/client/contracts/evidence/server/training-sdk **7개 wheel이 각각 실제 exit0**으로 생성됐다. 각 산출물 SHA와 시작/종료·stdout/stderr를 보존했다. source1712 SHA는 빌드·대조 전후 같고 생산/TEST 구현 변경0이다.

기존 `scripts/install_runtime_pilot_inputs.py::source_payload`의 원래 source walk를 재사용해 **756개 파일의 source↔wheel SHA가 정확히 일치**함을 확인했다. ZIP 중복/경로/링크·RECORD의 각 파일 SHA/길이, 일곱 프로젝트의 이름/버전/Requires-Python/Requires-Dist와 CLI 진입점 **27개**를 실제 source pyproject와 대조했다. wheel 파일명은 기존0.1.0이지만 이번 고정 source/SHA로 식별한다. 예전697 산출물을 최신 소스로 relabel하거나 덮어쓰지 않았다.

이것은 archive·metadata·package-data 대조다. 아직 새 CPU 설치/import39·CLI 실행27·잠금 의존31·pip check·Docker image·ARM native/capsule·실행 host 설치를 확인한 것이 아니다. 과거 같은 종류의 성공을 이번 산출물 수용으로 가져오지 않는다. 신규 pytest 수집/실행/통과0·이전 관련/부분 전수 통과 가산0이며, 코드가 고정된 원래21492건 전체 회귀의 최종 수용은 대기 상태다.

## 유지한 경계와 다음 개발·시험

클러스터·실행 host·운영DB/보존35DB·GPU·중앙 정산 접근/효과0이다. 원래 usage/release·원장·Credit·CAS·멱등성·불변 이력·현재 권한은 불변이다. SQL001..062/uv.lock·원본11/보존45·역사적 native/서명 원문/dump·oldGap/Unknown180을 보존한다. wheel 정합성을 물리 반환·fence·allocation 또는 실제 사용자 수용으로 해석하지 않는다.

다음 **CI/P1-O3:** 같은44636의 실제 종료·모든 실패와 raw collection/report/JUnit·source SHA 대조→소스가 그대로 수용된 경우에만 이 wheel7을 새 공식 offline 후보의 CPU 설치·필수 import/CLI/의존성·image/native/ARM capsule 검증에 사용한다. 실패 시 산출물은 보존하고 승격하지 않는다. 새 source로 바뀌면 같은 산출물을 최신이라고 표시하지 않는다.

이어 새 후보/설치자 검토·동일 실제 사용자GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 사용자 여정→P3 장애/backup·restore/RPO·RTO/runbook/RC다. 전수 통과·새 실제 배포·첫 배포판 완료는 아직 선언하지 않는다. 원래 CRI line194 원인 미확정과 실패 이력도 유지한다.
