# 현재54·과거062의39 import 경계 시험 보정

2026-10-31 · 기준 `33d8e62b` · v0.829 후속 · schema066.
[검증](../evidence/operating-current-import-closure-2026-10-31.json) ·
[직전 유지보수 보정](operating-maintenance-current-schema.md).

## 원인과 변경

전체 회귀에서 현재 runtime import 수54를 옛 기대51과 비교해 실패했다.
생산 `release_install_probe.RUNTIME_MODULES`에는 이미 운영 심사·기존 정산의 다음3개가 들어 있다.

- `gpu_platform_evidence.runtime_operating_review`
- `gpu_platform.adapters.postgres.runtime_operating_review`
- `gpu_platform.domain.serving_operating_release`

생산 목록을51로 줄이지 않았다. TEST `CURRENT_ONLY`의 명시 목록에 위3개를 추가하고,
과거/세대/자원 import 시험 세 곳의 현재 수를54로 맞췄다.
과거062의 닫힌39개 목록·현재54개 생산 목록·probe/validator·wheel 바이트 검증은 **변경0**이다.
현재 전용15개를 과거062 결과에서 제거하는 fixture만 현재의 정확한 경계를 반영한다.
현재 모듈을 과거 profile에서 허용하거나 임의 plugin을 발견/import하는 예외는 없다.

기존 검증 함수를 재사용해 현재 심사3개 각각의 누락/의존 실패/외부 경로9개,
변경 후 새 프로세스 재검증3개, wheel hash/중복/심볼릭링크 거절9개를 추가했다.
추가 목록은 명시적이며 실제 생산 목록에서 동적으로 기대값을 만들어 검사를 무력화하지 않는다.
기존 시험 함수는 오래된 수 비교와 명시된 현재 전용 검사 외에 그대로다.
새 기능·회계기·source·물리 권위나 더 넓은 권한은 추가하지 않았다.

## 검증 수준과 실제 결과

관련 **7전체파일 443수집/443실행/443통과**, 실패/오류/skip/잔여 TMP PG0이다.
격리 Python 자식의 TEST 배포물 import·경로·hash, 원래 wheel 검증·설치/이미지 probe·
저장소 진단 선언을 로컬에서 시험했다. 실제 제품 배포·클러스터/GPU/정산 수용은 아니다.
전체 **33,839는 수집만**이며 직전33,818 ID 유지+정확한 신규21개를 대조했다.
같은4,691파일 SHA를 유지했고 Ruff check/format3파일·diff 검토를 통과했다.

직전33d8 전체는 **33,818수집/1,966 call/1,965개 준비·실행·정리 통과/실패1**이다.
실패는 `54 == 51` 기대값이며16개 worker 모두 terminal·TMP PG0·수정 전 source 동일이다.
원래 phase log·106참조를 보존하고 이 결과를 최신 소스 통과로 더하지 않는다.
이번 관련443과 과거408/1,965 등을 합산하지 않는다. setup-only/JUnit entry도 통과로 세지 않는다.
비공개 근거는 `.local/regression-evidence/operating-current-import-closure-20261031/`에 보존한다.

## 보존·미완료·다음

제품/운영 도구 변경0·933파일 SHA `3ab4e1747590dbb9fe8a0d2a55ca9aab2b5dce4323ea042ebd18a4920c4b4657`·
SQL001..066·uv.lock·원본11·동결45를 유지했다. 보존35DB를 시작/migrate하지 않았다.
이번 실제 cluster/DB/자격/PVC/RBAC/host/GPU/Unknown 변경·metadata 조회·image 빌드/import0이다.
생산 경계를 완화해 시험만 통과시키거나 fixture를 물리 반환/정산 권위로 올리지 않는다.

검토·커밋·고정 후 전체33,839 ID를 새로 실행한다. 과거 이력은 파일 순서에만 쓰고
현재 통과 수에는 이월하지 않는다. 현재 전체 ID·파일 내 시험 순서·각각 독립 TMP fixture는 유지한다.
실제 **P1-O3/R2**는 앞선 scoped 범위 확인 후 원래 렌더/UID/current/replay·
같은 Draft/scope/gateway의 member 읽기/placement/catalog·원래 소비자 handoff,
실제 NRI/source/raw/archive/headACK/current/유실·재시작/GPU/LWS/TLS·독립 심사·
기존 비영 원자 정산/다중노드 → 동일P2 공식 여정 → P3 배포·장애·복구/RC가 남았다.
완료 설치/준비 반복·선택 기능 확대0이며 첫 배포판은 미완료다.
