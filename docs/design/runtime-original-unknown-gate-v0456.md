# v0.456 — 원래 LWS Unknown의 실제 증거 gate 판정

## 이번 결과와 범위

기준 `0adf488dabd9722ef069019c6f9588bbbfe8b44c`/schema062다.
제품 소스는 `19378c27490623209cc2e61471878a159c526418`/v0.454이며 실제 API·worker/node 설치는 v0.455다.
[검증](../evidence/runtime-original-unknown-gate-v0456-2026-10-08.json)을 따른다.
이번 증분은 **실제 읽기 전용 진단·기존 회귀·운영 인계 보정**이다. 제품/운영도구 구현 변경·재배포·새 권위 발행은 없다.

승인된 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW exact platform-parent를 다시 승인 요청하지 않는다.
이 승인으로 누락된 과거 사용량·allocation·반환 이력이 생기지는 않는다. 정상 노드/권한과 정산 적격을 구분한다.

## 현재 실제 판정

2026-10-08 07:54:51 UTC, 기존 Rancher subject/cluster·namespace UID·두 node UID/boot/Ready·helper·exec 권한을 재검사했다.
기존 API Pod UID `76be8d9c-fd61-4535-9c05-c46ed2f8a09c`/image455/ReplicaSet과 native TLS leaf·CA를 확인했다.
live/ready200·제품 namespace Ready Pod6이다. H200 부재나 노드 전원·Kubernetes 권한 문제가 아니다.

제품 `gp_api` 역할·기존 pilot DB·native TLS/password·verify-full을 사용했다.
`REPEATABLE READ, READ ONLY` 단일 트랜잭션에서 원래 group/tenant/workload/attempt/project를 고정했다.
group `f97632d5-87c0-469b-a023-6c3edef910ca`는 `ApiAbsent`, workload는 `Cancel`/`serving-lws`/Credit enforced다.
원래 LWS UID가 있고 start-before/deadline은 지났다. Create `Done`/epoch1, Delete `Done`/epoch3이다.
따라서 새 admission도, Create가 발행되지 않은 예약의 정상 환불도 적용할 수 없다.

원래 group의 UidGraphObserved13건은 모두 Pending이며 2개 이상 member UID graph와 endpoint-ready 관측은 각각0건이다.
이것은 **NeverExecuted 증명이나 물리 반환 증명은 아니다**. 바인딩되지 않았다는 추가 사실도 이 집계만으로 주장하지 않는다.
원래 실행의 observation link, allocation snapshot, release fact, meter source, usage report, usage/release candidate provenance,
settlement/decision, usage interval/ledger는 모두0이다. Unknown reservation/credit hold는 각각1개다.
전체 중앙 allocation source1/registration1/session0·release source/session0·적격 실행0이다.
중앙에 없다는 사실을 모든 외부 보존 원문이 없다는 전역 증명으로 확대하지 않는다.

[당시 v243 기록](release-pilot-scope-baseline-v0243.md)은 quota 때문에 두-rank 생성이 실패했고 source allocation evidence도 없었다고 명시한다.
[v440 대조](runtime-gpu-allocation-observe-v0440.md)에서도 같은 Pending13/원문0을 확인했다.
이번은 최신 배포의 현재 guard를 상세 재검증한 것이지, 누락 증거 문제를 처음 발견하거나 복구 구현을 추가한 것이 아니다.
당시에 생성하지 않은 원문을 앞으로 수집해 과거 증거로 만들 수 있다고 가정하지 않는다.

같은 트랜잭션에서 기존 `CreditExecution.mode/uncertain/prepare`를 직접 대조했다.
enabled/uncertain을 먼저 확인한 뒤, **인증이 아닌 diagnostic Actor**와 Credit-enforced 입력으로 guaranteed pre-DML 거절만 검사했다.
기존 경로는 `CreditExposureUncertain`409를 반환했고 transaction_read_only=on을 재확인했다.
새 사용자 요청을 인증/수용한 시험이 아니다. 실제 reserve·DML·정산·quota/slot 변경은0이다.

## 코드와 대조한 복구 경계

- [기존 batch recovery](../../packages/server/src/gpu_platform/application/recovery.py)는 `require_batch`를 요구한다.
  LWS를 batch로 취급하거나 이 조건을 삭제해 재사용하면 안 된다.
- [기존 serving reservation](../../packages/server/src/gpu_platform/application/serving_reservations.py)은 미발행 예약만 안전하게 취소한다.
  원래 Create Done을 timeout/현재 Pod 부재로 미발행 상태로 바꾸지 않는다.
- [기존 runtime permission](../../packages/server/src/gpu_platform/application/runtime_permissions.py)의 Owned는 현재 권한 아래 원래 실행 정리/읽기를 허용한다.
  NewAdmission은 현재 Run·Submitted·원래 LWS UID·유효한 launch window와 Credit을 요구한다. Owned를 새 실행 허가로 승격하지 않는다.
- [기존 중앙 usage/release 경로](../../packages/server/src/gpu_platform/adapters/postgres/serving_metering.py)에는
  원래 실행의 적격 provenance·signed 사용량·독립 반환 사실·현재 source/head·독립 심사가 필요하다.
  새 source437/새 key/epoch/owner로 과거 누락을 소급 증명하지 않는다. 새 회계기/수동 SQL/tenant·project 우회는 금지한다.

## 실제 시험과 보존

기존 `tests/test_user_serving_unknown_recovery_audit.py` **4 수집/실행/통과**, fail/error/skip0이다. 신규 case0이다.
32경쟁의 동일/서로 다른 멱등 key·service 재생성·읽기 전용 Credit 거절·worker 재생성/잘못된 batch 복구 거절을 확인했다.
실제 새 `/tmp` PostgreSQL/API와 합성 LWS 시험이며 실제 GPU/물리 반환/whole-host 재시작 수용은 아니다.
원래 두 subprocess는 terminal0·JUnit/원문을 보존했다. source1,369는 v455와 같다.
이번 installed prefix 시험·전체 pytest 실행0이다. 직전 v455 전체12,896은 **수집만**인 이전 기록이다.
SQL001..062/uv.lock·원본11/동결45/native62·historical raw·v455 private281 해시를 대조했다.
보존35DB 접촉·host/kernel/resource/credential 변경·새 source/claim·Unknown/Credit/quota/slot 변경0이다.

## 다음 작업과 중단 조건

P1-O3의 다음 입력은 **원래 실행과 연결되는 보존 native/custody·signed 원문과 provenance**다.
입력이 확보되면 기존 검증/ACK·중앙 심사/정산·CAS 정상 복구의 실제 실패/경쟁/재시작 시험을 수행하고 current 적격을 확인한다.
그 뒤 설치한 v3의 original pre-pin·독립 source·actual root/member/GPU 철회/부분·전체 반환·비영 LWS 정산·claim·멀티노드,
same P2 공식 사용자 여정, P3 운영/복구/RC·고정 전체 회귀 순서다.

현재 중앙 증거와 기존 경로만으로 원래 Unknown의 정상 정산을 완료할 수 없다.
검증할 원래 입력이 확보되지 않으면 같은 배포/권한 확인/부재 관측을 반복하거나 정산 가능하다고 약속하지 않는다.
안전 경계나 대상·배포 수용 경로의 변경은 별도 결정 사항이지 host 승인에 포함된 임의 우회가 아니다.
원래 적격 원문이 확보되지 않는 경우의 **대안 제안**은 기존 pilot DB/Unknown/원문/자원은 그대로 보존하고,
독립된 신규 설치에서 최초 구성부터 실제 권위·GPU·중앙 정산·P2/P3를 검증하도록 수용 기준의 설치 대상을 명시적으로 변경하는 것이다.
이는 현재 승인된 다음 실행 단계가 아니다. 기존 tenant의 Credit 우회나 과거 Unknown 복구 성공으로 표시해서도 안 된다.
대상·DB/민감 자격 목적지·영향 및 목표의 same-install 조건에 관한 별도 결정과 안전 대조가 선행되어야 한다.
첫 배포판 미완료이며 goal 완료·목표 축소를 선언하지 않는다.
