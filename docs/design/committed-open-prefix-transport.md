# Close 없는 확정 원문의 명시적 prefix 운반

후속 [공식 원래 parent 복구 연결](original-parent-prefix-route.md)에서 같은 installer port/frame/driver/manager/custodian까지 명시 mode를 전달한다. 기본 Close-only와 원래 FD/S1/current/양성 producer 종료 검사는 유지하며, 이는 전체 frame 소실 후의 새 owner/FD 채택이 아니다. [검증](../evidence/original-parent-prefix-route-2026-10-29.json).

기준 `d4853d74` / v0.829 후속 / schema064. [검증](../evidence/committed-open-prefix-transport-2026-10-29.json). outbox에 아직 복사하지 못한 native Open/관측 원문을 **기존 읽기 전용 raw 복구기**에서 운반한다. 기본 Close-only 계약과 release fact 복구는 유지한다. 새 guardian·source/epoch/session·관측·권위·회계기·SQL은 없다.

## 계약과 필요한 분리

기존 `RuntimeAllocationRawRecovery`는 committed Close 복구용이므로 Open만 있으면 거절한다. 이 기본 동작을 완화하지 않았다. 하지만 원래 Open/관측 자체가 이미 native journal에 확정돼 있고 producer가 source 복사 전에 사라진 경우, **그 원문의 운반**이 새 Close/물리 반환을 필요로 하지는 않는다. 별도 복구기 대신 기존 생성자에 strict bool `committed_prefix_only=True`와 공식 CLI의 명시적 `--committed-prefix`를 연결했다. 미구현 keyword의2실패를 먼저 보존했다.

```sh
python -m gpu_platform_agent.runtime_allocation_recovery --input ORIGINAL_PRIVATE_INPUT --committed-prefix
python -m gpu_platform_agent.runtime_allocation_recovery --input ORIGINAL_PRIVATE_INPUT --committed-prefix --flush
```

기존 installation이 보존한 동일 private input을 사용한다. JSON profile/필드는 그대로이며 raw·새 path·callback·종료 boolean을 추가하지 않는다. 첫 호출은 HTTP 없이 local copy만, `--flush`는 같은 원래 source/중앙 relay로 전송한다. flag 없는 기존 호출은 여전히 Close가 없으면 source open/write와 RPC 전에 거절한다.

명시 모드는 원래 `GPUAllocationOpen`이 반드시 있어야 한다. 빈 history나 source row만으로 Open을 대체하지 않는다. 기존 `raw.projected`로 검증한 확정 Open/관측 prefix만 같은 outbox로 복사하며, 원래 Close가 있으면 그 정확한 원문도 포함한다. 일반 관측은 원래 AllocationSnapshot commit을 계속 요구한다. 현재 시각·owner 부재·deadline·ACK로 missing 원문/Close를 만들지 않는다.

Close 없는 결과는 `committed_prefix_raw_recovered=true`, **`committed_close_raw_recovered=false`**다. 원래 Close가 실제로 있으면 후자는 true다. 기본 Close-only 출력에는 새 prefix 필드를 추가하지 않았다. execution/accounting/release·allocation/physical/settlement 권위는 계속 false다.

## 보존한 읽기·현재성·권위 경계

공통 read-only journal과 고정 RPC guard의 AST는 기준과 같다. 원래 bootstrap SHA/공개 키·directory/database/lock pin·private owner/mode/link·닫힌 source policy·schema/불변 trigger·bounded signed sequence/hash chain을 검증한다. 기존 writer.lock을 새로 만들지 않고 exclusive nonblocking flock으로 보유한다. 살아 있는 writer와 경쟁 복구는 거절하며 fork는 기존 PID 검사로 거절한다. `-journal/-wal/-shm`은 여전히 불확실 상태로 거절하고 rollback/repair/adoption하지 않는다. native private key·runtime·새 creator/FD는 사용하지 않는다.

원래 source registration/key/token·transport 정책·정확한 prefix/envelope를 고정 RPC 전후 재검사한다. 모드도 생성 시 정책과 같아야 하며 RPC 도중 변경되면 후속 POST/ACK를 거절한다. 기존 lookup-before-retry/head/receipt/ACK/quarantine·중앙 current 검사를 재사용한다. source 등록 철회를 우회하거나 새 source로 과거 누락을 소급 증명하지 않는다.

writer lock 획득은 원문 읽기의 직렬화일 뿐 **workload 종료·전체 FD 소실·GPU 물리 반환/fence 증거가 아니다.** 이 모드는 runtime 재실행·native grant·원래 FD 재구성·Unknown/Credit/slot 해제를 하지 않는다. 기존 중앙 현재 권한·CAS·불변 이력·원자 회계/감사도 변경하지 않았다. 없는 Close/end/fact가 필요한 후속 심사는 계속 미충족으로 남는다.

## 실행한 시험과 한계

최종 같은 **4442파일 SHA**의 관련 **7전체파일329수집/329실행/329통과(신규35)**다. 중복 없는154+175·실패/오류/skip0·경고4·JUnit 합1041.095초이며 병렬 wall time이 아니다. collection/JUnit을 정확히 대조하고 각 새/tmp PostgreSQL teardown 후 pidfile0을 확인했다. 전체 프로젝트 수집/회귀·실제 GPU 시험은0이다.

신규35개는 Open/관측 prefix·기본 모드 거절·원래 Close의 기본/명시 출력·잘못된 모드의 IO 전 거절·빈 history/살아 있는 writer·sidecar/DB inode/bootstrap/token 변경·32경쟁·source commit 전후 응답 유실/새 복구·각5RPC의 모드 변경 뒤 ACK 금지를 검증했다. 기존 TEST 함수/fixture는 이번 변경0이다.

실제 자기 CPU 자식이 원래 writer flock을 소유한 동안 거절→자기 pidfd SIGKILL→native private key 없이 새 공식 CLI→고정 CA/hostname/connect-address 로컬 TLS→실제 API 로직/TestClient·새PG 수락 뒤 socket 응답 유실→새 CLI의 원래 receipt 조회/ACK·중복 POST0→현재 source 철회 거절을 수용했다. 원래 native DB bytes와 복사된 source 원문/envelope는 같고 ledger/usage_intervals는 **행 수 불변만** 확인했다. 자식은 저장소 lock writer이며 GPU producer/전체 host 강제 종료 시험이 아니다. privileged/native/GPU/end 양성은 TEST다. 전체 Credit/DB 내용 불변·실제 GPU/end/fence·비영 정산 수용으로 확대하지 않는다.

초기2실패·예비80/35통과의117실행은 최종329에 가산하지 않았다. 감사56참조와 lint/format2/type1·diff/design을 보존했다. SQL001..064/uv.lock·원본11/동결45는 같다. 공간 확보는 사용자가 없는 완료 과거 TEST ELF8개/합122,469,400bytes만 fuser·해시/bytes/uid/gid/mode 대조 후 보존 볼륨으로 이동했다. 원문/SQLite/socket/현재 fixture 이동·자료 삭제0이며 실행 inode 권위 보존으로 주장하지 않는다.

## 공급과 다음 필수 개발·시험

개발 payload **911 / b9dd995a93aa9fbe9ad065eca62015af670fbc4159d4e777763b087a053fde6b**·기존 agent1모듈 변경·미공급이다. 실제 ARM b0b5/중앙317은 이전 이력·이번 실제 실행 cluster/node/GPU/서비스/기존pilot DB/source/Unknown/Credit 조회·변경과 보존35DB 접근은0이다.

확정된 clean Open prefix의 운반을 다시 구현하지 않는다. 미완료 native transaction/원래 FD와 전체 생산자 소실의 독립 보존·제어·막힌 native IO/host 복구, 적격 실제 allocation/end/fence가 남는다. 이어 같은 실행 P1 source/S1/Raw/archive/headACK 유실·재전송/재시작/current·기존 중앙 비영 GPU/LWS/지원 다중노드 정산→동일 설치P2 공식 사용자 여정→P3 배포·장애·복구/고정RC·최종 전수를 완결한다. 필요한 후보 공급에는 미공급 cohort를 함께 고정한다. 완료 중지/같은 설치·Rancher 이동이나 선택 기능을 반복하지 않으며 **첫 배포판 미완료**다.
