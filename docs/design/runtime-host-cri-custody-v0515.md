# v0.515 — 최초 CRI 원문을 기존 S1 custody와 Owned 복구에 연결

기준 `3744724f517e1dae536611ae307208c835c2d538` / v0.514 / schema062다.
[현재 상태](status.md)/[검증 기록](../evidence/runtime-host-cri-custody-v0515-2026-10-11.json)을 따른다.
P1-O3의 로컬 구현·시험 증분이다. 실제 pilot 설치·GPU·물리 반환·정산 수용이 아니다.

## 해결한 부분과 해결하지 않은 부분

v514 실제 Create는 같은 프로세스의 frame에만 남았다. 이제 원래 S1 SQLite에
Run/Create/Start의 최초 수신 원문과 응답을 보존하며, 별도 프로세스가 같은 원래 저장소를 다시 읽을 수 있다.
기존 서명된 CPU/GPU 공동 Owned 복구와 현재 중앙 권한을 통해 실제 Create 조회용 원문을 대조한다.
새 실행 frame·새 authority source·새 DB/회계기·SQL migration·native ABI는 없다.

**full Run과 actual group/attempt/Pod UID 선요구는 아직 남아 있다.**
최초 Run 인증과 중앙 actual member의 효과 전 결속, Run 후 정해지는 runtime opaque의 독립 승인,
전체 kubelet endpoint 프로세스 재시작 후 실제 scoped 조회/중지 연결은 다음 필수 작업이다.
이번 별도 프로세스 원문 reopen과 signed Owned 조회 시험을 전체 kubelet 복구 수용으로 보고하지 않는다.
현재 클러스터는 새로 조회·변경하지 않았다. v513 마지막 실제 설치 기록의 image512와 개발 v515를 구분한다.

## 명시적 opt-in과 최초 원문

기존 execution v1/v2/v3 RPC 선언에 선택적 `request_custody=original-host-cri-journal-v1`을 추가했다.
다른 값·provider/callback·새 store 경로는 받지 않는다. 미지정 legacy 경로는 그대로 유지한다.
준비 시 원래 frame/runtime/S1 journal/host plan/cluster·node·boot/member와 선언 SHA를 identity pin한다.
S1은 CPU/GPU의 post-CID 서명 journal보다 먼저 존재하므로 최초 Run 직전에도 사용할 수 있다.

인증된 ingress는 canonical 검증 요청과 **최초 수신 wire**를 구분해 기존 원래 RPC에 넘긴다.
canonical-equivalent field/map 순서는 허용하되, 최초 bytes를 normalized bytes로 덮어쓰지 않는다.
native 전달은 검증한 canonical 요청이다. legacy 직접 호출은 그 canonical 요청 자체를 원문으로 보존한다.
원문 custody는 기존 current/program/image/Pod/native 검사를 대체하지 않는다.

## 한 번의 RPC와 원자 내구 기록

1. 기존 원래 service/owner·creation lease·현재 중앙/Pod·original image/program·socket/creator를 검사한다.
2. 원래 시도 latch와 동일 lease 아래 `HostCRIIntent`를 기존 SQLite에 원자 commit한다.
   원래 scope/header/file pin/전체 불변 hash chain을 앞뒤 검증한다.
3. 현재 원래 RPC 권한을 다시 검사하고 기존 Unix RPC를 한 번 호출한다. SDK retry는0이다.
4. 구조적으로 유효한 응답을 같은 체인에 `HostCRIResult`로 보존한다.
   기존 독립 source/receipt/native/중앙 검사는 그대로 필요하다. 응답 CID는 routing 정보일 뿐이다.
5. 다음 요청은 이전 원래 응답의 CID와 Run config/member에 결속한다.
   Run→Create→Start 순서·한 original execution만 허용하며 foreign member/key/CID/config는 거절한다.

SQLite는 기존 DELETE journal/synchronous EXTRA·immutable scope/event triggers·BEGIN IMMEDIATE를 사용한다.
worker thread는 원래 RW 저장소만 열고, 조회는 원래 RO view로 읽는다. fork로 상속된 view는 SQL/lock 전에 거절한다.
append 실패는 rollback한다. commit 뒤 ACK 유실은 이미 남은 intent를 유지한다.
저널의 `AlreadyRecorded`는 불변 이력 확인일 뿐이다. original capture의 `begin`은 이를 재전송 허가로 쓰지 않는다.
exact 결과 중복은 멱등 이력 확인이며 변경된 원문/응답은 충돌이다.

응답 미보존은 Unknown이다. timeout·새 프로세스·Pod/API404·중앙 ACK로 완료하거나 자동 재전송하지 않는다.
late response는 stop 뒤에도 원래 이력에 보존할 수 있으나 새 intent는 stop/creator 종료/GPU inventory seal 뒤 거절한다.
late 구조 응답이 보존돼도 독립 source/native 검사가 실패하면 기존 RPC는 실패한다.
유효한 응답이라도 기존 current/retain 단계 또는 result 저장이 실패하면 결과 원문은 미보존일 수 있다.
그 경우 이미 보존된 intent의 Unknown을 유지하며, 응답을 추정해 재구성하거나 RPC를 재전송하지 않는다.
원문 보존 성공·프로세스 종료·known response를 물리 반환/fence/정산 권한으로 승격하지 않는다.

## 비밀과 공개 상태

원문은 최대 기존 CRI `MAX_WIRE=32768` bytes이며 기존 private S1 DB 내부 base64로만 보존한다.
env/경로가 들어갈 수 있어 DB600·부모700·owner/inode/hardlink와 경로 검사를 유지한다.
공개 `host_status/host_read`는 request/canonical/response SHA·원래 member·CID metadata만 재구성한다.
원문/`wire_base64`/env 값은 공개하지 않는다. 명시적 private `host_cri_wire`만 원래 chain을 검증해 bytes를 반환한다.
예외를 API/CLI로 원문과 함께 출력하지 않으며, 실제 자격을 문서·커밋·로그에 복사하지 않는다.

## 기존 signed 공동 Owned 대조와 공식 CLI

`OwnedHostRecovery.cri_view(execution_sha256)`는 기존 GPU/CPU 공동 lease·서명 custody·native binding을 재사용한다.
원래 readonly S1에서 요청을 읽고 execution SHA/member/Pod/scope·Run CID·Create CID를
기존 signed CPU member와 root GPU member에 정확히 대조한다.
세 요청/응답 모두 보존돼야 하며 양쪽의 기존 중앙 Owned state 권한을 publication 전후 다시 검사한다.
원래 전체 snapshot도 변하지 않아야 한다. missing/pending/foreign CID/권한 철회는 조회를 거절한다.
원문은 read-only view이며 새 frame·admission·native dispatch 권위가 아니다.

기존 공식 `--check-owned`/`--cleanup-owned` 선언에 선택적 `cri_execution_sha256`을 허용한다.
기존 `expected_snapshot_sha256`·현재 actor·private 선언·token/CA pin·signed journal 경계는 그대로다.
옵션을 주면 cleanup 전에 같은 원문 대조를 수행한다. CLI 출력은 요청 SHA3와 signed member 대조 결과뿐이다.
`--inspect-owned`는 계속 metadata inspection이며 원문 또는 현재 권한 대조 성공을 주장하지 않는다.
없는 옵션의 기존 cleanup 정책은 바꾸지 않는다. cleanup도 GPU 물리 반환·중앙 정산 권위는 아니다.

## 시험 증거와 다음 수용

실제 로컬 SQLite·새 subprocess/fork·다중 worker·Unix Go/gRPC/pidfd와 기존 concrete Run/Create/Start RPC를 시험한다.
immutable SQL/chain 손상·파일 mode/교체·foreign member/config/CID·순서·store 실패·ACK/응답 유실·late revoke를 검사한다.
기존 실제 서명된 CPU/GPU journal과 공식 Owned CLI를 로컬에서 실행한다. host/native/Pod/권한 긍정은 TEST다.
관련 및 전체 회귀 수집/실행 수·초기 실패·보존 SHA는 연결된 evidence/status를 따른다.
최초31파일1,169 실행은1,168 통과/1 실패였다. 생성자를 생략한 기존 TEST fixture의
`cri_capture=None` 누락만1줄 보정하고 그 파일70건을 다시 통과했다.
제품 코드/다른 시험 SHA와 해당 시험의 나머지 AST 불변·case ID를 대조했다.
고유1,169 사례 검증과 실제1,239 실행/1,238 통과/초기 실패1을 분리하며, 중복 통과를 고유 수에 더하지 않는다.
fixture 보정 뒤31파일 전체를 재실행하지 않았다. 전체14,726건은 수집만이며 전수 실행은0이다.
새 /tmp PostgreSQL만 사용하고 보존35DB/기존 pilot DB/실제 cluster·host·GPU·source CAS는 접촉하지 않는다.

다음은 authenticated 최초 Run/actual member 결속·독립 runtime opaque·전체 endpoint Owned 조회/중지 복구,
coherent offline whole/current source 공급→승인 workstation1 checked 전환/first whole/조건부 원복이다.
이후 양 architecture CNI/NetworkPolicy·지원 GPU·독립 raw/headACK/current·물리 반환·기존 비영 정산/멀티노드,
같은 P2 설치/API·CLI·worker/장애·재시작→P3 복구/runbook/RC/최종 전수 회귀다.
승인 범위 내 작업은 재질문하지 않는다. 완료 설치/catalog 반복·Unknown 강제 해제·선택 기능·종료 조건 축소는 하지 않는다.
