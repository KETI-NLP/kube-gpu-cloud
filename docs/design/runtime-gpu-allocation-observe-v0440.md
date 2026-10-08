# v0.440 — 원래 GPU allocation의 현재 관측과 CPU Unknown 이력 분리

기준 `97e3f11612d6320246001afa7ce07eafa0d0f039`/개발440/schema062.
actual 제품435·AMD capsule436와 구분한다. [status](status.md)/[검증](../evidence/runtime-gpu-allocation-observe-v0440-2026-10-08.json).

## 해결한 구현 공백

기존 OriginalGPUAllocationIssuer는 실제 원래 device grant 이후 Open을 한 번 내구 기록했다.
`allocate()`의 반복은 원문 복구만 수행하므로, head의 max_age가 지나면 같은 allocation이 실제로 살아 있어도
새로운 현재 관측을 발행할 공식 issuer 호출이 없었다. 승인 기한이나 head 정책을 늘려 해결하지 않는다.

`observe()`는 같은 원래 creator metadata→journal lease 아래서 Open과 source/registration/session,
실제 커널·root/parent boundary·original creator·GPU claim·device program을 다시 검증한다.
기존 lease의 현재 권한/ownership/boot 검사는 느린 kernel/driver I/O 뒤 다시 수행하며,
기존 RuntimeAllocationPublisher가 append 직전에 동일 검사를 반복한다.
원래 issuer의 clock으로만 observed_at을 만들고, caller의 timestamp/raw/flags/path는 받지 않는다.

원래 Open의 allocation/resources/started_at/ended_at=None은 불변이다. sequence와 previous_hash는
기존 signed journal→AllocationOutbox 체인을 그대로 따른다. 같은 관측 시각의 재호출은 동일 sequence를 유지한다.
시각 역행이나 원래 신원/커널/권한 상실은 새 원문 없이 거절한다. 새 할당·native 효과·GPU claim 해제는 없다.
관측은 admission 연장이 아니다. max_age를 회복해도 만료된 create/start나 미검증 deadline/fence는 계속 거절된다.

## 복구와 제어 경로

Open 또는 journal 원문이 아직 outbox에 복사되지 않았으면 `observe()`는 그 원문만 복구하고 종료한다.
현재 clock이나 권한을 이용해 누락 시각을 채우지 않는다. 전송/ACK은 별도 기존 `flush_allocation()`과 source relay 책임이다.
새 observation은 ACK가 아니며, 과거 ACK가 새 observation을 중앙에 수용했다고 간주하지 않는다.
응답 유실 뒤 이미 기록한 원문을 복구할 수 있어도 새 관측에는 현재 권한이 다시 필요하다.

내부 GPUNode/기존 mTLS control의 닫힌 `allocation-observe` 요청은 operation/target/custody SHA만 허용한다.
기존 TLS1.3 peer 검증과 동일 lease의 `authorize(peer,target,custody,operation)`을 반드시 거친다.
배포 authorizer는 이 operation을 명시 허용해야 하며 state 권한으로 자동 대체하지 않는다.
응답의 native_invoked와 allocation/deadline/physical-release/settlement/accounting/execution 권위 flag는 false다.
자동 timer/listener/새 daemon/키/source/API/DB/schema/회계기를 만들지 않는다.

metadata 재시작은 같은 원래 creator/claim/custody를 보존한 경우만 fresh observation을 재개한다.
다른 PID는 inherited lock에 접근하기 전에 거절한다. whole-owner 상실 뒤 새 issuer를 만들어 과거 권위를 채택하지 않는다.
device-deny/Pod 종료/404를 allocation Close나 physical-release fact로 바꾸지 않는다.
실제 Close와 세 독립 release issuer의 사실 연결은 여전히 다음 P1-O3 범위다.

## 실제 pilot 이력 대조

동일 cluster/두 node Ready·boot/UID·현재 권한/API435/TLS를 재확인했다.
같은 gp_api native TLS/password의 READ ONLY transaction에서 원래 exposed 실행의 제한된 식별자와 이력을 조회했다.
보존35DB는 접촉하지 않았고, 새 admission/host/resource/source/DB writes/migrate/rollout은 수행하지 않았다.

원래 group `f97632d5-87c0-469b-a023-6c3edef910ca`는 2026-09-30의 **2노드 GPU0 CPU pilot**이다.
Create/Delete command 각각 Done, UidGraphObserved/UserHealthObserved 각각13개다.
이번 중앙 조회의 모든 그래프는 같은 Pod `859dce2e-8eb1-474c-bbf4-95fbad1ff320` 하나의 Pending을 기록한다.
publisher/usage/candidate/settlement/allocation raw/release raw는 없다.
[원래 v243 실제 자료](../evidence/release-pilot-scope-baseline-v0243-2026-09-30.json)와
[당시 설계](release-pilot-scope-baseline-v0243.md)의 UID·자원·quota로 실패한 두-rank 생성 기록을 대조했다.
당시 nodeName 없는 Pending은 역사적 자료의 관측이지 이번에 수행한 host 실행 전수조사는 아니다.
과거 v243의 자원 계약 수정 제안은 이번의 새 구현 티켓으로 반복하지 않는다.

GPU0/Pending/원문 없음/Create·Delete Done만으로 never-executed·CPU/GPU 물리 반환·재실행 fence·0원 정산을 확정하지 않는다.
이 CPU Unknown을 새 GPU source로 소급 증명하지 않는다. 동일 tenant Credit 집행1/Unknown 노출1,
Unknown 예약/hold 각각1·eligible group0·allocation source1/session0·release source/session0·usage/ledger0을 유지했다.
원래 key/material/source/SQLite/CA·네 S1/log/prefix·capsule433/436·pin·부분 root는 RO로 대조·보존했다.

## 시험과 다음 수용

고정1,328·관련12파일·신규31·source/새 offline prefix 각각398 수집/실행/통과다.
원래4 Popen씩 terminal·275.352/253.577초·fail/error/skip0·제품module361·Ruff/format1,164/mypy564다.
raw ID395 동일·기존 import-time UUID3만 정규화 후398 동일·원래 차이를 보존했다.
전체464파일12,136은 수집만·전체 회귀 실행0(관련398 별도)이다.
예비29 중28통과/만료 launch 기대 오류1은 기존 만료 거절을 보존하도록 시험을 교정했다.
교정31은 최종 수에 합산하지 않는다. SQL/lock63·원본11/동결45/native62/history·v439 private82 보존이다.
커널/root/GPU 양성은 TEST double이고, loopback mTLS·journal/outbox·pidfd·새 /tmp PG는 실제 로컬 시험이다.
fresh product wheel의 TEST 의존성/peer bridge를 공식 all-child 사용자 여정이나 실제 GPU 수용으로 표시하지 않는다.

다음은 P1-O3의 **원래 CPU Unknown member/authority 이력과 기존 중앙 복구 적격 조건**을 대조하고,
별도로 원래 live GPU custody의 first/관측/head/ACK·독립 Close/release issuer를 실제 연결하는 것이다.
적격 same 사용자 LWS/GPU/전체 반환/중앙 비영 정산·지원 멀티노드→same P2→P3/RC·최종 전체 회귀를 이어간다.
등록/FIRST를 반복하거나 Unknown을 SQL/timeout·새 tenant/project로 우회하지 않는다.
같은 승인 host 조합은 재질문하지 않는다. NET_ADMIN/NET_RAW 확대는 없고 첫 배포판은 미완료다.
