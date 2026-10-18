# GSP 원래 S1 원문의 owner-loss 복구

2026-10-19 KST·개발 v0.742·DB schema062 유지. P1-O3/R2의 로컬 구현 증분이다. [기존 relay](gsp-observation-relay.md)·[원래 actor](gsp-original-actor-install.md)·기존 allocation/release/capture의 읽기 전용 recovery를 재사용한다. 실제 ARM/GPU·독립 물리 반환·중앙 정산 수용을 주장하지 않는다.

## prospective 결속과 복구 범위

owner가 살아 있고 원래 Open/driver Ready가 있으며 native Create/Start·관측 Read 이전인 때 `OriginalGSPObservationPublisher.bind(destination, expected_head=...)`로 기존 S1에 `GSPRelayBound` 하나를 CAS append한다. 고정 profile은 `runtime-original-gsp-relay-binding/v1`이다. 동일 retry는 원래 record를 돌려주고, 다른 source/epoch/목적지·소비 후 사후 결속·중복 event는 거절한다. 새 journal/table/source/key/회계기를 만들지 않는다.

결속은 원래 scope/Open/Ready hash·Pod UID·기존 observer 등록 전체·기존 private outbox directory/database inode·server/CA hash다. scope와 Pod allowlist를 대조하고 observer 공개 키와 native 공개 키를 구별한다. token/private key/CA 원문은 기록하지 않는다. outbox의 크기/mtime은 정상 append로 바뀌므로 고정하지 않으며 원래 directory/database 신원을 고정한다. 이 결속은 **전달 정책**이지 native 키 독립 인증·현재 GPU 권한·실행/정산 허가가 아니다. 모든 물리·회계 관련 flag는 정확히 false다.

원래 owner가 사라진 뒤 `RuntimeGSPRawRecovery`는 기존 signed bootstrap/public key와 S1 전체 서명·순서·원래 결속을 먼저 확인한다. 기존 `writer.lock`을 생성 없이 EX/NB로 잡고 native SQLite를 `mode=ro/query_only/trusted_schema=OFF`로 읽으며 기존 두 table/불변 trigger·private inode·크기·전후 identity를 확인한다. lock 취득은 협력 writer 배제일 뿐 owner 사망·physical fence 증명이 아니다. hot journal/WAL/SHM은 보존·거절하고 SQL 복구/삭제하지 않는다.

이는 원래 저장 파일/inode가 보존된 owner-loss 복구다. 다른 디스크/새 inode로의 저장소 복원이나 P3 재해 복구 수용을 대신하지 않으며, 새 저장 파일을 원래 custody로 자동 채택하지 않는다.

결속과 다른 source/epoch/outbox/server/CA는 **자격 파일 읽기 전** 거절한다. 원래 observer 키만 기존 파일에서 읽고 native private key/런타임/센서를 재구성하지 않는다. `ObservationOutbox.existing_writer`는 기존 exact schema/source/outbox를 검증한 뒤 원래 observer signer만 사용하며 신규 파일/등록/키 생성이나 schema repair를 하지 않는다. 기존 `existing_only=True` 생성자는 계속 keyless다.

observer 키뿐 아니라 등록·token·CA의 입력 경로도 native key 경로와 같으면 자격 읽기 전에 거절한다. symlink/hardlink·파일 소유권/권한에 대한 기존 private-file 검사는 그대로다. 이 경계는 검토에서 보강했으며 실행하지 않은 red를 실행한 실패로 표시하지 않는다.

복구는 커밋된 Begin/Ready/소비 Read/Raw/End/Cleanup prefix만 같은 capture epoch와 기존 envelope에 복사한다. Read intent만 남았다면 Raw/End를 추측하거나 센서를 재독하지 않는다. 누락된 과거 결속을 복구자가 새로 채우지 않는다. 결속 없는 이전 내부 publisher의 all-false 진단 전달은 호환 유지하지만 이 owner-loss 복구 수용으로 승격하지 않는다.

## 실패·재시작·기존 head/ACK

파일/키/token/원래 등록·고정 remote를 복사 전후와 각 append 전에 재검사한다. native 파일은 전체 읽기 전후 신원이 같아야 한다. local COMMIT 응답 유실은 기존 prefix를 그대로 대조·연장하며 이미 있는 envelope를 다시 서명/변경하지 않는다. 원래 PID/TID를 inherited mutex/SQLite 전에 확인해 fork·다른 thread 사용을 거절한다. 서로 다른 recovery의 lock 경쟁도 즉시 거절하며 새 native owner/epoch로 우회하지 않는다.

`flush()`는 기존 `ObservationOutbox.flush(..., verify_archives=True)`만 호출한다. 기존 source 현재 권한·session head/receipt lookup-before-retry·ACK/rollback quarantine·archive 회독을 재사용한다. Hot descriptor를 ArchiveVerified로 오인하지 않고 source 철회 후 재전송을 통과시키지 않는다. source token/원문 오류는 닫힌 오류명만 내보낸다. 중앙 usage/release/원장/Credit 경로는 변경하지 않는다.

`retained`는 해당 S1의 커밋된 진단 prefix 개수다. `delivered`는 이번에 새로 **로컬 ACK한 수**이며 POST 수가 아니다. 이전 서버 COMMIT의 응답을 잃었다면 GET으로 찾은 원래 receipt도 새 로컬 ACK에 포함된다. 중복 POST 여부는 별도 확인한다.

CLI는 `python -m gpu_platform_agent.runtime_gsp_recovery --input /absolute/private-config`이며 전송까지 요청할 때만 `--flush`를 붙인다. 입력은 `profile`, 원래 `directory/bootstrap_sha256`, `observer`뿐이다. observer는 기존 `directory/registration_file/registration_sha256/key_file/transport`이며 transport는 `server/token_file`, HTTPS의 `ca_file/ca_sha256`, 필요한 loopback `connect_address`만 받는다. 평문 HTTP는 로컬 loopback만, HTTPS는 원래 CA pin이 필수다. inline secret/provider/함수/FD/새 epoch 입력은 없다. 출력은 hash·개수·false 권위 요약이며 원문/키/token은 없다.

## 검증·잔여

실행한 검증 수와 원문 참조는 [최신 status](status.md) 및 별도 evidence를 따른다. kernel/cgroup/BPF/센서는 TEST 입력이며 실제 로컬 crypto·SQLite·프로세스/lock·새 `/tmp` PostgreSQL/API·archive로 실패·경쟁·재시작을 확인한다. 보존35DB·실제 cluster/host/hook/GPU·제품 source/Unknown/정산은 건드리지 않는다. SQL001..062·uv.lock·원본11·보존45와 과거 실패를 보존한다.

[봉인 검증](../evidence/gsp-original-raw-recovery-2026-10-19.json)의 최종 고유 **15파일491통과·신규83 포함·실패/오류/skip0·warning31**다. 전체 **699파일22333은 수집만·최신 전수 실행0**이다. audit771dc9 exit0은 raw106/JUnit/source1745·보존45/원본11과 공통 reader AST·기존 signed S1 34개 replay를 대조했다. 초기 예외형 TEST 실패 뒤 다른14파일 입력 불변을 확인하고 새 recovery 모듈·TEST만 보정/재검증했으며, 최종 선택21명령이 actual exit0이다. 초기 실패/중단·이전/중간 통과는 별도 보존·가산0이다.

전송 IO는 TEST urllib→ASGI 어댑터에서 COMMIT 응답 유실을 주입했다. API handler·원자 DB 커밋·archive 원문 회독은 실제 로컬이며, 실제 pilot 네트워크/TLS 수용이나 실제 GPU 결과가 아니다.

prospective binder와 CLI의 로컬 완성은 공식 설치물의 observer 설정 연결이나 실제 ARM/verifier/full pt_regs/x19/LR·CPU/worker/link/miss/FD 적격화 완료가 아니다. 다음은 같은 고정 코드의 공식 원래 observer 결속·새 payload/실제 ARM 및 기존 source 전달 수용이다. 실제 직전 현재 module/helper/boot/workload·권한과 OS-copy/cgroup/112byte/control RUN 추가 영향을 승인 범위에 대조한다. 이미 완료한 V6 전달/추가4hook·OS·과거 전수는 반복하지 않는다.

이어 같은 사용자GPU/LWS·독립 whole allocation/end/fence/host FD-VMA·기존 중앙 **비영** 정산·지원 다중노드→동일 설치 P2 offline/TLS/분리 DB/migrate→owner bootstrap→check/API·CLI·worker/복구→고정 P3 장애/upgrade/backup·restore/RPO·RTO/runbook/RC다. 안정 source 전체 회귀·같은 설치 수용이 남고 첫 배포판은 미완료다.
