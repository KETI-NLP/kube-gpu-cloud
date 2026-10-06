# v0.370 — 원래 metadata IO와 native 제어 예산 분리

2026-10-06 KST, 기준 `d1ccf96`, DB schema062.
[검증](../evidence/runtime-original-metadata-budget-v0370-2026-10-06.json).

## 필요한 보정과 유지한 경계

v369의 최초 병렬 시험에서 독립 Go Begin이 거절되었고 동일 소스 단독55 시험은 통과했다.
원래 source/OCI metadata는 여러 kernel/current·중앙 검사를 수행하지만 IO가 native 제어와 같은
5초로 잘렸다. 이번 보정은 `crihook.ExchangeOriginal`의 metadata IO만 **min(호출자 deadline,
현재 시각+60초)**로 제한한다. deadline이 없으면60초이며 취소 callback이 즉시 IO를 중단한다.
새 설정/프로토콜/lease/권위/회계기는 없다. 더 짧은 호출자 deadline을 늘리지 않는다.

기존 `setControlDeadline`은 byte-identical 5초 그대로다. native 제어/launch·실행 absolute deadline·
중앙 권한/서명/head·same kernel peer/source/current·CAS/멱등성·wire 크기/closed parsing·응답 유실의
no replay와 불변 원문은 변경하지 않는다. metadata 대기를 실행 허가나 실행 시간 연장으로 올리지
않는다. timeout/단절/404/ACK/관측 부재로 native 완료·물리 반환·fence·Unknown/Credit/slot 해제를
추정하지 않는다. native 작업 취소나 새 stop/remove/회계 경로도 추가하지 않는다.

## 실행 결과와 실제 수용 구분

source2 고정·native7package offline race **상위101 실행/101 통과**·하위 포함525통과·실패/skip0다.
신규6상위/4하위는 deadline 없는60초 상한·short/long/expired caller, 실제5.1초 metadata 응답,
caller 취소·늦은 응답 거절·reply 뒤 current 철회·이미 취소된 frame의 IO 전 거절이다. 단순 clock/
seqpacket TEST이며 native/OS/GPU 권위가 아니다. 기존 native 제어5초 함수의 byte 보존·gofmt2/
vet7package도 확인했다.

Python 비중복9파일 **266 수집/266 실행/266 통과**다. rpc55/source89/overlay30/release92이며
native race/두 arch build와 겹친 첫 실행에서 모두 통과했다. 이번 초기 실패/재시험0이고 v369
실패/통과와 합산하지 않는다. 전체392파일 **9,698 수집만**·전체 RC 미실행이다. 관련 actor들은
real kernel/Go/Unix를 쓰지만 Root/중앙/Pod/store/OCI/native는 TEST다. 실제 부하 수용은 아니다.

새 공식 v5 daemon/shim pair를 amd64/arm64로 offline 빌드하고 upstream1,409파일을 보존했다.
새 Python offline7wheel/31dependency/27console/590payload도 확인했으며 Python source와 wheel
bytes는 v369와 같다. Go 보정은 별도 pair에 들어간다. actual node 설치나 ARM 실행 증거가 아니다.
SQL62+lock63/원본11/동결45/역사 원문·native 기준61 중 변경한 message.go 외60·모든 Go manifest를
보존했다. 새 native TEST1이며 기준 native 파일을 동결 범위 전체 보존했다고 표기하지 않는다.
같은 fixture host의 own pytest/새 /tmp PG/native 잔여0·unrelated pytest1 변경0이다.

08:43:13 UTC actual는 same subject/cluster/node UID·boot·Ready·API UID/image350 전후 대조 뒤 API
역할·verify-full TLS/password·READ ONLY 거래다. TLS live/ready200·두 node Ready·제품 namespace
Running/Ready Pod6이다(이 수는 API/worker4와 같은 범위가 아니다). 최소 Submitted+Run+기한 내
적격 group0, 기존 user-lws-v1 Unknown 실행은 Cancel/gen2/Stopping/ReleaseUnknown/ApiAbsent/
기한 경과다. same attempt allocation/release/observation 연결0·전체 독립 source/registration/session/
snapshot/fact0·usage/ledger0·예약/Credit Released4/Unknown1씩·노출 tenant1이다. 실제 admission
endpoint 권한 증거가 아니다. DB 쓰기·새 host observer/Pod/node 설치/권한/mount·credential 변경0다.
actual image350/nodepayload9b8e9c8/v365 pair·원문·Unknown/보존35DB를 유지했다.

## 다음 필수 P1-O3

독립 original source/서명 Owned 복구와 현재 중앙 권한·same 적격 LWS를 갖춘 실제 경로에 새 pair/
caller/lease/canonical CNI/native/OS/signed first를 연결한다. full CPU/deadline/단절/전체 manager
복원/철회/경쟁/부하와 실제 metadata latency/예산을 검증한 뒤 GPU allocation/fence·같은 LWS의
비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 동일 offline P2 공식 API/CLI/worker 여정 → 실제
P3 복구/RPO/RTO·고정 전체 RC다. 취소 group 재실행·소급 source·SQL/timeout/새 tenant·project
우회·같은 승인 반복/선택 기능 추가 없음이다. 첫 팀 배포판 미완료·목표는 계속 진행한다.
