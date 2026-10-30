# 운영927의 실제 Spark 설치·중앙 신규 설치 schema 연결 보정

2026-10-30 · 기준 `46c595b6` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-pilot-install-and-schema-2026-10-30.json) ·
[직전 로컬 통합·공급 준비](operating-original-pair-integration.md).

## 실제 ARM 설치 완료와 수용 경계

이미 승인된 Spark/system namespace·hostPID·AppArmor Unconfined·CAP3·RO host root/RW platform parent
범위를 현재 UID/boot/helper/image와 대조해 재사용했다. 같은 승인을 다시 요청하지 않았다.
인증·system namespace UID·Spark UID/boot·원래 helper container/restart3을 전후 확인했다.
driver·서비스·노드 설정·기존 pilot·DB·source/키·Unknown/Credit은 변경하지 않았다.

서버 dry-run 뒤 자기 deny-all NetworkPolicy와 설치 Pod 각1개를 만들었다.
새927 prefix 부재·host Python SHA·기존44 manifest SHA/inode/device·여유3.65TB를 확인했다.
공개 ARM V6 138,700,800바이트/SHA `6dbdf922aefab07ba5d5f24c26aa7c431c47c79c95ac9aa7faa0f8db985dcf02`와
공식 installer만 자기 emptyDir에 O_EXCL0600·SHA/fsync로 전달했다. 자격·키·DB 데이터는 포함하지 않는다.
자기 emptyDir만 같은 inode에서0777→1777로 준비하고 host `/tmp`는 바꾸지 않았다.

공식 offline installer는 한 번 호출·한 번 배타 생성·exit0이었다.
새 경로는 `/var/lib/gpu-platform/runtime-pilot-41b8353f65ed000dc1aaf2169417b9e3`이며,
prefix pin은 device66306/inode15211030/owner0/mode040700이다.
manifest SHA는 `dc2faffdd7627014088d2f5cec8b8b06755b72a53139a1b78867faa9ad2e6f22`다.
**실제 ARM의 공식 CLI27·전체927 bytes·원래 pause image·완전 offline 설치를 검증했다.**
설치된 제품의 개발 src bridge·재빌드·추가 다운로드는 없다.

기존 helper의 독립 읽기로 정리 전후45artifact의 bytes/mode/hash·설치927 bytes·새 prefix pin과
옛44 manifest pin/SHA를 재검사했다. 자기 Pod UID `034b35fa-3b6a-4bcb-85e1-8b3a5aa3e603`를
조건부 정상 삭제·NotFound 확인한 뒤 정책 UID `4b60cbdc-5651-4112-8574-b214795ec8c2`도 같은 방식으로 정리했다.
force 삭제0·새/옛 host prefix는 보존했다. API 부재를 GPU 반환으로 쓰지 않는다.

**daemon·hook·native source/키·실행/할당/fence 권한은 생성하지 않았다.**
새 CPU keeper unittest·GPU 호출·LWS 정산 시험은0이며 이전915 CPU4통과를 이번 수에 더하지 않는다.
이 설치는 실제 GPU/P1·같은 중앙 설치의 P2·P3/RC 수용이 아니다.
읽기 전용 확인에서 기존 API/worker3개는 여전히 `local-v0829-snapshot-317ef96563dd`, 각각1/1이다.
현재 DB schema는 조회하지 않았고 중앙 rollout/migrate·Secret 읽기도 없다.

## 다음 중앙 설치를 막던 실제 결함과 보정

공식 `release_pilot_kubernetes_bundle`는 schema066 receipt를 생성하는데
`install_release_pilot_bundle.load_bundle`만064를 고정 비교했다.
기존 `test_official_renderer_bundle_all_phase_bytes_pinned`를 실행해
`FreshInstallBundleInvalid` 1실패를 먼저 재현했다. 더 높은 kubeconfig가 필요한 문제가 아니다.

설치 도구가 생성기와 같은 `SCHEMA_VERSION`을 참조하고 정확한 int인지도 검사하도록 고쳤다.
현재066만 허용하며064/065/067·float/string/bool/null을 거절한다.
과거 receipt·phase 원문을 고치거나 현재 schema로 자동 승격하지 않는다.
과거 설치의 불확실 CREATE를 재발급하거나 기존 오브젝트·부분 prefix를 채택하는 기능을 추가하지 않았다.
현재 권한·UID/body·잠금·멱등성·내구 이력·원자 정산 계약은 그대로다.

신규8개는 현재 생성기→설치 도구 양성과 위7종 거절·원래 bundle bytes 보존이다.
기존 TEST 함수/단언과 설치 도구의 `load_bundle` 외 모든 함수·클래스 AST를 보존했다.
제품 package 변경0·script1개 변경이며 새 회계기·SQL 변경은 없다.

## 실제 시험 결과와 보존

고정4535 SHA·관련4전체파일 **112수집/112실행/112통과(신규8)**·실패/오류/skip0·경고2다.
공식 renderer/installer의 실패·응답 유실·재시작·원래 UID/current 검사·멱등 이력과
로컬 fresh TLS/분리5DB역할/migrate→owner bootstrap→check·upgrade 회귀를 실행했다.
Kubernetes 양성은 TEST 포트이며 이112개를 실제 중앙 설치로 해석하지 않는다.
모든 최종 pytest/runner exit0·새 `/tmp` PG pidfile0이다.
전체 **32,461은 수집만**이며 최신 전수 수용은 미완료다.

보정 전 재현1실패와 초기 sandbox 실행의109통과/1실패/2setup오류는 보존·가산0이다.
후자는 local PostgreSQL 실행 환경 오류였고, 최종은 같은 UID의 승인된 새 `/tmp` 환경에서 검증했다.
Ruff2파일·mypy1모듈·diff·SQL001..066/uv.lock/원본11/동결45 보존을 확인했다.
보존35DB 기동/migrate0·실제 DB/원문/Unknown/Credit 변경0이다.
비공개 감사 `.local/regression-evidence/operating-pilot-20261030/audit.json`의117참조를 대조했고
SHA는 `96a313ec9818c4bb9f32b5bdb6642b31c9079ce07cf7bbb0aaab03d5b6f0bbba`다.

## 다음 필수 개발·시험

**P1-O3/R2:** 현재927의 중앙 실행물/공식 신규 설치 경로를 연결하고, 기존 pilot·과거 Unknown은 보존한다.
같은 원래 runtime/owner에서 grant 전 source/policy/pin을 실제 중앙에 고정한 뒤
비영 GPU/LWS·두 원래 S1/raw/archive/headACK/current·독립 심사·기존 원자 정산·claim CAS와
지원 다중노드를 수용한다. 설치/CPU 보관·내부 backing 연구·반복 승인을 새 gate로 반복하지 않는다.
이어 동일 설치 P2 사용자 API·CLI·worker/제한 자격/복구 여정과 P3 배포·복구·운영/RC·최종 고정 전수다.
첫 배포판은 미완료다.
