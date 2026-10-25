# 파생 관측의 원래 사용자 시작 경계 — v0.817

## 발견한 필수 연결 누락

P1-O3/R2-A의 실제 source/S1·사용자 실행 결속 경로를 확인했더니
`OriginalTargetDriverLifecycle.bind_process`, RM actor boundary, history의 사용자
window/뷰 경로가 과거 task-file/lineage/large-lineage 3모드에만 연결되어 있었다.
그 뒤 추가된 page guard부터 control queue까지9모드는 capture 자체는 동작하지만
공식 Create callback의 원래 사용자 cut을 남기지 못했다. v0.816의 직접 Spark
private fixture가 수동 cut을 확인한 사실은 이 공식 제품 경로의 수용 증거가 아니다.

이 변경은 선택 진단을 늘리는 작업이 아니라, 이미 선택한 관측과 사용자 실행을
기존 source/S1에 연결하는 누락 보정이다. 새 hook·Raw mode·권한·회계기·source를
추가하지 않는다. 기본 미선택 실행에 공용 queue birth나 이 선택 진단을 강제하지 않는다.

## 계약과 순서

1. 기존 원래 source/current와 capture Begin/Ready를 S1에 내구 보존한 뒤 관측을 arm한다.
2. 선택된 파생 관측이 있으면 native Create **이전** `Dispatch`에 process observation
   intent `original-gpu-observation-process/v2`를 기록한다. 정확히 하나의 파생 mode가
   Begin/Ready만 가진 상태여야 한다. 이미 Read/Raw/End이거나 다중 파생 mode면 거절한다.
3. 원래 Create 완료 callback 안에서 기존 `OriginalNativeCurrentReader`가 유지한
   pidfd·cgroup custody와 initial-wake task 세대를 확인한다. 아직 Create 결과를
   성공으로 기록하기 전에 `original-task-process-window/v4` cut을 만든다. 이 시점은
   사용자 Start 이전이지, OCI init의 Create 이전이라는 주장이 아니다.
4. 같은 `GPUDriverProcess` kind에 v2 binding과 v4 cut을 COMMIT한다. intent v2가
   요구하는 cut 누락이나 v1 downgrade는 replay에서 거절한다. 그 후에만 기존 Create
   결과와 새 Start의 원래 권한·source/current·holder/window 재검사를 통과할 수 있다.
5. 기존 Read intent→Raw COMMIT 이후 정확한 기존 decoder의 파생 lineage에서 사용자
   관측 뷰를 만든다. 같은 원래 holder/cut을 전후 확인하고 pre-cut/교차 cut 호출을
   제외한다. 전체 Raw·pre-cut/다른 task·미해결 효과는 삭제하지 않는다.
6. 같은 S1의 publisher/outbox/archive/headACK를 사용한다. 응답 유실 뒤에는 동일한
   서명 원문을 재사용하고 키 없는 outbox 재시작도 기존 경로를 따른다.

`before_create`라는 기존 함수명은 Create 완료 기록 **전** cut 검증을 의미한다.
Create 때의 init 생성·runtime/NVIDIA 준비 효과를 없었던 것으로 처리하지 않는다.
그 효과는 이미 arm된 전체 Raw에 남으며 사용자 뷰는 전체 효과 inventory가 아니다.

## 닫힌 지원 표와 과거 이력

- v1 task-file, v2 lineage, v3 large-lineage window의 mode·counter·bytes/의미는 그대로다.
- 새 window v4는 정확히9개 기존 mode만 허용한다: page guard, task page, policy copy,
  Unix registration/file, client context, firmware control, control copy/queue.
  native1024/task256, 원래 worker/start·task ordinal/start-boottime·Begin/Ready hash를
  고정한다. PID만 같은 task, 반올림한 start ticks, 늦은 root/return 채택은 없다.
- producer/actor/계약/사용자 선택기가 같은 닫힌 mode 표를 사용하고, actor는 정확한
  기존 concrete capture type만 boundary를 읽을 수 있다. 새 observer provider나
  임의 address/bytecode·capacity 입력을 허용하지 않는다.
- 과거 v1 intent/binding에 파생 mode가 있으나 cut이 빠졌어도 그 원문과 서명은
  계속 읽는다. 단, 현재 코드의 새 Start는 거절한다. 기존 Owned 정리 경로는
  유지하며 cut 보충·재서명·Create 재실행·새 source로 과거 누락 소급 증명은 하지 않는다.
- 새 v2 intent만 replay state에 선택 profile을 추가한다. v1의 기존 replay state와
  signed bytes를 변경하지 않는다. receiver의 기존 native-process provenance envelope는
  새 명시 binding v2/window v4를 구조 검증하되 native key/history attested나 physical
  권위로 표시하지 않는다. 생략된 전체 native intent/history는 원래 publisher가
  검증하며, 수신한 3개 서명 레코드만으로 이를 독립 인증했다고 하지 않는다.

## 실패·재시작·회계 경계

binding COMMIT 전후 응답 유실, 누락, 현재 권한/CAS·holder/cut/boundary 손실을
기존 Unknown/immutable history로 처리한다. Create를 재실행하거나 사용자 PID를
새로 발견해 채택하지 않는다. stale CAS는 남의 live capture를 닫지 않는다.
Read/Raw 불확실성은 기존 one-shot/같은 원문 재전송 경로를 따른다. 원래 Gap과
source 회수/키/epoch 경계를 완화하지 않는다.

cut이 없는 기존 파생 진단의 명시 typed 결과는 유지하되 공통
`last_task_file_custody`나 사용자 뷰를 새로 채우지 않는다. 사용자 cut이 있는 경우에만
같은 내구 Raw의 lineage를 공통 뷰에 연결한다. 첫 후보 회귀에서 이 기존 무결속
진단 계약 위반을 발견해 producer를 보정했으며 기존 시험 기대값을 완화하지 않았다.

첫 사용자 뷰 해석에는 기존 원래 live holder 검사를 유지한다. 단순 소멸/404/관측
누락을 Exited로 해석하지 않는다. 이미 검증한 동일 Raw/뷰의 재전송과 처음부터
종료한 프로세스에 대한 새 뷰 생성은 다르다. 이번 합성 holder-loss 시험은 실제
원래 pidfd의 양성 Exited 시험으로 집계하지 않는다. GPU 물리 반환·독립 end/fence는
별도 적격 증거가 필요하다.

후속 mode41의 [명시 종료 원문 보존](exited-client-storage-retention.md)은 원래 pidfd의
양성 Exited와 보유 cgroup/current를 사용한다. 이 문서의 기존 기본 live 경로와 과거
검증 결과는 유지하며, 단순 holder 손실을 종료로 해석하는 변경은 아니다.

사용자 뷰와 모든 provenance의 physical/accounting/전체 FD-VMA·delegation/complete
inventory 권위는 false다. Core19·기존 중앙 usage/release·원장·Credit·Unknown·호출
slot을 변경하지 않는다. NVML ALL의 기존 거절과 RM 진단의 물리 승격 금지는 그대로다.

## 검증 수준과 다음

구현·로컬 계약·S1/Create/Start·실패/재시작·API/archive/ACK 시험 결과는
[검증 기록](../evidence/derived-user-window-binding-2026-10-21.json)에 기록한다.
9모드의 v4 root/counter·v1..v3 거절/호환, 원래 holder/current/CAS·commit 유실,
구버전 cut 누락의 새 Start 거절과 Owned 정리, Raw COMMIT 이후 뷰, ACK 유실·키 없는
재시작·비영 Credit hold 불변을 구분한다. 합성 kernel/OCI를 실제 클러스터 권위로 세지 않는다.

넓은 회귀4629건 중 TEST fixture 이름 충돌4건은 구형 task-file 생성 전에
지역 import가 동명 함수를 가려 발생했다. 생산 bytes는 그대로 두고 TEST1파일의
import/호출 이름만 바꾼 뒤 실패4건·9모드 양성·계약·전송을 포함한 영향96건과
동일 실행 통합1건을 재실행했다. 두 source의 결과를 단일 최종 source4629건
전체 통과로 합산하지 않는다. 상세 nodeid/JUnit·서로 다른 source pin은 검증 기록에 둔다.

별도 통합 시험은 같은 원래 실행에서 Ready→Create intent→GPUProcess→v2/v4 binding
→Start→32-frame Raw COMMIT→사용자 뷰→기존 publisher/API/headACK를 잇는다.
Raw 이전 provenance 3묶음 시험과 달리 Raw 분할 묶음까지 모두 보존·ACK되므로
전송 수는 고정3이 아니라 실제 outbox retained 수로 대조한다. 응답 유실 뒤 window
원문/received_at 보존·keyless 재시작·window archive 검증과 비영 회계 불변을 확인한다.
이 추가 LOCAL 시험은 제품 클러스터 GPU 실행이나 전체 물리 효과 수용이 아니다.

이번 클러스터 작업은 승인된 같은 Spark 환경·권한·기존 설치/제품의 읽기 전용 확인이다.
새 hook·GPU 실행·host 설치/설정/RBAC·제품 rollout·업무 source/Unknown/Credit/slot
쓰기·Unknown 재조회·DB35 접근은 없다. 이전 v0.816의 실제 GPU 자료를 새 소스의
실제 제품 source/S1 수용으로 재표기하지 않는다. 제품 image718과 host의 기존 payload는
이번 v2/v4 경로가 fresh actual 수용된 새 설치물이 아니다.

다음은 exact580 inventory/physical backend의 미해결 효과·공유/위임/지연·전체 FD/VMA와
독립 allocation/end/fence, 같은 공식 설치의 원래 source/S1/native 실행 경계·내구 Raw/
archive/headACK actual 수용이다. 그 뒤 같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제
다중노드 → 동일 설치P2 → 고정P3/RC·안정 source 전수로 종료한다. 이번 보정된 모드
연결을 다시 구현하거나 선택 진단을 계속 늘리지 않는다. 첫 팀 사용 배포판은 미완료다.
