# v0.398 — 원래 source의 제한된 최초 실패 진단

기준 `050f34d9de6901fc0efe754b250a9b480578aae0`/DB schema062.
[검증](../evidence/runtime-source-diagnostic-v0398-2026-10-07.json).

## 계약과 구현

기존 `runtime_daemon_supply.OriginalDaemonOwner`가 최초 실패만 보존한다.
`SourceFailure`는 닫힌 12단계와 operation/sequence/finish_received/전체·단계 경과 시간의
6필드다. operation은 pending/begin/current/publish/finish만 허용한다.
원문 request, exception 메시지, 경로, PID, 자격은 진단에 복사하지 않는다.
동시 실패의 최초 snapshot은 기존 mutex로 원자 보존하며 이후 실패로 덮어쓰지 않는다.
다른 PID는 상속된 mutex에 접근하기 전에 거절한다. 새 잠금·DB·키·provider·회계기는 없다.

`diagnostic()`은 같은 원래 owner의 로컬 이력 읽기다. drain/close 뒤에도 읽을 수 있지만
process-local이며 내구 custody/head/ACK 이력을 대체하지 않는다. owner 소실 뒤 복원되거나
전체 original owner/parent/root/app 복구를 증명하지 않는다.
failure=None은 성공/현재 권한/물리 반환이 아니다. finish_received=True는 유효한 원래 metadata를
받았다는 뜻이며 GPU 반환 증거가 아니다. 진단의 실행/반환/정산 권한 표시는 모두 False다.
진단을 새 permission 또는 추가 fence/deny 조건으로 사용하지 않는다.

원래 source 신원·peer 재검사·현재 권한·CAS·멱등성·불변 원문·소비된 시도·자원 보존·중앙
usage/release·원장·Credit은 그대로다. 기존 요청/ACK의 5초와 준비 후 idle 대기를 변경하지 않는다.
실패·ACK backpressure·관측 timeout은 native 취소/재실행/Unknown·예약·Credit·slot 해제가 아니다.
수락한 원래 효과는 원래 handle로 끝까지 drain한다.

## 시험과 증거 해석

추가 31건은 닫힌 필드 19건, 단계 주입 5건, 정상/이전 거절 뒤 원래 흐름 2건,
동시 snapshot 1건, 다른 PID 2건, malformed operation 1건, CPU metadata 재시작 1건이다.
기존 실제 AF_UNIX ACK backpressure 시험에 source-ack/finish snapshot 보존 검사를 추가했다.
CPU 재시작은 같은 source/member/plan·record bytes/inode만 재사용하며 실제 GPU 실행은 없다.
기존 로컬 Go와 kernel handle을 쓰되 TEST 권한/current/root/GPU를 실제 authority로 승격하지 않는다.

이전 v0.397 설치본 185통과/1실패와 v0.396 source 2,307통과/1실패 원문은 변경하지 않았다.
변경 전 원래 설치본 186건의 제한된 단계 관측은 통과했지만 TEST 관측 overhead가 있다.
publication 거절과 과거 종료 실패는 재현되지 않아 원인 미확정이다. 이번 진단이 이를 고쳤다고
주장하거나 원래 실패 묶음을 새 통과로 대체하지 않는다.
첫 TEST wrapper의 collection 내부 오류 4건은 case body 실행 0이다.
예비 시험의 잘못된 Go operation/순번 가정과 frozen instance 주입을 고쳐 원래 흐름을 관측했다.
예비/반복/변경 전/소스/설치본 수는 합산하지 않는다.

고정 source1,248·최종11파일287건은 소스와 새 wheel-only 설치본에서 각각 모두 통과했다.
실패/오류/skip0·추가31건 양쪽 통과·소스290.174초/설치본290.171초다.
각 원래 네 Popen 모두 terminal이며 제품 module347은 새 prefix에서만 로드됐다.
전체417파일10,481은 수집만으로 전체 회귀 실행/통과0이다.
fresh offline7제품/31의존성/27entrypoint/609payload·새 /tmp PG API/CLI/worker 재시작6/dump restore와
Ruff/format1,079/비증분 mypy533·보호63/원본11/동결45/native62/역사 원문 검사를 통과했다.
검증 JSON은 새 private 원문126개와 이전 public 증거2개/그 private 원문596개의 해시를 대조한다.
이는 로컬/합성 runtime 검증이지 actual pilot/GPU/P2/P3/RC 수용이 아니다.

## 남은 필수 작업

다음은 **P1-O3 운영 native-current/driver-FD 연결과 전체 original owner/Owned parent/root/app 복구**다.
간헐적 원래 실패는 수용 부채로 남기고 재발 시 이 제한된 단계 정보로 원인을 대조한다.
같은 사례 반복이나 진단 부가 기능만 계속 추가하지 않는다.
이어 actual GPU 집행/철회/race/restart/전체 반환·적격 중앙 비영 정산/지원 멀티노드 →
동일 actual P2 공식 사용자 여정 → P3 장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다.
이미 승인된 동일 host 범위는 재요청하지 않되 실제 효과 직전 대상·현재 권한·영향을 재확인한다.
이번 실제 클러스터/host/GPU/managed DB/Unknown 변경은 없고 보존35DB는 접촉하지 않았다.
