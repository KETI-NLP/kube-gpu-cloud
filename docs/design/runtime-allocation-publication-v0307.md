# 원래 할당 원문의 journal 보존과 재전송

2026-10-05 KST, 개발 v0.307, 기준 `5c95957`, DB schema062.
[현재 상태](status.md)와 [검증 기록](../evidence/runtime-allocation-publication-v0307-2026-10-05.json)을 함께 본다.
이 변경은 실제 공급자가 만든 원문을 실행 journal과 기존 allocation outbox에 연결하는 로컬 구현이다.
공급자 자체, 설치된 CRI 집행, GPU 실행·반환과 사용자 LWS 정산의 실제 수용은 아직 완료하지 않았다.

## 원문을 먼저 보존하는 순서

intent-v2는 실제 시작 원문 전에 최초 OCI·claim·journal·bootstrap을 보존한다. 이후 공급자 원문을 바로
outbox에만 쓰면 journal과 outbox 사이의 실패 때 무엇을 발행해야 하는지 원래 실행 이력으로 확인할 수 없다.
새 RuntimeAllocationPublisher는 동일 RuntimeDispatchAuthority lease에서 다음 순서를 실행한다.

1. 공급자가 준 allocation-authority-snapshot-v1 전체 원문을 분리 복사한다. 원래 source 등록·키·session,
   target의 할당 신원과 현재 permission/ownership/allocation·node boot를 검사한다. 현재 조회 전후 시각과
   최초 원문은 admission 창도 검사하며, started_at은 공급자 원문 그대로 사용한다. 권한 조회는 기존
   state/Owned 계약을 재사용하므로 새로운 중앙 operation을 허용하지 않는다.
2. 원래 signed native journal에 AllocationSnapshot을 내구 append한다. 별도의 할당 작업/권위 저장소가 아니라
   기존 journal의 원문 보존 record이며, allocation 발행 ID는 원래 binding과 snapshot hash에 묶인다.
3. 그 원문 그대로 기존 AllocationOutbox에 서명·append한다. 기존 relay의 lookup-before-retry로 전송하고
   기존 ACK·head·등록 현재성·Gap/Conflict·quarantine을 사용한다.

GPUNode의 provider 전용 retain_allocation/flush_allocation은 이 경로를 사용한다. 공개 controller dispatch나
사용자 요청에 snapshot 입력을 추가하지 않았다. 새로운 source/key/epoch/session/journal을 자동 생성하지 않는다.
모든 record·응답의 accounting/release/execution 상한은 false다. 새 중앙 SQL·회계기·Credit 경로는 없다.

## 유실과 원래 이력 복구

journal 저장 전 실패는 원문을 보존하지 않았다는 뜻일 뿐, 실제 공급자 효과가 없었다는 뜻이 아니다.
그 효과의 Known/Unresolved와 원래 조회는 공급자가 책임져야 한다. publisher가 새 시작 시각으로 재발행하지 않는다.
journal commit 뒤 응답 유실 또는 outbox 실패 때는 원래 journal의 snapshot을 그대로 복사한다. 이미 보존한
sequence의 retry는 byte 내용이 같아야 하며, 다른 원문으로 갱신하지 않는다. 중앙 commit 뒤 응답 유실은
기존 receipt 조회로 복구하고 두 번째 POST로 동일 사실을 새로 만들지 않는다.

outbox는 journal 원문의 정확한 prefix여야 한다. journal에 없는 local tail·다른 session·다른 source 등록/키를
새 원래 이력으로 채택하지 않는다. 같은 source/session의 후속 heartbeat는 첫 allocation의 신원·자원·시작 시각을
그대로 유지하고 observed_at과 sequence/hash-chain만 진행한다. 최초 시작 기한이나 deadline이 지나도 현재 권한과
실제 held allocation이 유지되면 heartbeat를 기록한다. 시간 경과가 할당 종료나 반환은 아니다.
종료 원문은 이 open-heartbeat 경로의 범위가 아니다.
실제 반환 증거가 없는 종료 시각이나 physical release를 발행하지 않는다.

Create/Start의 원래 lease는 journal에 보존한 마지막 snapshot의 등록 digest·session·sequence·전체 raw hash가
ACK된 현재 head와 정확히 같아야 한다. 새 원문이 journal에만 있고 outbox에 아직 없을 때도 이전 ACK로 실행하지
못한다. 원래 reader가 사라진 상태는 provider의 source_current boolean으로 대신할 수 없다. 이 검사는 source
연속성을 유지할 뿐 allocation/deadline/fence의 독립 권한을 만들지 않는다. Owned 복구는 실행 gate와 구분한다.

재시작 때 원래 signed bootstrap과 journal/key, source 정책·outbox를 사용한다. outbox가 비어 있으면 기존
pending reader로 연결한 뒤 journal 원문을 복사·전송한다. 원문은 있고 ACK가 없는 경우에는 기존 keyless relay로
그 원문을 먼저 전송하고, 기존 reader를 구성한 뒤 남은 journal prefix를 복구한다. pending 조건을 완화하지 않았다.
이미 보존한 원문 복구/전송은 admission 만료나 실행 권한 철회 뒤에도 가능하지만 새 관측과 새 실행은 별개다.
중앙 source 인증/철회는 매 요청 유지되며 복구가 이를 우회하지 않는다.

기존 native Known/Unresolved, deadline/device 작업과 signed bytes는 유지한다. 원문 record가 없는 구형 journal의
replay shape도 동일하다. journal의 observed_ns를 allocation 시작 시각이나 권한으로 재해석하지 않는다.

## 증거 수준과 다음 수용

신규 시험은 실제 로컬 private 파일·원문·서명·journal/outbox·원래 bootstrap 복원과 동시 호출을 사용한다.
현재 공급자·creation lease·Kubernetes/OS/BPF/GPU는 fixture이며, 중앙 수용은 새 /tmp PostgreSQL의 기존 source/
receipt/current-head 경로다. 보존35DB는 기동하거나 migrate하지 않았다. 실제 pilot 접촉·변경은 없다.
최종 실행 수와 전체 수집 수, 중간 실패, wheel 설치·보존 결과는 검증 JSON을 우선한다.

최종 고정 소스의 관련39파일1,571개가 수집/실행/통과했고 실패/오류/건너뜀0이다. 비중복14/13/12파일의
551/447/573개는 각각 exit0·경고2이며 신규41개를 포함한다. 전체335파일8,015는 수집만이다.
보강 전 관련1,569통과·focused/초기 오류·중단은 최종에 합산하지 않는다. fresh 완전 offline wheel7/의존성31/
module7/console27·추가 wheel-only module9/payload548·Ruff/format5·mypy4·보호 자료를 확인했다.
최종 pytest/새 /tmp PG 잔여 process0이며 실제 pilot 접촉/변경0이다.

다음 P1-O3의 필수 작업은 실제 sole creator/current provider가 자기 할당 효과와 원래 시작 원문을 만들고 이 경로에
공급하는 scoped 배포다. publisher 입력·서명·장치 설정 성공·ACK만으로 그 권위가 생기지 않는다. 원래 CRI/OCI/cgroupfs/
readonly image/Secret/mount/CNI·launcher/shim/owner와 실제 OS/device 제어의 영향·자격 목적지·restart/rollback을
기존 pilot 승인에 직접 대조한다. 같은 승인이나 완료한 준비·원문 발행·peer/IPC/FD 시험을 다시 작업으로 반복하지 않는다.

이어 실제 GPU 실행·직접 우회·기한/단절/재시작·모든 generation/thread/FD/context/DMA 반환과 같은 사용자 LWS의
비영 중앙 정산을 수용한다. 다중 노드·진척/ETA·중지/drain, 동일 offline 설치의 P2 API/CLI/worker 사용자 여정,
P3 배포·복구·운영 runbook과 고정 전체 RC는 남아 있다. 선택 기능을 추가하지 않으며 첫 팀 배포판은 미완료다.
