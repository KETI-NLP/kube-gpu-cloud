# native journal 복구의 기존 store 보존

기준 `1dfba07b` / v0.829 후속 / schema064. [검증](../evidence/native-journal-existing-store-2026-10-29.json). P1-O3/R2의 원래 생산자 소실·독립 복구 경로에서 사용하는 **기존 공통 SignedDispatchJournal**을 보정했다. 새 복구 store/guardian·source·권위·회계기·SQL은 없다. 첫 배포판은 미완료다.

## 실제 재현과 원인

기존 `create=False`도 `writer.lock`을 O_CREAT로 열었다. 원래 writer가 잠금을 가진 상태에서 그 경로가 사라지면 새 lock inode를 만들고 두 번째 writer를 열 수 있었다. 또 private_read 검사 뒤 DB가 사라지면 기본 sqlite3.connect가 대체 파일을 만들었다. 이미 열린 writer의 directory/lock/DB 경로가 교체돼도 연결 안의 옛 이력을 계속 읽을 수 있었다.

새 `/tmp`의 실제 SQLite/flock·CPU native fixture에서 **누락 lock 생성, 검사 뒤 DB 생성, live lock 교체 허용, live DB 교체 허용, 원래 lock 소실 뒤 두 번째 writer 허용의 5실패**를 재현했다. 기존 empty DB 거절·bytes 보존1개는 이미 통과했고 이를 제품 결함으로 세지 않는다. 이 결과는 기존 실제 클러스터에서 파일이 교체됐다는 증거가 아니며 과거 health 내부 예외 원인을 소급 확정하지 않는다.

## 생성과 기존 복구의 분리

- 새 생성만 새 directory와 O_CREAT/O_EXCL lock·DB, 기존 DDL을 사용한다. 기존 복구는 **있는 lock만** 열고 SQLite `mode=rw` URI로 연결해 누락 파일을 만들지 않는다. URI metacharacter도 인코딩한다.
- directory·lock·DB의 원래 device/inode/uid/gid/mode를 유지하고 regular/private·lock/DB nlink1을 확인한다. 검사/연결 앞뒤, 전체 서명 replay 앞뒤, append의 transaction 진입·commit 전후에서 같은 경로와 열린 lock을 대조한다. DB 크기/시간의 정상 append 변화는 inode 교체로 취급하지 않는다.
- 기존 복구는 writable 설정 전에 원래 signed scope/전체 이력을 검증하고 DELETE mode를 조회·확인할 뿐 WAL 등을 변환하지 않는다. `trusted_schema=OFF`와 기존 synchronous=EXTRA를 사용한다. 기존 record/wire·서명·replay·SQL schema는 그대로다.
- commit 뒤 경로 소실도 불확실한 응답으로 거절한다. 이미 commit한 원문은 원래 store에 남고 commit 전 실패만 기존 rollback을 수행한다. 새 경로로 복사/수리·이력 초기화·자동 native 재실행을 하지 않는다.
- 생성자 중단은 자기 connection/lock을 정리한다. connection.close 오류 뒤에도 lock을 닫고 원래 실패/중단 객체를 보존한다.

이는 private한 협력 writer 아래 원래 store 연속성을 검사하는 경계다. 검사 직후 파일을 바꾸는 악의적인 filesystem owner에 대한 원자 방어, 독립 host/FD custody 또는 물리 fence가 아니다. 새 생성자에 제출된 사본을 영구적인 원래 kernel FD로 인증하는 기능도 아니다. 기존 상위 bootstrap/S1·Root/current/lease·중앙 회계 검사는 별도로 유지한다.

## SQLite 재시작과 원문 권위의 구분

실제 자기 **저장소 writer CPU 자식**이 원래 store에 미완료·spilled SQLite transaction을 유지하는 동안 두 번째 writer는 거절된다. 원래 pidfd로 SIGKILL·wait한 뒤 기존 native writer가 다시 열어 SQLite의 기존 rollback 동작으로 미완료 TEST 행을 버리고, 동일한 확정 signed bundle과 native 호출1회를 유지한다. 원래 Known 재생은 새 호출을 하지 않는다.

이 시험은 새 hot-journal 복구 기능이 아니다. `RuntimeAllocationRawRecovery`/release의 read-only 복구는 여전히 hot/불확실 sidecar를 거절하며, 그 guard와 Close/fact·원문 운반·RPC/current/headACK는 제품 AST 그대로다. uncommitted row·writer 종료·SQL rollback을 GPU Close/end/fence나 과거 Unknown/Credit 해제로 올리지 않는다. 전체 GPU producer/frame SIGKILL·막힌 실제 native IO·host 복구 수용도 아니다.

## 최종 시험·공급·보존

고정 **4451파일 SHA**, 관련 **13전체파일589수집/589실행/589통과(신규21)**다. 190+236+163의 ID 중복0·각 collection/JUnit exact·실패/오류/skip0·경고6·JUnit 합1429.904초(병렬 경과시간 아님)다. 각 새 `/tmp` PG teardown 뒤 pidfile0·전체 프로젝트 수집/회귀·실제 GPU/클러스터 조회·변경·보존35DB 접근0이다.

신규21은 위5재현 외 empty/URI/WAL·동일 signed bytes의 live 경로 교체·느린 replay/연결 뒤 소실·commit 전/후 불확실성·원래 native 재실행 차단·동시 writer32개 중1개·생성자 중단3종과 close 오류·실제 자기 저장소 writer SIGKILL/재시작을 포함한다. 기존 native allocation/Open/Close/관측/retired·CPU Owned·publication·allocation/release raw의 유실·재전송·철회·keyless 재시작도 회귀했다. 실제 로컬 CPU/파일/flock/서명/SQLite·TLS/API/새PG와 TEST Root/GPU/driver/end 양성을 구분한다. 실제 사용자 GPU 비영 중앙 정산은 아니다.

예비217실행(211통과/6실패)은 최종에 가산하지 않는다. baseline5제품 재현/기존1통과와 집중175통과, 확장14통과/FD 계측1실패, 보정 뒤21통과다. FD 계측은 새 WAL TEST의 context manager가 connection을 닫지 않아 다음 시험에서 GC될 수 있던 문제였고, **새 TEST connection을 명시 close**해 고쳤다. 제품 guard나 FD 동일성 단언·기존 TEST는 완화/변경하지 않았다.

lint/format2·mypy1·diff/design의5정적 명령, record/replay/schema 및 허용 저장소 메서드 외 AST 불변·SQL001..064/uv.lock·원본11/동결45·기존 TEST를 대조했다. 감사79참조다. 공간 확보는 사용 중이 아닌 완료 TEST ELF4개/합61,234,700bytes만 fuser·SHA/bytes/uid/gid/mode 대조 후 여유 볼륨으로 보존 이동했다. private map으로 추적하며 원문/키/SQLite/socket/현재 fixture 이동·보존 자료 삭제0이다.

개발 payload는 **911/523b825ce8139167d1876d7c3f745afbe8006af2c22a9d0e093f9c8387f83a21**, agent1모듈 변경·새 wheel/캡슐/host/중앙 공급0이다. 실제 ARM b0b5/중앙317은 이전 이력이며 이번 보정 적용/수용으로 표시하지 않는다.

## 다음 필수 개발·시험

막힌 frame 제어 요청 중 입력 소실을 기존 원래 pidfd 중지 경로와 독립적으로 연결·검증하고, 원래 FD/전체 producer/frame 소실의 독립 보존·제어·불확실 native transaction/실제 IO·host 복구를 이어야 한다. 단순 Root/PID fork·사본 채택이나 없는 raw/Close/fact 생성은 하지 않는다. 적격 실제 allocation/end/fence → 같은 실행 P1 source/S1/Raw/archive/headACK/current·기존 비영 GPU/LWS·지원 다중노드 정산 → 동일 설치P2 공식 여정 → 고정P3/RC·최종 전수가 남는다. 필요한 후보에 미공급 cohort를 고정하고 완료 중지·같은 설치·Rancher 이동·선택 기능을 반복하지 않는다.
