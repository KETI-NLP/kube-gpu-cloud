# 상세 트랜잭션·복구 계약과 검증 사례

설계 v0.3 / 2026-09-16 / 로컬 슬라이스 구현 착수. [데이터 모델](domain-and-state.md)과 [정책](policy-and-accounting.md)의 규칙을 구현 단위로 구체화한다. 아래 절차는 SQL migration이나 실행 코드가 아니다.

## 1. aggregate 경계와 잠금 순서

Identity/Policy/Workloads/Accounting/Operations가 application unit-of-work를 공유한다. ORM 객체/Session은 요청·worker 단위로 격리하고 외부 RPC 중 transaction을 유지하지 않는다. session middleware가 current tenant를 고정하고 복합 FK와 명시적인 tenant predicate를 함께 적용한다. database row-level security는 추가 방어 후보이며 application object authorization을 대체하지 않는다.

교차 업무 transaction의 공통 lock 순서는 `tenant policy guard → principal authorization guard → team/project policy guards(ID 정렬) → workload → attempt → physical/quota/budget buckets(scope_type,ID,resource 정렬) → reservation/interval`이다. 일부 단계가 없는 transaction은 해당 부분을 건너뛰되 이미 잡은 뒤 앞 단계 lock을 새로 얻지 않는다. admission과 정책 변경/계정 비활성화는 해당 guard를 공유한다. 사용자 cancel은 tenant/principal/project 인가 guard를 먼저 공유 잠금하고 idempotency claim 다음 workload를 잠근다. 시스템 cancel은 별도 시스템 신원 경로다. workload 이후에는 policy guard를 재획득하지 않는다. admission 재평가가 필요하면 별도 transaction으로 나눈다.

버전 검증만 하고 권한 변경 transaction과 아무 lock도 공유하지 않으면 권한 철회와 grant 발행이 경합할 수 있다. authorization guard revision이 이 경계를 직렬화한다. commit 뒤 발생한 철회는 새 generation/revocation으로 집행하며 이미 승인된 실행의 회수 지연은 별도로 관리한다.

v0.3 기본 isolation은 READ COMMITTED다. 읽기 policy/authorization guard는 FOR SHARE, 해당 정책/membership writer는 같은 guard에 FOR UPDATE, workload/소비 bucket은 FOR UPDATE를 적용한다. lock 획득 뒤 현재 정책을 다시 읽는다. transaction 전체 retry와 수치는 [구현 계약 §3](implementation-contract.md)을 따른다. 같은 멱등 key의 취소 재시도는 현재 인가 확인 뒤 원 응답을 반환하며 이미 적용된 If-Match로 다시 실패하지 않는다.

## 2. operation 의미와 제출

`submit operation`의 성공은 해당 desired generation을 local Execution에 지속하고 agent가 이를 ACK한 상태다. compute 시작/완료는 아니다. 초기 API 202는 DB 의도만 내구화됐다는 의미다. fake도 동일 단계의 fake Execution ACK를 제공한다. agent가 오랫동안 없어도 operation은 Accepted/Running과 AgentUnavailable 사유를 보이며 workload/의도를 삭제하지 않는다. 사용자는 취소 가능하다.

제출 transaction:

1. 인증 및 객체 권한을 평가하고 canonical request hash를 계산한다. 현재 권한을 검사한 뒤 기존 idempotency 응답 조회를 허용한다.
2. unique(tenant,principal,project,route,key)를 insert/충돌 확인한다. 같은 hash는 기존 resource/operation, 다른 hash는 409.
3. Workload와 ordinal=1 Attempt(Queued), submit Operation(Accepted), AuditEvent, Prepare outbox를 같이 기록한다. immutable spec/template/data version을 고정한다.
4. commit 후 202를 반환한다. 외부 agent 호출은 하지 않는다. crash 시 같은 key로 저장된 결과를 회수한다.

취소가 Prepare 전에 수락되면 cancel generation의 tombstone이 먼저 적용될 수 있다. 뒤의 Prepare는 Stale ACK, submit operation은 Superseded로 끝나고 cancel operation은 생성 차단·자원 미할당 증거 후 Succeeded로 끝난다. UI가 submit Superseded를 학습 코드 실패라고 표시하지 않는다.

## 3. admission과 예약

reservation state는 Held→Bound→Releasing→Released, 또는 미소비 Held→ReleasePending→Released다. expiry는 state 전이가 아니라 재평가 사유다. release 전 quota 합계에는 Held/Bound/Releasing/ReleasePending/Unknown을 모두 포함한다. actual allocation은 동일 reservation의 소비 관측이며 quota에 다시 더하지 않는다.

admission transaction은 lock 순서에 따라 current membership/revision·desired Run·active attempt·remaining time·resource envelope·physical domain을 검사한다. quarantine/관측 불확실 장치는 후보에서 제외한다. 선택 pool이 중복된 물리 자원을 가리켜도 공통 capacity bucket에서 이중 예약을 막는다. reservation, grant, command outbox와 감사가 한 commit에 생긴다. 외부 AdmissionCheck Ready 설정은 이 commit 다음이며 실패하면 같은 grant를 재사용해 재시도한다.

grant는 attempt/epoch/generation/resource_hash/policy_revision/grant_revision에 결합하고 로컬 Execution에 저장된 값과 비교한다. grant의 start window와 runtime hard deadline은 구분한다. start window가 지난 미시작 attempt는 실행 금지 처리 후 재승인하며 grant만 갱신해서 취소/정책 변경을 건너뛰지 않는다. 실제 사용 여부 미확인은 quota를 묶고 명시된 reconciliation을 요청한다.

부정확한 실제 자유 GPU 관측을 이유로 동일 물리 capacity를 늘리지 않는다. Kueue reservation과 플랫폼 reservation은 소유권 ID로 연결하지만 분산 원자 commit은 없다. admission timeout은 Kueue 재대기와 local fencing을 처리한 후 platform reservation을 풀어야 한다.

## 4. outbox와 inbox

outbox 이벤트 ID는 재시도 중 불변이다. worker lease_epoch는 delivery 소유권이며 workload generation/attempt epoch와 다른 축이다. 늦은 worker completion은 CAS 0행으로 무효화하고 외부 ACK도 최신 desired를 덮지 못한다. 최대 retry 초과는 DeadLetter, aggregate reconcile은 계속 동작한다. DeadLetter를 operation success로 처리하지 않는다.

agent inbox는 command ID/hash를 local 내구 저장한 뒤 Received ACK를 보낼 수 있다. Applied ACK는 spec/desired를 Execution에 지속한 이후만 보낸다. 두 ACK를 섞지 않는다. command cursor는 Received watermark, workload view의 observed_generation은 Applied 기준이다. 실행 생성·삭제 결과는 observations로 별도 전달한다. agent 로컬 spool은 동일 UID/generation/epoch를 유지하고 재기동 시 이어 보낸다.

관측 unique key는 cluster/execution_uid/producer_boot/seq. DB는 중복 event insert 결과와 read-model 변화·allocation/ledger outbox를 같은 transaction으로 묶는다. sequence gap이 있으면 최신 snapshot은 상태를 갱신할 수 있지만 회계 증거 누락은 provisional로 유지한다. 늦은 과거 allocation 증거는 상태를 역행시키지 않고 원장 정정으로 연결한다.

## 5. 종료·미할당 취소·checkpoint

실행하지 않은 작업의 취소도 Pending Prepare가 남아 있을 수 있으므로 `NotAllocated` 값 하나로 최종 종료하지 않는다. 최신 cancel이 local tombstone으로 내구화됐고 해당 epoch로 객체를 만들 수 없으며 기존 owner graph가 없음을 확인한 뒤 ReleaseVerified(no-allocation evidence)로 바꾼다. 중앙에서 아직 agent에 한 번도 전달되지 않았음이 transaction log로 확정되고 전달 queue를 원자 취소할 수 있는 경우만 중앙 증거로 종료한다.

할당된 경우 stop parent/recreate fence→모든 rank/보조 자원 정리→runtime/device 반환→cleanup profile 증거 순이다. cancel operation은 증거 확인 뒤 Succeeded이며 원장 Final은 별도 단계일 수 있다. timeout은 실패 관측이 아니라 stop reason이고 자동 재시도의 이유가 아니다.

checkpoint Complete는 expected rank/shard manifest·immutable object version·format/runtime·writer epoch 검사와 reference pin transaction을 거친다. resume은 workload lock 안에서 old attempt ReleaseVerified, checkpoint Complete/접근 권한, 남은시간>0, 최신 membership를 검사하고 새 attempt를 기록한다. artifact 삭제는 같은 reference guard를 사용해 활성 resume과 경합하지 못하게 한다.

## 6. 원장과 시계

Allocation의 identity는 pod UID+resource claim/container 범위+allocation sequence로 정의하고 device UUID가 없을 때 그 정확도 수준을 기록한다. interval end를 아직 모르면 NULL과 evidence bounds를 저장한다. end<start 또는 음수 자원량은 제약 위반이며 자동 0 보정으로 숨기지 않는다. 실제 시간 근거가 불명확하면 correction-needed와 보수 상한을 사용한다.

정산 key는 `(interval_id,segment_start,segment_end,entry_kind,revision)`이며 period 경계 split은 동일 interval lock 안에서 한다. 예약→소비 전환과 ledger append/aggregation watermark를 원자 commit한다. 재집계는 원본 원장에서 재구축하며 monitoring GPU utilization은 차감 근거가 아니다. 마감 후 늦은 증거는 원본 수정 없이 adjustment entry, 원인·승인·counter-entry 연결을 기록한다.

로컬 monotonic 측정은 같은 boot에서만 직접 비교한다. 부팅이 바뀌면 persisted UTC anchor·최신 관측 bounds·누적 consumed의 최대 보수값을 사용하고 이전 boot monotonic 값끼리 빼지 않는다. clock 신뢰가 부족하면 신규 grant/연장 금지, 기존 hard_stop_at의 안전 집행을 시도하고 overrun/Unknown을 표시한다.

## 7. 최소 계약 사례 — 아직 미실행

| 사례 | 입력·장애 | 기대 상태/transaction 결과 | 연결 티켓·시험 |
|---|---|---|---|
| C-01 | 같은 principal/key/spec 20 concurrent submit | Workload/Attempt/Operation 각 1, 같은 ID; 다른 spec은 409 | T-04, AT-17 |
| C-02 | quota 1에 50 admission, 각각 GPU=1 | active reservation 총량≤1, 나머지 Queued; actual 관측 후에도 총량 이중 증가 없음 | T-09, AT-02 |
| C-03 | membership 철회와 admission 동시 commit 경쟁 | guard 직렬화; 철회 선행이면 grant 없음, grant 선행이면 revoke generation으로 명시 회수 | T-03/09, AT-01·17 |
| C-04 | cancel generation=2 적용 후 start generation=1 | tombstone 유지, 새 객체 생성 없음, submit Superseded/cancel 완료 조건 분리 | T-05/07, AT-17 |
| C-05 | 외부 객체 create 후 worker crash | 동일 UID 재관측, second create 효과 없음, 타 소유 UID는 Conflict | T-05/08, AT-17 |
| C-06 | grant 만료 직전 node 단절 | health Unknown, reservation 유지, 새 attempt 금지, ledger Provisional | T-07/09, AT-16 |
| C-07 | attempt1: GPU A 0~60초, B 10~70초; attempt2: GPU A 100~130초 | workload 소비 100초, GPU 소비 150 GPU-second; 대기 70~100초 제외 | T-09, AT-05·08 |
| C-08 | checkpoint shard 누락·업로드 성공 ACK만 수신 | Complete 아님, resume 거절, 이전 정상본 pin 유지 | T-11, AT-05·18 |
| C-09 | compute 성공, 필수 artifact 업로드 실패 | Finalizing/PublicationFailed, 계산 재시작 없음, GPU 정리·원장은 계속 | R-02, RV-09 |
| C-10 | GPU pool model view와 mixed view 동시 승인 | shared physical cap 준수, 중복 queue 명목 합계로 증액 없음 | T-09/10, AT-02 |
| C-11 | backup에 Active lease, 최신 journal은 Revoked | recovery mode에서 새 발급/조회 차단, 철회 대조 뒤에도 부활 없음 | R-03/07, AC-06 |
| C-12 | 불통 node의 Pod API만 force-delete됨 | RuntimeReleased 미충족, quota/노드 재사용 보류 | T-07/10, AT-54 기본 |

위 행은 test 코드와 통과 기록이 아니다. 실제 PostgreSQL 동시성·fake·K8s·GPU가 필요한 사례를 구분해 구현하고 증거를 traceability에 연결한다.
