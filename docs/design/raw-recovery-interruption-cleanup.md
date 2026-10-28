# 원문 복구 중단·정리 실패의 자기 잠금 해제

후속 [공식 offline 공급](observation-control-offline-inputs.md)과 [검증](../evidence/raw-recovery-offline-inputs-2026-10-28.json)은 909/26f4c963의 로컬 공급을 완료했다. 아래 “미공급”은 구현 증분 당시 이력이며 실제 host/GPU/원래 Unknown 복구 수용은 여전히 아니다.

기준 `c8dba377` / 개발 v0.829 후속 / schema064. [검증](../evidence/raw-recovery-interruption-cleanup-2026-10-28.json). 부모 소실 뒤의 기존 committed Close/release raw 복구 경로를 조사하면서 발견한 로컬 자원 수명 결함이다. 새로운 guardian·물리 종료/fence backend를 완성한 것은 아니다.

## 재현과 수정

allocation/release 복구 생성자는 `Exception`만 정리했다. journal writer flock을 얻은 뒤 KeyboardInterrupt/SystemExit가 나면 그 lock FD가 남았고, source 생성자도 이미 연 SQLite를 닫지 않았다. 공통 `close`는 source.close가 실패하면 journal FD를 닫지 못하고 객체도 열린 상태로 남았다. 실패 객체/traceback이 살아 있는 프로세스에서 다음 정당한 복구를 막는 문제다. 프로세스 자체가 완전히 종료하면 커널이 FD를 닫는 사실과 구분한다.

실제 private S1/SQLite와 flock으로 세 생성 단계(journal 확보 뒤·source current·prefix 검사)의 두 중단 예외, 두 정리 오류를 두 recovery에 주입해 변경 전16실패를 재현했다. 새 FD의 `LOCK_EX|LOCK_NB`가 실제 BlockingIOError로 거절됐다. baseline 실패 시험도 finally로 자기 자원을 정리했으며 잠긴 fixture를 다음 시험에 넘기지 않았다.

4개 모듈의 5개 기존 메서드만 수정했다. 두 source와 두 recovery 생성자는 BaseException에서도 자기 자원을 정리한다. 일반 오류는 기존 닫힌 Error code를 유지하고 KeyboardInterrupt/SystemExit는 원래 예외를 다시 전파한다. 2차 cleanup 오류로 원래 중단을 가리지 않는다. 공통 close는 먼저 닫힌 상태로 전환하고 source 정리의 finally에서 자기 journal FD를 변수에서 분리해 한 번 닫는다. 이후 close는 재사용된 다른 FD나 새 복구자의 잠금을 닫지 않는다.

source 정리가 실패한 경우의 보장은 **자기 journal 잠금 해제와 닫힌 recovery의 재사용 거절**이다. 임의 OS 오류나 모든 비동기 신호 지점에서 모든 자원의 정리가 성공한다고 주장하지 않는다. 생성자 시험에서는 획득한 SQLite connection의 실제 닫힘도 검사한다.

## 유지하는 복구·권위 계약

기존 signed bootstrap/hash·directory/inode·writer lock·원문 signature/hash-chain·committed Close/fact·원래 source declaration·prefix와 current registration/head/ACK 검사를 그대로 사용한다. 생성자·close 밖의 AST가 같음을 대조했다. 정상 복구는 원래 원문을 기존 outbox에 복사·재전송할 뿐이다. 정리 실패·프로세스 종료·잠금 획득은 새로운 allocation/end/fence/physical release 권위가 아니다.

원문·키·디렉터리·SQLite sidecar를 생성/수리/삭제하거나 새 timestamp/session/source를 발급하는 경로를 추가하지 않았다. 기존 중앙 usage/release·원장/Credit·CAS/현재 권한/멱등성·Unknown 보존을 바꾸지 않았다. 원래 committed 자료가 없는 과거 pilot Unknown은 이번 수정으로 복구·해제되지 않는다.

## 실제 로컬 검증과 공급 경계

최종 관련6전체파일 **331수집/331실행/331통과(신규18)**·실패/오류/skip0·경고2·JUnit394.781초·exit0다. 현재 collection/JUnit exact·4392파일 전후SHA 동일·새 `/tmp` PostgreSQL teardown 뒤 pidfile0을 확인했다. 실제 로컬 flock/SQLite/CPU Popen·fork/새 CLI·TLS/API/PG와 기존32경쟁·서명/prefix/sidecar·원문 재전송/ACK/철회/회계 비승격을 회귀했다. native/GPU/privileged 양성은 TEST이며 실제 클러스터 수용이 아니다. 집중18과 변경 전16실패를 최종 통과 수에 합산하지 않는다. 전체 프로젝트 회귀는 이번에 실행하지 않았다.

처음 두 실행은 fixture 준비 오류였다. recorder의 umask077로 rootfs mode가 달랐던16 setup error, 이를 바로잡은 뒤 공용 `.venv` Python mode0775가 실제 kernel identity 검사에 거절된16 setup error를 보존했다. 제품 검사를 낮추거나 interpreter를 chmod하지 않았다. 이전 수용된 private devsafe Python과0700 외부 시험 디렉터리/정상 fixture umask022를 사용했고, 환경을 제한하며 kube/Docker 목적지는 없는 경로로 지정했다. 보조 감사의 set 직렬화 오류/첫 빈 파일도 보존하고 별도 v2 출력만 생성했으며 시험을 재실행하지 않았다.

lint/format/type/diff/design·원본11/동결45/SQL64/uv.lock 보존을 확인했다. 개발 package909 SHA는 이제 `26f4c9639c5a518a36d207848ff6977a9167052b22c02e53c66a30f1f6322e46`다. **새 wheel/캡슐·실제 host/중앙에는 아직 공급하지 않았다.** 이전 offline5f35f904/실제 중앙317ef965를 이번 보정 수용으로 표시하지 않는다. 실제 클러스터/GPU/source/기존 Unknown·Credit·slot 변경과 보존35DB 접근은0이다.

다음은 보정 소스의 공식 offline 공급 및 실제 적격 allocation/end/fence·부모 전체 상실 복구 조건이다. 같은 실행의 P1 source/S1/Raw/archive/headACK·유실/재전송/재시작/current·기존 비영GPU/LWS/지원 다중노드 정산→동일P2→P3/고정RC·최종 전수는 남는다. Rancher는 이동하지 않으며 첫 배포판은 미완료다.
