# 관측 prefix 현재성 읽기 중 동시 격리의 재확인

2026-10-24 · v0.829 후속 / schema064 · 기준 `96cc116e28c0d7a23578967126d6778f4435ed2a`.
[검증](../evidence/observation-prefix-current-quarantine-2026-10-24.json) · [최신 상태](status.md).

## 재현한 결함과 기존 경로 보정

`ObservationOutbox.synchronized_prefix_current()`는 최초 로컬 읽기 뒤 잠금을 풀고 중앙 session→receipt→session을 조회한다. 그 사이 다른 relay가 동일 outbox의 quarantine을 내구 저장해도 마지막 `validate()`는 원문/ACK만 검사하고 격리를 다시 읽지 않았다. 따라서 해당 공유 함수만 호출하면 격리된 저장소를 current=true로 반환할 수 있었다. 실제 별도 thread 연결/새 writer process와 로컬 API/새 PostgreSQL로 네 중앙 응답 경계에서 **8건 모두 수정 전 거절 누락**을 재현했다. 별도 2건은 마지막 원문 검사가 읽기 트랜잭션 밖이라는 것을 확인했다. 이는 실제 pilot에서 GPU 실행이 허용된 사고를 재현한 주장이 아니다. 기존 공식 publisher 상위 wrapper의 추가 격리 재검사는 이미 존재하며 제거하지 않았다.

제품1모듈에서 초기 격리 검사를 최초 snapshot 안으로 옮기고, 중앙 I/O 뒤 **새 읽기 트랜잭션 안에서 quarantine→원문/ACK 검증→tail**을 함께 확인한다. 격리되었으면 기존 `OutboxQuarantined`로 거절하고 예외/정상 모두 rollback으로 읽기 snapshot을 해제한다. 정상적인 미전송 일반 callback은 이미 발행된 Synchronize prefix를 무효화하지 않는다. 기존 Gap/central current source·epoch/head/ACK·서명 검사, keyless reopen·archive/보존·CAS·상위 wrapper는 유지한다.

원격 I/O 동안 SQLite lock을 보유하지 않으며 새 상태·schema·source·회계기·권한은 없다. 이 판정은 마지막 로컬 snapshot의 관측이지 반환 뒤까지의 지속 currentness/fence 보장이 아니다. 이후 실제 효과의 현재 권한 재검사와 중앙 CAS를 대체하지 않는다. 격리·원문·ACK를 지우거나 수정하고 성공을 만드는 경로도 없다.

## 실행한 시험과 보존

고정 소스 4232파일 SHA의 **10전체파일 고유238종 모두 최종 통과**다. 첫 관련 실행은238수집/232call 실행/231통과/1실패/6setup오류·exit1이었다. 제품/시험 변경 없이 실패·미실행7종만 다시 수집/실행/통과·exit0으로 검증했다. 실제 합계는245수집/239call 실행/238통과/1실패/6setup오류이며, 중복 통과 합산이나 단일 all-pass 명령으로 표시하지 않는다. 최종 수용한 고유238종의 setup/call/teardown은714phase다. 신규12는 thread/process×중앙응답4지점의 격리8, 정상/일반 callback2, 초기/최종 snapshot 읽기 실패2다. 두 실패 경로 모두 트랜잭션 해제·원문 불변·keyless 재개를 확인했다. 동시 writer는 실제 새 process 4개와 별도 SQLite 연결4개이며, 거절 후 keyless reopen 자체는 같은 시험 process의 새 연결이다. 새 signer/source/센서/holder를 생성·복구하지 않는다.

기존 NRI identity/준비 prefix·outbox/동시 ACK·공식 publisher/link·serving 준비 barrier·GSP 원문 intake·relay SIGKILL/TLS/새 CLI 복구·CLI existing-only 거절을 함께 회귀했다. 원래 Raw/envelope/ACK/archive witness와 로컬 API의 ledger/hold/reservation/usage 불변을 확인했다. 실제 kernel/NRI/GPU/source 신원 양성은 TEST이고, 실제 실행은 로컬 SQLite/process/API TestClient/새 `/tmp` PostgreSQL 및 일부 loopback TEST TLS다. 실제 GPU 정산이나 pilot source 수용으로 승격하지 않는다. 전체 프로젝트 수집/전수 실행은0이며 이전511/168을 합산하지 않았다.

초기 샌드박스 실행은 PostgreSQL 기동 실패로10 setup 오류/제품 assertion 실행0이었다. 종료 확인 뒤 새 전용 `/tmp` 경로의 native 실행에서 red10실패(거절 누락8·snapshot 검사2)를 확인했다. 이 두 실행은 최종 통과 수에 넣지 않았다. 수정 후 첫 관련 실행기의 child umask077이 기존 공개 등록 파일/rootfs 모드 가정과 충돌해1실패/6setup오류가 났다. 실제 rootfs/권한 guard는 완화하지 않고, private 상위/tmp0700은 유지하면서 시험 자식만 기존 기본값022로 맞춰 그7종만 재검증했다. 원래 terminal/실패를 보존하고 소스는 바꾸지 않았다. 신규12를 포함한 고유238종의 수용은 같은 제품/시험 SHA이며 실행 중 변화0, 두 관련 실행의 fixture pidfile 잔여0이다. 정적 Ruff/format2파일·mypy1모듈·diff 검사를 통과했다. SQL001..064/uv.lock/원본11/동결45·역사 Raw/Gap·보존35DB는 변경/접촉하지 않았다.

감사 `/tmp/gp-prefix-current.TkyvtbIz/audit-result.json` SHA256 `1d77c1d615014436c4c96e03412462a47230aafd3b781676a06f659d95d98f9b`는 원래 collection/phase/JUnit/process/terminal·전후 전체 source와 초기 실패/현재 조회의 43참조를 결속한다. `/tmp` 증거는 영구 외부 백업/RPO 수용이 아니다.

## 실제 환경 조회와 미배포 경계

현재 주체·cluster UID와 workstation1/spark-6bd6 두 노드 UID/boot/Ready/스케줄링/GPU capacity를 **메타데이터만** 새로 조회했다. 두 노드는 Ready·uncordoned·capacity1이고 이전 UID/boot와 일치다. config/current metadata5명령exit0이며 host exec/BPF/arm/표본/GPU 호출·source/key·DB/Unknown/Credit·클러스터 변경0이다. 샌드박스의 최초 네트워크 조회 실패를 성공으로 표시하지 않으며 허용된 읽기 범위의 외부 재조회 결과와 구분한다. capacity/Ready는 실제 GPU 실행·독립 driver/end/fence 지원의 근거가 아니다.

이번 제품 보정은 개발 소스에만 있다. 직전 Spark prefix3d7913d9/중앙9b591ea4는 이번 후속 보정을 포함한 설치 증거가 아니며 새 wheel/capsule/중앙 image 빌드·설치·CAS·62 재장착을 하지 않았다. 배포한 것으로 표시하지 않는다.

## 다음 개발·시험과 필수 미완료

**P1-O3/R2:** 보정된 source-local currentness를 실제 실행측 공급물에 결속하되 완료한 비활성 설치/62만 반복하지 않는다. 현재 실제 user/source/epoch/holder 창의 S1/Raw COMMIT/archive/headACK·유실/재전송/키 없는 재시작/current를 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 연결해야 한다. 새 장착/arm·관측 효과는 기존 승인과 변경분을 대조하며, 단회 unarmed62 승인을 arm/sample 승인으로 확대하지 않는다. 독립 backend 자격 없이 새 LWS/Unknown을 늘리거나 옛 Gap을 소급 증명하지 않는다.

현재 제품의 `runtime_gpu_allocation._preclose_driver_witness()`는 명시 RM 진단 profile(`driver.is_rm`)에서 witness를 만들지 않고 `(driver, None)`을 반환한다. `OriginalGPUPhysicalReleaseFactIssuer._native()`는 별도로 원래 Close 안의 적격 preclose witness를 필수 검증한다. 따라서 context62를 arm하거나 S1 전달만 성공시켜도 현 RM profile의 물리 반환 경로가 열리는 것은 아니다. 이 코드 경계를 먼저 독립 backend 적격성 작업과 연결해야 하며, 실패한 Spark ALL 조회/위험했던 reset이나 비활성 장착을 단순 반복하지 않는다. 이번에 새로운 NVML/driver/reset 시험을 실행하지 않았다.

이후 기존 중앙 usage/release·원장·Credit의 같은 사용자 비영 GPU 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치 P2 공식 API/CLI/worker 여정/복구→P3 지원 범위·동시/in-flight·민감 공동 복구/RPO-RTO·최종 안정 source 전수/RC가 필수다. API404/Pod 종료/누락/합성 fixture·NRI 서명·ACK를 물리 반환/fence로 바꾸거나 Unknown 예약/Credit/slot을 timeout·SQL·새 tenant로 해제하지 않는다. **첫 배포판 미완료**다.
