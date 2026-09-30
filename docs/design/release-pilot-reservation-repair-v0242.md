# v0.241 actual rollout / v0.242 예약 권한과 TTL 복구

2026-09-30 KST. 기준 commit `b604a5c`. source와 실제 pilot schema062.
[현재 상태](status.md), [검증 기록](../evidence/release-pilot-reservation-repair-v0242-2026-09-30.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 완료한 실제 단계와 현재 상태

v0.241 image는 승인된 TLS 전송/내구 ACK, workstation1 containerd import, 독립 ref/content 검증,
hostPath 없는 non-root GPU0 CPU smoke와 known-UID cleanup을 완료했다. 초기 제품 Deployment4개의
controller UID chain, 동일 imageID, Ready/restart0과 동일 intent 재실행을 receipt로 남겼다. 이는 당시의
rollout 수용이며 9월30일의 현재 건강 상태를 뜻하지 않는다. GPU allocation/fence·정산 권한도 아니다.

OIDC 공개 JWKS를 회전했고 새 토큰으로 실제 사용자 인증과 CPU0 scope 11객체 Ready, route RBAC10개를
실행했다. GPU0 사용자 draft `f71650b4-3782-49cc-93fc-47b8e8fe8dda`는 Reserved까지 갔다. 수동 placement 준비
중 30초 예약 창을 넘겼고 공개 stop이 HTTP503 `DatabaseUnavailable`로 실패했다. LWS/group 생성은0이다.

9월30일 현재 owner subject, cluster UID, workstation1 UID/boot/Ready는 동일하다. 일반 worker는 동일 Pod에서
restart447/CrashLoopBackOff였으며 로그의 오류 유형은 `psycopg.errors.InsufficientPrivilege`, 원인은
`permission denied for schema fake_runtime`였다. API/user-serving/issuer/PostgreSQL은 Ready/restart0이었다.
scope namespace와 Queue UID는 보존됐고 DB scope는 revision3,463,431 `Unknown`이었다. DB READ ONLY로
schema61, Held reservation1, Held Credit hold1(초기 microcredits0), group0, open usage interval0, ledger0을 확인했다.
잘못된 `closed_at`/scope table 이름을 쓴 최초 진단 SELECT 실패도 회계 변경0으로 구분한다.

권한 오류 이력 폭증을 막기 위해 일반 worker와 scope worker만 owner/cluster/namespace 및 Deployment UID,
resourceVersion, replicas1을 다시 검사해 JSON Patch CAS로 replicas0으로 정지했다. API와 user-serving은 유지했다.
예약·Credit·Unknown 이력은 수정하거나 삭제하지 않았다. 이 정지는 복구 완료나 GPU 반환 증거가 아니다.
scope/route RBAC은 아직 잔존하며 OIDC 토큰의 과거 1시간 유효성을 현재 자격으로 재사용하지 않는다.

## 실제 v0.242 복구 결과

같은 current target에 새 private 자격과 TLS 인증서를 만들고 server dry-run4/4→내구 ACK→actual import→독립 node
ref/content→non-root/no-hostPath/GPU0 smoke exit0/restart0을 완료했다. import Pod UID
`5a09ab40-0a24-4159-a8d3-fdcd5a5cb679`, smoke Pod UID `57501a96-9ece-4339-af9b-e68d6ec148df`다.
임시5객체를 durable head CAS·UID precondition으로 정리했고 listener도 종료됐다. import Pod의 비동기 삭제 확인이
한 turn을 더 써 최초 cleanup receipt가 거부됐지만 같은 journal 재시작으로 전체 cleanup을 완료했다. node image는 보존했다.

제품4개를 같은 UID/RV CAS로 quiesce한 뒤 전용 pilot DB를 verify-full로 pg_dump했다. backup62,932,051 bytes,
SHA `ab3e9f3b68e5d63d15723ec9bb5eabd1671cfdbcb8cc096387a3f4652d8d01a3`, custom TOC1,289개를 검증했다.
초기 harness의 CA hash와 table 이름 입력 오류는 write0으로 보정했다. 로컬 fixture용 pg_dump가 SSL 미지원이라 거부된
0-byte dump2개는 따로 보존했고, 기존 cached PostgreSQL16 client를 non-root/read-only/cap0로 써 백업했다.
owner password는 private process 환경으로 전달하고 출력하지 않았다. 이는 전용 pilot의 로컬 보관 backup이며 managed
custody/restore/RPO/RTO 수용이 아니다.

표준 migrate/provision/verify_schema를 사용해 SQL062만 append하고 실제 distinct role5개 모두 schema62를 확인했다.
runtime4개는 fake_runtime USAGE=false, 새 boolean predicate는 호출 가능했다. 전환 전후 중앙14테이블의 상태 hash
`0bf1f973f625d292b3c31af161424b54b05c0820cb6373c191a48cf19e4f8628`와 기존 scope command346,522/event3,811,832
개가 일치해 이력과 예약·Credit을 migration으로 수정하지 않았음을 확인했다.

Secret1+Deployment4의 server dry-run5/5 뒤 현재 target/subject를 매번 재검사해 동일 imageID로 CAS rollout했다.
replicas0→1은 네 대상에 명시한 resume intent다. receipt
`cbf2cd826e2ede399c57593ee907fc75486e02abeef7cba8d40e56c5ffdc513c`에서 제품4개 Ready/restart0,
완전한 init/sidecar 상태와 controller UID graph, 비release Secret 보존을 확인했다.
이후 일반 worker가 기존 중앙 미발행 증거 경로로 reservation1/Credit hold1을 정상 Released로 바꿨다.
group0/open usage0/ledger0이며 이것은 미발행 예약 정리이지 실제 실행/GPU 반환/정산 수용이 아니다.
scope는 Unknown/revision3,465,164이고 command346,522는 그대로, event3,811,839로 제한된 복구 이력만 추가됐다.
동일 intent 재실행은 추가 replace 없이 Ready4/restart0으로 수용했고, 현재 owner/UID/boot·각 generation 관측 일치와
전체 제품 Pod의 동일 imageID/Ready/restart0을 독립 재조회했다. 수분 간격에도 scope revision/command/event 수는 같았다.

이어 fresh OIDC를 공개 JWKS Secret CAS·기존 issuer Pod UID 조건부 교체로 회전하고 새 Ready Pod
`d3e0d1cd-1853-424d-a905-cd550e391b7d`를 수용했다. TLS는 보존하고 서명 private key는 cluster에 넣지 않았다.
새 operator/user의 공개 `/me` ID·tenant·OIDC mode를 확인했다. hostname/CA를 검증한 공개 GET에서 위 draft는
Stopped/revision3/활성 예약 없음/실행 false, Credit held/charged/provisional0, open interval/unpriced segment0이었다.
이는 DB 직접 수정 없는 독립 복구 확인이다. 사용한 API port-forward는 종료했고 비밀 token은 private `/tmp`에만 둔다.
scope/route UID cleanup과 fresh LWS 전체 여정은 다음이다.

## 중앙 미발행 증거의 최소권한 수정

기존 `reservation_evidence.unissued`와 `ServingGroups.unissued`가 fake_runtime 실행 흔적을 직접 조회했다.
실제 runtime role은 이 합성 schema에 접근하지 못하므로 미발행 예약의 정상 취소/만료 조사도 실패했다.
schema062는 database owner의 `control.reservation_has_fake_execution(uuid)` boolean 함수만 추가한다.
`SECURITY DEFINER`, 고정 `search_path=pg_catalog`, fully-qualified table, PUBLIC EXECUTE 회수를 사용하며 기존
distinct runtime role provisioning의 control 함수 권한을 재사용한다. fake_runtime USAGE/직접 SELECT는 계속 거부된다.

두 기존 판정은 이 함수로 바뀌지만 agent/outbox/command/execution/usage/ledger 부재, 현재 Held/Healthy/Preparing 등
기존 조건은 그대로다. 합성 흔적은 해제에 대한 **거부 조건**이지 실제 allocation/fence 증거가 아니다.
새 회계기나 timeout 해제는 추가하지 않았다. 정상 정리도 현재 권한·CAS·멱등성·원자 회계/감사를 통과해야 한다.
SQL001..061·uv.lock·원본 문서는 보존하고 source의 deployment/restore gate와 설치 fixture만062로 맞췄다.

## TTL 재시도 상한 복구

`expire_one`은 만료 scope에 active command가 없으면 자동 Delete를 만들었다. 9회 실패가 command를 Failed,
scope를 Unknown으로 바꾸자 다음 poll이 새 자동 command를 만들어 상한을 초기화했다. 실제 이력 폭증의 원인이다.
이제 immutable scope에 자동 Delete 이력이 한 번이라도 있으면 새 TTL command를 만들지 않는다. 기존 command의
lease/CAS·9회 불확정 상한·불변 이력은 유지한다. 실패 후에는 현재 승인자의 별도 공개 Delete/reconcile command와
owner operator로 복구한다. Unknown→Absent, 예약/Credit 해제 또는 이력 삭제를 timeout으로 수행하지 않는다.
새 DB의 권한 거부 fixture에서 9회 실패 뒤 재시작/24개 경쟁 poller 모두 idle이고 command1/Unknown 보존을 검증한다.

## 배포 도구와 prepared image

`scripts/update_release_pilot_runtime.py`는 v0.242 schema061→062의 Secret release/config만 갱신한다.
나머지 config와 DSN/CA/TLS/cursor/catalog/scope 값은 byte 보존한다. 네 Deployment를 모두 검증한 뒤 첫 쓰기를
수행하고 각 쓰기와 final receipt 전 subject/cluster/namespace/node UID/boot/Ready를 재검사한다. UID/RV replace CAS,
foreign/mixed image 거부, 응답 유실 뒤 이미 적용된 state reconcile, 완전한 init/sidecar 상태와 Pod→RS→Deployment
UID graph·동일 imageID·restart0을 요구한다. receipt는0600 O_EXCL/fsync이며 competing Secret 변경 시 생성하지 않는다.
최종 전체 Deployment spec hash도 server dry-run의 의도와 대조해 동시 command/security 설정 변경을 거부한다.
실제 동일 intent 재실행은 추가 replace 없이 Ready4/restart0으로 수용했다. 기존 auth-only Secret updater는
current/candidate 모두 schema062여야 하며 schema 전환을 묵시적으로 수행하지 않는다.
DB 전환을 위해 정지한 각 제품의 복귀는 `--resume-deployment NAME`을 명시해야 하며 네 고정 대상 외 resume와 임의 replicas drift는 거부한다.

도구는 DB migration을 자동 실행하지 않는다. 준비된 새 image config ID는
`sha256:f9ed06f130acd4c994b31ed16e02a939ba85983b3cdbab8d3338109e2f44f78b`, release manifest SHA는
`99383ae25ccd168af127217407e0f938ca5330bda5beb1f407b9096e8296bf53`이다. 검증한 기존 v0.241 base에서
네트워크 없이 7개 wheel을 재설치해 pip check, non-root/network0/hostPath0/GPU0 schema062와 CLI smoke를 통과했다.
이 artifact의 actual node import/DB migration/runtime rollout도 위 복구 절차로 완료했다.
Docker의 config ID를 FROM repository 문법으로 해석한 최초 build 실패는 local tag로 보정했으며 cluster 영향0이다.

## 다음 필수 실행 순서

1. 잔존 scope/route RBAC을 기존 owner operator·UID 조건부로 회수한다.
   마지막 API stop 실패를 SQL로 우회하거나 TTL/API404를 물리 반환으로 해석하지 않는다.
2. fresh scope에서 예약 창 내 자동화한 placement/route/start → 진척/ETA → stop/drain → 기존 중앙 settlement actual.
   이어 P1 독립 allocation/fence·지원 GPU, P2 제한 kubeconfig/설치 여정, P3 managed backup/RPO/RTO/배포 수용.

## 로컬 시험

권한/restore/database journey 재시험14/14, 제한 role의 두 실제 중앙 조회2/2, TTL/scope/owner operator와 runtime 묶음49/49,
최종 paused resume를 포함한 runtime 도구18/18을 통과했다. 각 실행의 기존 경고는2다. 겹치는 시험을 합산해 고유 통과 수로
보고하지 않는다. 최초 focused126통과/1실패는 restore 기대 append8→9 보정 후 재시험했고, 새 harness의 잘못된 manifest
mode 때문에 실패한6건과 별도 sandbox socket 초기화 오류1건도 최종 통과와 구분한다. 전체 수집/실행은 검증 JSON을 따른다.

전체 실행에서 구버전030/037/038/039/040 fixture를 최신 Python으로 채우던8건이 새062 함수 부재로 실패했다.
운영 코드는 구버전에서 계속 fail-closed로 두고, 해당 test의 migration 전 population에만 동결 pre062 SQL을 사용한다.
patch는 실제 upgrade 전에 복구되며 구버전 SQL 파일이나 체크섬은 바꾸지 않는다. 해당8/8과 관련4파일67/67 재시험,
최종 strict-schema Secret/runtime20/20을 통과했다. 직접 pytest entrypoint의 root 누락 collection 오류2건은
표준 `python -m pytest` 실행으로 해소했다.

전체270파일·5,214건을 네 비중복 shard로 실제 실행해 최초5,206통과/8실패/오류0/건너뜀0이었다.
실패한 위8건은 수정 후8/8 및 관련67/67로 재시험했다. 수정 후 전체5,214건을 새로 재실행한 결과로 표현하지 않는다.
이전 준비 상태의 중복 shard3(1,176통과/7실패)은 고유 전체 수에 합산하지 않는다.
종료 후 새 `/tmp/gputest-*` PostgreSQL process/directory는 각각0이다. 보존35DB는 시작하거나 migrate하지 않았다.

Ruff/format816, 제품 mypy436와 변경 배포 script3, compileall을 통과했다. 넓은 script mypy 실행은 기존 import 재정의 등
오류도 보고했으므로 전체 script mypy 통과를 주장하지 않는다. 실제 클러스터 검증과 합성/로컬 시험을 서로 승격하지 않는다.
기본 staged diff check에는 SQL062 EOF 빈 줄1 경고가 있다. 이미 built wheel·실제 DB에 적용한 migration checksum을
보존하기 위해 해당 byte는 바꾸지 않았으며, EOF 빈 줄 경고를 제외한 whitespace check는 통과했다.
