# v0.383 — 같은 원래 creator의 GPU application 연결

기준 `a90ad48`, 개발 제품 v0.383·DB schema062. 실제 image350/node payload9b8e9c8/native pair365는
그대로다. [검증](../evidence/runtime-gpu-creator-lease-v0383-2026-10-07.json). 첫 팀 배포판은 미완료다.

## 구현 계약

기존 `OriginalDaemonCreator.member()`는 CPU sandbox만 받았다. 새 `application()`은 설치가
공급하는 정확한 GPU `RuntimeTarget`을 같은 원래 node scope에 연결한다. 입력은 인증된 원래
store/enrollment에서 이미 유도되어 있어야 한다. 첫 요청에서 CID/plan/권한을 발견하거나,
pre-CID plan을 여기서 만들거나, 소실된 creator/daemon을 새 PIDFD로 채택하지 않는다.

새 `OriginalGPUCreationLease`와 기존 CPU lease는 동일한 creator/daemon held handle과
metadata RLock/RPC lock을 공유한다. 하나의 creator가 하는 CPU/GPU admission RPC를 직렬화하되
Go가 기다리는 Python callback은 metadata lock만 재진입한다. 별도 daemon·GPU 전용 경쟁 lock을
만들지 않는다. CPU source/execution wrapper는 CPU lease에서만 허용한다. GPU는 정확한 target의
전체 digest를 확인하며 서로의 target을 대체할 수 없다. lease class도 원래 policy에 고정한다.

응답 유실/인터럽트는 기존과 같이 원래 coordinator를 소모하며 기다리던 CPU/GPU RPC가 효과를
재전송하지 못한다. RPC 밖의 callback 실패는 해당 준비를 소모한다. metadata close는 빌린
pidfd/native work를 종료하거나 물리 반환/Unknown·Credit·slot 해제를 하지 않는다.

GPU source owner가 이 typed lease를 쓰면 **listener 소유권 획득 전** 같은 원래 creator/daemon
handle 객체와 target을 재검사한다. 같은 PID bytes의 새 holder는 대체할 수 없다. idle accept에는
metadata lock을 추가하지 않고 기존 admission/current와 accepted Finish drain을 유지한다.

이 lease는 metadata/RPC 조정 부품이다. GPU allocation/독립 deadline/fence/physical release/current
권위를 만들지 않는다. 원래 source/Owned/중앙 permission·CAS·불변 journal·원자 회계는 그대로다.
allocation/head/ACK를 권위로 올리거나 새 회계기를 만들지 않는다.

## 시험 수준

원래 v381 전체 회귀는 **이전 제품 소스 v0.379/TEST v0.380**의 source1,213/400파일9,854에서
종료됐다. 원래 session86159의 네 Popen 모두 exit0, JUnit9,854개가 비중복·전수이며 실행/통과
9,854·실패/오류/skip0다. 종료15:28:53 UTC/wall4,417.524초, source 전후 동일을 **새 코드 수정 전**
확인했다. 진행 log regex 합계를 최종 수로 사용하지 않았다. 새 소스/actual RC 통과가 아니다.

새 API baseline은25건 모두 `application` 부재의 AttributeError로 실패했다. 이는 기존 API의
미지원 계약 확인이며 실제 allocation/권한 결함의 red proof가 아니다. 첫 구현25/25, 추가 계약까지
32/32의 초기 결과를 최종 관련 시험에 합산하지 않는다. 새32에는 실제 로컬 pidfd/자식 Python과
CPU/GPU 직렬화·cross-thread callback·전체 target drift·scope/type/class 변경·응답 유실/queue/
daemon 종료·fork view·원래 holder 거절이 포함된다. GPU/native/current/중앙 권한은 TEST data다.

source constructor4건은 실제 socket/pidfd지만 명시적인 TEST metadata shell을 사용한다.
실제 enrolled GPU factory나 actual positive native/GPU 수용을 증명하지 않는다. 기존 full source/
enrollment/CPU service·worker restart와 제품 CRI IO10 시험은 별도의 관련 cohort로 검증한다.

새 source1,214의 전체401파일9,886은 **수집만**이다. 최종 관련6파일140은 비중복78/62의 원래
두 프로세스 모두 exit0·실행/통과140·실패/오류/skip0·source 전후 동일이며 wall380.179초다.
log/XML/terminal을 확인했다. 이전 전수/초기25·32/설치32를 관련140에 합산하지 않는다.
새 소스의 전수 실행은 아직 수행하지 않았다. 정적/보존 검사는 검증 기록에 별도로 둔다.

fresh offline7 wheels·dependency31·console entrypoint27·payload591의 공식 로컬 설치/사용자 여정·복구와
새 wheel-only32 통과·제품 module316개의 설치 prefix를 확인했다. development pytest/TEST만 append하고 editable .pth를
처리하거나 개발 제품 source를 설치 prefix로 연결하지 않았다. 변경 module의 source/wheel hash를 확인했다.
모의 runtime/합성 외부 원문을 사용한 로컬 수용이며 actual P2/P3/RPO/RTO/RC가 아니다.

이번 actual cluster/host/NET/GPU/RBAC/자격/DB DML/Unknown 변경0·보존35DB 접촉0다.
SQL001..062/uv.lock63·원본11/동결45/native62/역사 원문을 보존한다. 실제 중앙 마지막 조회와
CRI 선언은 v381/v382의 이전 실측이며 이 로컬 증분이 그 현재성을 갱신하지 않는다.
첫 private evidence 생성은 정수 entrypoint count에 len을 적용해 TypeError로 종료됐다.
public evidence 쓰기 전 실패이며 원래 generator를 보존하고 보정했다. 제품 pytest 실패가 아니다.

## 다음 필수 구현·검증

P1-O3는 계속 미완료다. 이번 typed application lease는 **post-CID target**용이며 아직 원래
pre-CID plan→인증된 store→같은 retained GPU lease/factory의 운영 installation composition이 없다.
다음은 이 조립 경로와 실제 cooperating allocation issuer/current provider를 기존 custody/source/
signed journal·중앙 현재성에 연결하고 실패/경쟁/응답 유실/재시작을 검증하는 것이다.

하나의 original creator/enrollment/native dispatch를 보존하는 kubelet-facing CRI 실행 진입점도
필수다. RKE2에 RuntimeClass/handler만 추가하거나 ordinary CRI와 별도 runc를 중복 실행하지 않는다.
global RKE2/kubelet/endpoint·CNI cache/socket mount의 새 영향은 적용 전 기존 승인과 대조한다.
이미 승인한 동일 host 조합을 반복 질문하지 않는다. denied NET 생성을 helper로 우회하지 않는다.

이어 same 실제 CPU/GPU 독립 allocation/deadline/launch fence/physical release·비영 기존 중앙
usage/release·원장·Credit·멀티노드 → 동일 offline P2 공식 여정 → actual P3 복구/RPO/RTO와
최종 고정 RC를 수용한다. 과거 원문을 새 source로 소급 만들거나 Unknown/새 DB·tenant로 우회하지
않는다. BPF open/mknod 제한이나 PIDFD·metadata 조정기는 GPU context 반환 증거가 아니다.
