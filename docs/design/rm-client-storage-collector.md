# 같은 원래 수집기에 결속한 클라이언트 저장소 진단

2026-10-24 · v0.829 후속 / schema064 · 기준 `c7606de7`.
[검증](../evidence/rm-client-storage-collector-2026-10-24.json) · [앞 세대 계약](rm-client-storage-generations.md) · [현재 상태](status.md).

## 구현·수용 경계

원래39 VMA/context의 같은 native에 [저장소 trace](../../packages/agent/src/gpu_platform_agent/rm_client_storage_trace.py)와 [수집기](../../packages/agent/src/gpu_platform_agent/rm_client_storage_capture.py)를 연결했다. 기존 getter를 두 번째로 장착하지 않는다. 원래 native/task/file map이 준비된 뒤 저장소6 map/free2를 먼저 만들고, **같은 getter4의 명시 opt-in binding**으로 원래 선택된 birth를 전달한다. 기본 경로는 opt-in하지 않으며 기존 producer bytecode 파일은 변경하지 않았다.

각 생성 단계 전에 자기 정리를 등록한다. 새 trace는 자기6 map·program2·perf2·link2, 합12 FD만 소유한다. native3 map의 FD/ID/shape와 새6 map의 FD/ID/shape·현재 scope/owner PID/TID·CPU·loaded build를 결속한다. 원래 부모의 FD를 닫거나 재개방/채택하지 않는다. 초기 native arm0/error0, 읽기 시 같은 epoch/stamp·seal2/admission0을 확인한다. 시작·읽기는 실패도 단회 소비하며, 부분 실패는 getter→저장소→원래 stack 순으로 정리한다. **소유 정리는 현재 권한에 의존하지 않는다.** 검토 중 새 VMA 현재성 검사를 ownership/close가 아닌 실행·읽기 경로로 옮겼고, 권한 상실·닫힌 자식 뒤 중복 정리 회귀 시험을 추가했다.

[해석기](../../packages/agent/src/gpu_platform_agent/rm_client_storage_decode.py)의 명시 로컬 mode는 `rm-native-client-storage-context-candidate-1024`다. 원래39 frame **358992byte를 그대로 보존**하고 public counter 전후64byte와 public row32×64=2048byte만 추가한다. **41 frame/361104byte**이며 private master/depth/pending/history와 pointer는 추가 Raw에 내보내지 않는다. 기존39 또는 미등록42를 자동 호환하거나0으로 채우지 않는다.

원래39를 한 번 해석한 **동일 Root 객체**에 native ordinal을 연결한다. birth ordinal과 native ordinal은 별개이며 중간 원래 호출을 건너뛸 수 있다. count/phase1·3·7/clock192/전후 일치/빈 tail/interval 순서와 predecessor의 양성 free-return·엄격한 이전 세대·단일 successor를 검사한다. 미관측 Root·free entry/return은 미완료로 남기고, 다른 worker 반환과 같은 worker를 구분한다. 현재 권한은 해석 전후 재검사하고 내부 callback은 frame/thread를 벗어나거나 해석 종료 후 사용할 수 없다.

이는 **저장소 수명 진단 구현**이다. 정상 free-return이나 양성 재사용도 RM tree/reference/GSP/독립 backing/end/fence 또는 GPU 물리 반환·Credit 정산 권위가 아니다. 모든 source/S1/physical/accounting 완료 flag는 false다. 공식 wire/source/S1 registry·CLI·설치물에는 새 mode를 활성화하지 않았다. 이미 저장한 Raw/Gap을 바꾸거나 새 source/tenant로 우회하지 않는다.

## 실제로 실행한 검증

같은4267파일 SHA의 **27전체파일868수집·868실행·868통과(신규110)**·2604phase·JUnit 합189.215초·pytest wall195.49초·원래 pytest/driver exit0·실패/오류/skip0·기존 경고2다. 전체 프로젝트 수집/전수 시험은 아니다.

새 [trace59](../../tests/test_rm_client_storage_trace.py)·[조합18](../../tests/test_rm_client_storage_capture.py)·[해석33](../../tests/test_rm_client_storage_decode.py)은 map/프로그램/perf/link/enable/info 부분 실패, FD 번호 재사용과 map ID 교체, 현재성·epoch/seal/admission 상실, 단회 읽기·미완료/변경 보존, private map 읽기 거절, miss/recursion, 실제 로컬 fork/thread 위의 TEST FD 거절, 새 인스턴스의 옛 저장소 map 미채택, 실제 constructor MRO와 같은 getter binding, 원래39+2 읽기 순서·Root parse1회와2/3/8/64세대 interval/predecessor를 다룬다. 다세대 해석의 Root inventory port와 producer VM은 명시 합성이며 실제 센서 재시작/커널 경쟁 증거가 아니다.

예비129·보정49·108·17·77은 최종에 가산하지 않았다. 초기 decode33의1통과/32setup오류는 TEST 필드명 `STORAGE_COUNTS`를 `STORAGE_COUNTERS`로 고쳤고, 초기 조합16의15통과/1실패는 이미 만들어진 getter의 정리 기대값을 바로잡았다. 원시험 종료 전 감사 호출1도 terminal 미생성으로 중단·보존했으며 원시험을 재시작하거나 합산하지 않았다.

Ruff check/format9파일·mypy6모듈·diff의4검사는 통과했다. 감사 `/tmp/gp-storage-collector.feibb2OD/audit-result.json` SHA `03033dd445630ae4dbef88972abbdbb38105364da04405e87f02fe3738f02c1d`/77참조가 collection/phase/JUnit/원래 exit·전후 소스와 예비 실패를 결속한다. 기준 commit과 제품6모듈 외 기존 tracked4258파일도 byte 대조했다.

**이번 새 실제 cluster/host/BPF/perf/arm/표본/GPU/source/DB/설치 시험은0**이다. 앞 증분의 비장착 verifier 수를 이번 실제 장착 결과로 재사용하지 않았다. 보존35DB에 접근하거나 시작/migrate/신호하지 않았고 새PG도0이다. SQL001..064·uv.lock·원본11·동결45·역사 Raw/Gap·Unknown/Credit/slot·기존 prefix3d7913d9/중앙9b591ea4는 보존했다. 중복 회계기/권위 journal·보호 우회·완료62/실패notrace4/reset 반복은0이다. `/tmp` 자료는 영구 공동 backup/RPO 수용이 아니다.

## 다음 필수 개발·시험

**P1-O3/R2:** 새 진단 경로의 같은 helper/UID/boot/current·compiled/loaded/config와 기존 승인·추가 free2 영향/소유 범위를 대조한 뒤 단회 비활성 실제 장착·map-ID/link/miss·정리·FD 복귀를 수용한다. 이는 옛62 반복이나 arm/사용자/GPU 수용이 아니다. 원래 user/source/epoch/holder의 전향적41 source/S1/Raw COMMIT/archive/headACK/유실·재전송·키 없는 재시작/current 계약과 실패/경쟁 시험을 기존 경로에 통합해야 한다. 과거39/42 Raw의 덧붙임·새 회계기·Unknown 해제는 없다.

이후 같은 실제 실행에서 target deferred GSP·독립 allocation/backing/공유·위임/FD-VMA/end/fence·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드 학습/추론·진척/ETA/stop/drain을 수용한다. 동일P2 offline/TLS/분리 DB 역할/migrate→owner bootstrap→check/공식 API·CLI·worker 사용자여정·제한 자격/복구→P3 지원 범위·동시/in-flight·민감 공동복구/RPO-RTO·안정 소스 최종전수/RC도 필수 잔여다. **첫 배포판 미완료**다.
