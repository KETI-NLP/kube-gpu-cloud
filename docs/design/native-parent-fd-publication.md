# 원래 native deadline FD의 부모 보존과 grant 전 연결

후속 [기존 Owned/Raw 복구 연결](native-parent-owned-recovery.md)에서 아래의 당시 잔여 중 같은 살아 있는 원래 부모의 정리·원문 복구를 구현했다. 현재 범위·미완료 조건은 그 문서와 최신 status를 우선하며 아래 시험/공급 수치는 당시 이력이다.

기준 `5bdd19cf` / v0.829 후속 / schema064. [검증](../evidence/native-parent-fd-publication-2026-10-29.json). 직전 [최초 FD 보존](native-deadline-cgroup-fd-custody.md)을 기존 공식 manager→command→runtime→allocate에 연결했다. 단순 미사용 helper가 아니라 새 manager 실행의 grant 전 필수 경로다. 기존 standalone/legacy 실행 계약은 유지하며, 모든 과거 실행에 보호가 적용됐거나 전체 guardian/Owned 복구가 완성됐다고 주장하지 않는다.

## 계약과 실제 연결

[구현](../../packages/agent/src/gpu_platform_agent/runtime_native_fd_custody.py)은 기존 private AF_UNIX/SOCK_SEQPACKET publication 채널을 유지한다. 기존 frontend resource v1은 그대로이고 추가 내부 metadata profile은 `gpu-platform-original-native-kernel-custody/v1`이다. 닫힌 query는 profile/nonce/action/reference/kernel/head, action은 retain 또는 retire뿐이며 상한16KiB다. retain은 원래 anchor pidfd와 cgroup FD 두 개, retire는 FD0개다. ACK는 query digest와 metadata_only=true뿐이며 새 permission/physical/source/accounting bit가 없다. 재접속·새 PID 탐색·새 owner/source/key 생성·native 재실행은 없다.

부모는 **최초 metadata ACK 전에** 알려진 자식의 원래 identity/pidfd와 채널 사본을 확보한다. ACK 후 자식의 정상 SELF cgroup 이동이 먼저 일어나더라도 old-cgroup inspect로 거절하지 않도록 순서를 고정했다. native packet을 받은 뒤에는 원래 startup이 지정한 S1을 read-only로 열고 기존 creator Known response와 GPU reference inventory를 replay한다. plan.controller는 원래 자식이어야 하고, 기존 response 계약이 허용하는 exact SELF cgroup 전환만 같은 pidfd로 검사한다. SO_PEERPIDFD와 전체 identity를 대조하며 최초 방문 peer를 owner로 채택하지 않는다.

sender가 제시한 reference는 원래 S1의 정확한 member여야 한다. 그 대조 **전에는 해당 reference의 경로를 열지 않는다.** 공개 signed bootstrap receipt의 hash/서명·디렉터리 pin·key/plan/target/scope와 원래 execution의 binding/start_before/전체 allocation intent를 검사한다. 원래 `boundary.sqlite3` FD를 read-only/immutable/query_only로 읽고 sidecar·파일 교체/변경·schema/identity 불일치·서명/hash chain·head 불일치를 거절한다. 기존 dispatch replay와 recovery SCHEMA만 재사용한다. private native key/native restore·writer flock 획득/해제·journal/outbox 쓰기는 없다. 원래 producer는 기존 authority mutex를 잡은 상태에서 교환한다. 부모의 첫 S1 pin은 이후 retire에도 유지한다.

원래 deadline snapshot과 anchor/timer의 성공 receipt를 대조하고, 실제 kernel pidfd 및 cgroup2 객체를 자기 CLOEXEC FD로 복제·live 검증한다. **부모 사본을 먼저 보존한 뒤 ACK**한다. Source는 기존 typed host admission의 runtime에 연결된 고정 publisher만 사용한다. allocate에서 기존 claim/AllocationAttempt/device 효과 **전에** retain을 단회 실행하고, 효과 직전에도 같은 record/원래 manager peer/current를 검사한다. 기존 중앙 권한·creation lease·원래 GPU kernel/current·장치 허용 검사는 제거하지 않았다. ACK는 그것들을 대신하지 않는다.

| 경계 | 처리 | 아닌 것 |
| --- | --- | --- |
| retain ACK 미확인 | source 단회 latch·grant 거절, 수신한 부모 사본 유지 | timeout 환급/재전송 grant |
| ACK 후 자식 종료 | 부모의 원래 FD/pin 유지, live PID/path 재개방 불필요 | GPU backing 반환/fence |
| EOF/검증 실패 | receiver 실패·사본 유지, 재접속 없음 | 새 owner 채택 |
| 빈 receive timeout | 같은 수신 대기 지속 | peer 사망 판정 |
| 수신 뒤 검증 timeout | 단회 실패 처리 | 무조건 수신 재개 |
| 기존 정상 claim 정리 완료 | 기존 fresh central/native 검사→claim CAS/result 이후 retire, 자기 metadata 사본만 닫음 | 별도 회계·새 반환 fact |

정상 retire는 기존 `runtime_gpu_claim_release._result`의 새 결과/재조회 공통 경로에 연결했다. 따라서 현재 중앙 settlement 재검사는 계속 실행된다. 같은 원래 record와 durable GPUClaimReleaseResult가 필수이며, 확인된 retire의 source 재조회는 추가 RPC/claim CAS를 만들지 않는다. retire ACK가 유실되면 단회 불확실성을 유지해 자동 재시도하지 않는다. 부모는 unretired 사본이 있으면 `manager.close`로 사본/원래 stack을 버리지 못하게 한다. **미발행/실패의 별도 metadata 정리와 Owned 접속은 다음 잔여**다. 이를 정상 GPU 반환이나 과거 Unknown 해제로 대신하지 않는다.

실제 pidfd 생성자 중 KeyboardInterrupt/SystemExit에서 자기 duplicate가 누수되는2경우를 재현해 `ProcessHandle.__init__`의 BaseException 정리를 보완했다. 빌린 FD는 유지하고 원래 중단을 전파하며 일반 오류의 기존 닫힌 code도 유지한다. 모든 비동기 신호 시점/OS 정리 실패의 완전 처리를 보장한다는 주장은 아니다.

## 검증 수준과 실제 결과

고정4418파일 SHA의 관련 **14전체파일468수집/468실행/468통과(신규40)**다. 실패/오류/skip0·기존 경고2·JUnit902.500초이며 literal collection/JUnit 목록이 같다. 시험 전후 소스가 같고 새/tmp PG teardown 뒤 pidfile0이다. lint/format/type7모듈/diff/design·기존 제품의 허용10메서드 밖 AST·기존 시험 본문(명시 TEST port 추가2곳 제외)·SQL64/lock·원본11/동결45를 확인했다. [비공개 감사](../evidence/native-parent-fd-publication-2026-10-29.json)의76참조를 보존한다. 전체 프로젝트 회귀는 실행하지 않았다.

신규40은 실제 자기 CPU/cgroup2/SCM·32경쟁·ACK 유실·정리·중단14, 부모 수신/S1/SELF·검증 실패/timeout/EOF/retire13, allocate 호출 순서3, 기존 claim result 뒤 retire2, writer가 살아 있는 실제 signed SQLite prefix의 read-only/거절7, 공식 manager의 pre-ACK pin/close 거절1이다. 부모 native 양성의 UID0/SELF/GPU snapshot/head/privileged handle은 **TEST projection**이다. 실제 CPU sender SIGKILL 뒤 원래 FD 보존은 generic retained pair 시험이고, 실제 공식 자식은 unprivileged native preflight에서 종료된다. 둘을 합쳐 실제 GPU native 자식 전체 소실·물리/정산 수용이라고 하지 않는다.

예비12 setup error는 개발 호스트 프로세스가 root cgroup에 있을 것이라고 시험이 잘못 가정한 탓이다. 실제 원래 프로세스의 cgroup 경로를 열도록 시험만 고쳤다. 중단 누수 baseline2실패는 제품 보정 근거다. 이후 통합156 중154통과/2실패는 publication과 runtime을 이미 가짜 처리하던 기존 orchestration 시험이 새 publisher의 실제 peer 인증까지 호출한 연결 문제였다. 그2곳에 새 publisher TEST port만 명시했고 제품 인증은 완화하지 않았다. 보정 집중3통과와 예비24/12통과 등은 최종468에 더하지 않는다.

## 공급·잔여와 다음 개발/시험

개발 package payload는 **910파일 / 1f7b7bcf6bd60fa08b2d63f9a3039a0fb27989839d4fca8e0604dfa010f9579a**다. 새 module1과 기존6모듈을 보완했다. 새 wheel/캡슐/실제 host·중앙 공급0이다. 실제 ARM b0b5/중앙317은 이전 수용 이력이며 이번 재조회·cluster/GPU/서비스/source/Unknown/Credit 변경·직접DB/35DB 접근0이다. 직전 서비스 상태 재확인을 새 GPU 수용으로 승격하지 않는다.

다음은 **보존한 원래 FD를 기존 Owned 정리·원래 source/committed raw 복구에 연결**하고, 미발행 실패/정리와 최초 생성의 조건을 분리해 권한·경쟁·응답 유실·전체 자식 종료·재시작을 검증하는 것이다. 물리 fact를 만들 권한이나 원래 Close가 없다면 새 owner/source로 만들지 않는다. 부모/호스트 전체 소실과 막힌 native IO의 독립 복구·적격 실제 allocation/end/fence는 여전히 별도 필수다. 같은 실행 P1 source/S1/Raw/archive/headACK/current·비영GPU/LWS/지원 다중노드 정산→동일P2/P3·고정RC/최종 전수가 남으며 첫 배포판 미완료다. 완료 공급/진단·Rancher 이동을 반복하지 않는다.
