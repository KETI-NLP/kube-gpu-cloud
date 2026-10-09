# v0.491 — 같은 source의 실제 epoch 회전·중앙 현재성 연결

기준 `e036714` / v0.490 / schema062·제품 구현은 v489 불변이다.
이 증분은 양 node 설치를 반복하지 않고 기존 source458의 네 ID를 현재 v490 설치 manifest에 연결한다.
기존 공식 material v2 prepare/register·FIRST source initializer·existing loader와 중앙 관리자 API를 사용한다.
새 provider/observer/회계/SQL·lock 변경이나 과거 원문 자동 인수는 없다.

## 실제 계약·구현 적용

실제 현재 cluster/subject·system/product namespace UID·node UID/boot·helper UID/container·
제품4 UID/spec/Ready1·기존 pilot8 full hash를 매 단계 대조했다.
AMD host의 기존 capsule8/364파일과 source/material35파일을 해시·mode·owner로 확인했다.
현재 설치의 fresh Python에서 기존 v1 material을 정상 읽고, 기존 토큰으로 네 source의 현재 공개 등록과 빈 세션을 인증했다.
분리 gp_api native TLS·verify-full/password·REPEATABLE READ/READ ONLY transaction으로 실제 이전 상태를 고정했다:
source4/revision1·불변 등록4/감사4/멱등4·세션/fact/사용량/원장/예약/hold0이다.

같은 source ID/profile/capability/principal/device/node scope를 유지한다.
공식 v2 prepare로 새 epoch·키·token을 새 root0700 material leaf4에 생성하고 이전 공개 선언을 manifest에 고정했다.
새 build는 `12b282f8a74032e71581c2dfa9c7706c1dcae13bb683a545474fbd1092a4d721`,
현재 AMD 설치 manifest SHA는 `61fc8feff01a48746e409f1e7d1f947f030b1f7c84f94463bd3f99e6441f3bfc`다.
authority_binding은 해당 manifest·현재 declared scope/device·제품 namespace UID에 대한 metadata digest다.
이 선언을 실제 allocation/fence/physical-return 권위나 분산 실행 lease로 사용하지 않는다.

기존 관리자/tenant/project·현재 권한/CAS/멱등/감사 경로로 revision1→2를 실제 등록했다.
같은 immutable request/key의 정확한 replay4·새 token current public 조회·old token401 거절4·stale expected0 CAS412 거절4를 확인했다.
새 epoch의 공식 FIRST initializer로 빈 내구 outbox4를 만들고 정상 existing loader로 current/reopen을 확인했다.
retained/acknowledged/중앙 세션0·quarantined false·accounting/release/execution/settlement 권한 false다.
old epoch의 원문·outbox·키·token·Gap과 역사적 source437을 덮어쓰거나 소급 증명하지 않았다.

## 승인 범위와 정리·복구

기존 승인 system namespace/AMD hostPID·Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW exact parent만 사용했다.
privileged/hostNetwork/SA token/GPU 요청0·cached image455 Never pull의 전용 설치 Pod다.
제품 코드는 image455에서 재사용한 것이 아니라 v490 host prefix의 fresh Python이다.
operator 자격은 같은 pilot issuer/key/kid/subject의 단기 token을 system Pod emptyDir에만 두었다.
이미 보존된 public CA를 해시로 확인해 재사용·overwrite0·비밀 출력/커밋0이다.
현재 API ServiceIP/PodIP TCP8443 egress policy metadata를 실제 CNI enforcement 수용으로 표시하지 않는다.

임시 Pod1/정책1 알려진 UID 조건부 정리·Pod 실제 부재 후 policy 정리·operator 자격을 보관했던 Pod 부재를 확인했다.
노드 emptyDir의 물리 삭제·token 조기 철회를 검증한 것은 아니다. 단기 자격은 해당 Pod emptyDir에만 전달했다.
새 material/source leaf8/파일28·기존 capsule8/source35·원래 parent/mount/pin 보존을 정리 후 독립 확인했다.
최종 제품4 Ready1·원래 UID/boot/primary·API/worker image455 유지다.
중앙 정리 후 재조회에서도 source4/revision2·등록8/감사8/멱등8·세션/fact/사용량/원장/예약/hold0이다.
이전 불변 등록4의 epoch/revision/body는 정확히 동일하며 신규 등록4만 추가했다. replay·거절로 중복 행을 만들지 않았다.
공식 자격·원문·request/intent·terminal·journal은 보존하고 모호한 외부 변경을 재시도하지 않는다.
primary/RKE2/kubelet/containerd·GPU·Unknown/예약/Credit/slot·보존35DB 변경0이다.

## 시험·검증 수준

관련6파일 **404 수집/실행/통과**·299.76초·fail/error/skip0·경고2다.
material rotation56은 포함·신규 pytest0다. 실제 local 파일/동시 creator/process loss/fresh `/tmp` PG와
TEST 외부/native/HTTP ports를 actual source 등록과 구분한다. PG 종료·parent empty다.
전체520파일 **14,177 수집만**, 전수 실행0·이번 Go race/installed node pytest0이다.
최초 두 읽기 전용 driver는 로컬 wire 변수 NameError로 Pod exec/DB 연결 전에 종료했다.
원래 script를 보존하고 새 final script로 변수·실제 schema의 epoch/revision/body 조회를 교정했다.
제품 guard 완화/외부 mutation 재실행/통과 가산0이다.
최초 allocation stale CAS는 실제 계약대로412 거절됐으나 driver가409를 예상해 검토 AssertionError였다.
원래 거절 log를 로컬 대조하고 아직 미실행 release3만 별도 exact412 검증했다. 첫 요청 재실행/제품 HTTP 계약 변경0이다.
제품/scripts/tests1432/native70/SQL·lock63/원본11/frozen45/history/직전 private134 SHA 보존이다.
private `/tmp/gp491.vHR7Xcb6`(부모700/파일600) 원문·journal 및
[공개 검증](../evidence/runtime-source-rotation-v0491-2026-10-09.json)에 고정한 SHA/크기를 참조한다.

## 다음 필수 개발·시험

1. 같은 project의 정상 현재 실행 scope와 fresh held original kubelet/primary FD를 준비한다.
   공식 actual startup/full packet·whole route/RuntimeClass handler·양 arch CNI/NP·당시 exact host 영향/backup/rollback을 대조한다.
   기존 공급/설치/만료 scope 회수/이번 source CAS를 완료 티켓으로 다시 반복하지 않는다.
2. 이번 current source의 실제 native initial/restore custody·allocation/fence/deadline/physical raw/archive/head-ACK/재전송/current/철회·반환,
   지원 GPU 실행→같은 사용자 LWS 비영 기존 usage/release·원장/Credit/claim·지원 멀티노드다.
3. 같은 설치 P2 offline/API·CLI·worker 사용자/권한/거절/철회/중지/실패·재시작 복구→
   P3 지원/운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀다.

현재 등록·빈 outbox·ACK·source 서명/metadata·Pod/404/timeout은 GPU 반환이나 fence 권한이 아니다.
첫 배포판은 미완료·선택 기능/목표 축소/근거 없는 완료율·완성 날짜 없음이다.
