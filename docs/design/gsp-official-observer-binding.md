# 공식 GSP observer 설정과 원래 S1 결속

2026-10-19 KST·개발 v0.743·DB schema062 유지. [원래 actor](gsp-original-actor-install.md)·[원문 복구](gsp-original-raw-recovery.md)의 P1-O3/R2 연결이다. 실제 새 설치물·ARM verifier/문맥·사용자GPU·독립 allocation/end/fence/정산 수용을 로컬 시험으로 대신하지 않는다.

## 닫힌 공식 설정

공식 complete/pending/independent/bound 선언에 선택 `gsp_observer`를 연결했다. 이 필드는 기존 `gsp_origin_observation=runtime-original-gsp-allocation-origin/v1`과 `target_driver_observation`이 있을 때만 허용된다. 기본값 부재와 기존 한 profile은 유지하며 None/False/provider/주소/FD·inline key/token·새 epoch 입력은 받지 않는다.

설정은 원문 recovery와 **같은** 기존 observer descriptor다. `directory`, `registration_file`, `registration_sha256`, `key_file`, `transport`만 받고, transport는 기존 `server/token_file`·HTTPS의 `ca_file/ca_sha256`·필요한 loopback `connect_address`만 허용한다. 공통 validator는 값만 검증/분리하며 파일·네트워크·키/등록 생성 IO가 없다. 전체 공식 선언 hash·member/현재 권한·네이티브 경계 검사는 그대로다.

## 원래 Open → 결속 → 설치 → 내구 복사

공식 `prepare_native`는 기존 bootstrap SHA를 전달한다. 같은 원래 driver capture/Open 후, native Create 전에 `OriginalGSPObserverRelay` 객체를 capture에 pin한다. 원래 signed bootstrap/public key/target/custody와 기존 observer 등록·scope/Pod·별도 공개 키·private 파일을 검증한 뒤 기존 S1의 `GSPRelayBound`를 CAS append한다. 키/등록/token/CA 경로가 native key 경로와 같으면 자격을 읽기 전에 거절한다. 새 source/key/epoch/journal/table/회계기는 없다.

그 뒤 같은 actor에서 기존 Begin/설치/Ready/arm을 수행한다. Begin/Ready를 기존 outbox에 로컬 복사·보존하고 자격/원래 inode를 재검사한 뒤에만 native Create 경로로 돌아간다. 재요청은 같은 diagnostic/relay 객체와 결속을 확인하고 같은 prefix를 복사할 뿐, 새 actor/source/epoch로 바꾸지 않는다. 미확정 초기 결속/설치 객체를 남기며 자동 재부착·실행 재시도·Unknown/claim/Credit 해제를 하지 않는다. 원래 metadata bind의 정확 retry와 새 native 실행은 다르다.

원래 `retain_gsp_origin`은 같은 센서의 커밋된 Raw를 기존 outbox에 복사한다. outbox 오류가 나도 S1 Raw는 남으며 같은 원문 retry/기존 recovery를 사용하고 센서를 재독하지 않는다. `relay_gsp_origin(flush=False)`는 커밋 원문만 복사하는 typed port다. `flush=True`일 때만 기존 authenticated head/receipt lookup-before-retry/ACK/archive 경로를 사용한다. sampler/provider/새 목적지를 호출자가 고를 수 없다.

## worker·정리·네트워크 분리

SQLite 연결은 호출 worker에서 기존 DB로 열고 같은 worker에서 닫는다. 다른 worker에 연결을 넘기거나 SQLite thread 검사를 낮추지 않는다. 원래 creator metadata lock으로 S1/policy·local copy를 직렬화하고 native bootstrap·현재 등록/key/token/outbox inode를 전후 재검사한다. metadata restart는 같은 actor·relay·S1을 유지한다.

원문 복사는 네트워크 도달을 요구하지 않는다. 명시적 flush의 HTTP는 creator/authority metadata lock을 놓고 수행한다. 기존 server 현재 credential/registration 심사와 archive 프로토콜을 재사용한다. 로컬 파일 검증을 중앙 source 현재성이나 native 키의 독립 인증으로 표시하지 않는다.

terminal close는 GSP 원래 observing FD·기존 traces/pins/actor 정리를 먼저 끝내고 End/Cleanup prefix를 로컬 복사한다. outbox/자격 장애가 FD 정리를 막거나 numeric FD 재시도를 유발하지 않는다. 이 복사/ACK/cleanup은 GPU 물리 반환·fence·정산 권위가 아니다. 별도 원장/타이머나 데이터/키 자동 삭제도 없다.

## 검증과 잔여

실행한 최종 수와 원문 참조는 [최신 status](status.md)·검증 자료를 따른다. 원래 signed S1/SQLite/키·실제 caller/FD thread·fork/CLI·새 `/tmp` PostgreSQL API/원자 커밋/archive를 쓰되 kernel/cgroup/BPF/driver는 TEST다. urllib→ASGI TEST 어댑터에서 ACK 유실을 주입하며 실제 pilot TLS나 실제 ARM 레지스터/GPU 수용으로 표시하지 않는다. 기존 비영 Credit/원장/예약 불변·source 철회와 network metadata-lock 분리를 검증한다.

[봉인 검증](../evidence/gsp-official-observer-binding-2026-10-19.json): 최종 **15파일429수집/실행/통과·신규23 포함·실패/오류/skip0·warning31·21명령 actual exit0**이다. 전체 **700파일22356은 수집만·최신 전수 실행0**이다. raw81/JUnit/source1747·이전1738불변/7보정/신규2·보존45/원본11과 원래 capture class/기본 close AST·recovery descriptor79조건을 audit d189c2 exit0으로 대조했다. stage18/smoke10·이전491은 가산0이며 초기 optional 타입3오류는 최종 전에 보정했다.

현재 실제 환경은 namespace/node/helper의 제한 metadata·exec SSAR4명령만 새로 읽었다. 같은 UID/boot/helper Running/restart2·exec yes이나 loaded module·실제 capability/ARM/GPU 권위의 증명이 아니다. 원문은 별도 `current-environment.json`이며 실제 exec/host/hook/GPU/DB35/제품 source/Unknown/정산 접근은 없다.

실제 cluster/host/새 hook/GPU/DB35·제품 source/Unknown/정산을 변경하지 않는다. SQL001..062/uv.lock·원본11·보존45·과거 실패 원문과 oldGap을 보존한다. 이미 완료한 V6/추가4hook·OS·과거 전수는 반복하지 않는다.

다음은 고정 새 코드의 실제 ARM verifier/full pt_regs/x19/LR·CPU/worker/link/miss/FD와 기존 source 전달 적격화, 현재 driver ALL/독립 전체 inventory 조건의 확인이다. 실제 직전 module/helper/boot/workload·권한 및 OS-copy/cgroup/112byte/control RUN의 추가 영향을 기존 승인 범위에 대조한다. 이어 같은 사용자GPU/LWS·독립 whole allocation/end/fence/host FD-VMA·기존 중앙 **비영** 정산/지원 다중노드→동일 설치P2→고정P3/RC·안정 source 전수/새 payload/같은 설치 수용이다. 첫 배포판은 미완료다.
