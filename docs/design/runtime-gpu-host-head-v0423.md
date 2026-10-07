# v0.423 — 원래 source/session의 최종 GPU bundle head 연결

기준 `98cecbf4a4127fff796133f4237eb781b6fb822c`/schema062.
[현재 상태](status.md)/[남은 필수 티켓](../handoff/sol-development/04-remaining-work.md).
[검증](../evidence/runtime-gpu-host-head-v0423-2026-10-08.json).

## 운영 입력의 순환 의존 제거

기존 GPU member는 CID/spec을 알기 전에 factory를 고정한다. 반면 native factory는 최종 target hash에
연결된 `RuntimeAllocationHeadReader`를 요구했다. fixture에서 최종 bundle을 미리 만드는 방식은
실제 original shim handoff의 운영 공급 방법이 아니다.

`RuntimeAllocationHeadInputs`는 등록된 기존 AllocationOutbox/연결·allocation AuthorityRemote/HTTP transport·
registration digest·session·max_age·clock을 CID 이전에 선언한다. 정확한 원래 입력을 보존하고
같은 origin의 token 회전만 허용한다. source 등록·키/SQLite 생성·append·flush·ACK 수리·close는 하지 않는다.
cross-thread SQLite는 원래 outbox를 열 때 기존 threadsafe opt-in과 원래 custody lock을 사용해야 한다.
새 연결로 thread 제약이나 유실 이력을 우회하지 않는다.

설치자가 같은 `OriginalGPUHostNativeInputs`의 `allocation_head_inputs`에 이 선언을 공급한다.
이 경로의 factory에는 head_reader를 따로 공급하지 않는다. 두 policy가 있으면 I/O/첫 materialize 전에 거절한다.
기존 head_reader 명시 API는 호환성을 위해 보존하되 새 선언과 자동 우선순위/fallback으로 섞지 않는다.
allocation head와 현재 권한 조회의 origin도 같아야 한다.

## 최종 handoff와 기존 signed custody

원래 same host/lease/metadata target과 승인된 incoming raw OCI만 최종 spec target으로 전이한다.
기존 native inputs의 단일 시도를 첫 I/O 전에 소비하며 기존 `InstalledGPUCurrent`의 실제 OS 검사는 유지한다.
같은 최종 bundle에서 기존 head reader를 pending intent-v2로 구성한다. 원래 source의 node/boot/cluster를
대조하며 reader 생성 전후 같은 local 입력과 원래 host 현재성을 재검사한다.

copy된 native factory에만 결과를 공급하므로 원래 member/factory map을 바꾸지 않는다.
첫 claim/journal/bootstrap은 기존 create_node 경로 그대로다. registration/session/max_age는 기존 signed
bootstrap의 source_policy에 들어가며 restore는 그 정책과 다르면 거절한다. 새 signed 형식이나 회계기는 없다.

pending은 비어 있는 원래 outbox의 첫 reader 생성만 허용한다. retained raw가 있으면 기존 전체 local
chain/immutable ACK/선택 session/target 검사를 그대로 적용한다. quarantine·ACK 누락·다른 session은 재초기화하지 않는다.
기존 inspect는 원문/ACK와 fresh 중앙 catalog/session/receipt를 다시 비교한다. API404/현재 head 유실 시
positive cache나 append/flush/ACK repair 없이 거절한다. source 현재성은 allocation/fence/반환 권한이 아니다.

head I/O 중 입력/host가 바뀌거나 첫 claim의 응답이 유실되면 원래 native reader·시도·이미 생성된 head/bytes를
보존한다. 재전송/worker 재시작이 first handoff를 재실행해 claim이나 source를 새로 취득하지 않는다.
signed metadata restore 시험은 원래 승인된 host/lease와 같은 이력을 재사용한다. whole-owner 소실 뒤의
독립 approved Owned 복구나 실제 GPU authority 수용을 그 시험으로 주장하지 않는다.

## 검증 수준과 남은 필수 작업

고정 source1,294·관련13파일 source 468 수집/실행/통과(693.030초), 새 offline7제품31의존성 prefix
468 수집/실행/통과(690.871초)·신규32 양쪽 통과다. 원래4 Popen씩 모두 terminal/JUnit·실패/오류/skip0이다.
신규32 raw ID는 동일하지만 기존 head 시험 import-time UUID parameter3개는 raw 표기가 다르다.
그 표기만 정규화한468 unique 사례가 같고, 원래 raw/JUnit을 모두 보존한다. 제품 module365는 새 prefix이며
TEST dependency-site/peer repo import는 남는다. 전체 child wheel-only나 공식 offline 사용자 여정 수용으로 표시하지 않는다.
628payload/current source·lock export/hash31·Ruff/format1,130/mypy552·보호63/11/45/native62/history·직전 private115 항목이 통과했다.
전체442파일 11,203은 수집만이며 전체 회귀 실행/통과0이다. 예비28중25통과/3fixture실패와 교정32 통과는 최종 수에 합산하지 않는다.
fixture helper opened()의 자동 append/ACK와 computed RuntimeTarget.scope를 바로잡았고 기존 gate/보존 정책은 낮추지 않았다.
예비 정적 지적·helper import 실패·중복 wheel 호출의 FileExists 거절도 기록했다. 원래 빌드는 종료/통과했고 덮어쓰기0이다.
테스트의 root/PID1/BPF/systemd/중앙 양성 입력은 명시적 TEST 포트다. 원래 signed raw/SQLite/OCI/ELF/JSON wire와
첫 custody·정책 보존을 실제 로컬 파일로 시험하지만 actual pilot GPU/반환/정산 증거로 승격하지 않는다.

source 정책→최종 head 연결의 typed API는 구현했다. 그러나 등록된 원래 source/admission/S1와 signed
first/restore custody를 공식 운영 설정에서 읽고 service를 시작하는 GPU startup CLI는 아직 미완료다.
canonical CNI/native OS의 운영 공급과 현재 적격 user LWS도 필요하다. live7을 legacy8 Known으로 바꾸거나
gate만 채우는 객체/새 source/key/journal/tenant/project/SQL 우회는 하지 않는다.

다음 P1-O3는 남은 공식 설치 입력·same source/custody startup 연결이다. 이어 실제 GPU 집행·daemon/whole-owner 소실·
전체 물리 반환·기존 중앙 적격 비영 정산·지원 멀티노드 → 같은 P2 공식 offline API/CLI/worker 여정 → P3/RC·최종 전체 회귀다.
이번 actual 접촉/rollout/Unknown 해제는 없다. 첫 배포판은 미완료이며 동일 승인 host 조합은 다시 묻지 않는다.
