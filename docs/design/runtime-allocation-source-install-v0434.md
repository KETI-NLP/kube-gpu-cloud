# v0.434 최초 빈 source 공급과 인증 공개 등록 조회

기준 `e8cd7cb7b14ffdf99602c82af3e7e22d09d5c198`/schema062.
[검증](../evidence/runtime-allocation-source-install-v0434-2026-10-08.json)을 따른다.

## 최초 설치와 복구의 분리

기존 RuntimeAllocationSource는 원래 pin/등록/키/SQLite만 create=False로 여는 것이 맞다.
실제 host에는 runtime-custody가 없고, 준비할 빈 source를 만드는 공식 FIRST 경로가 없었다.
새 `gpu-platform-runtime-allocation-source-initialize/v1`은 명시 최초 빈 source 공급만 한다.
기존 AllocationOutbox schema·서명/원문/ACK·중앙 auth/revocation을 재사용한다.
새 회계기/상태 권위·등록/키 생성·source 회전·allocation snapshot/session head 생성은 없다.
원래 signed first/restore runtime bootstrap은 변경하지 않는다. FIRST 결과는 그 증거가 아니다.

입력은 `profile,parent,parent_pin,source`뿐이다. source는 기존 v1 policy에서 directory_pin만 아직 없다.
공통 순수 validation을 공유하되 기존 loader의 inputs/constructor는 항상 실제 directory_pin을 요구한다.
32KiB·owner-only config·canonical path·기존 parent pin(0700/0711/0755)·등록 digest·32byte 기존 키/공개키 일치를 검사한다.
leaf는 `allocation-source-<source UUID hex>-<epoch UUID hex>`로 고정하며 parent의 직접 자식만 허용한다.
token/CA·선택 literal TLS는 기존 AuthorityRemote를 사용한다. 임의 callback/provider나 ambient 자격은 없다.
키·token 원문을 출력/복사/재생성하지 않으며, 기존 공급 경로가 지속 가능한 자격 수명을 책임진다.

같은 source 자격으로 중앙 현재 공개 등록 원문/digest를 읽고 정확히 대조한다.
catalog는 완전히 비어야 한다. 중앙 세션이 있으면 lost root를 새 root로 재구성하지 않는다.
parent를 held FD와 현재 pathname에서 확인한 뒤 atomic mkdir로 단 한 창조자만 새 root를 만든다.
기존/부분 directory를 create=True로 열지 않는다. 전체 source engine·원래 schema는 그대로다.
SQLite/디렉터리를 fsync하고 중앙 등록/catalog·키/등록/token·parent/leaf pathname pin을 다시 확인한다.
기존 loader로 빈 outbox를 열어 검증한 뒤 canonical source.json을 O_EXCL/nofollow/fsync로 쓴다.
source.json에는 기존 profile/session/transport와 새 실제 pin만 있다. 이 파일 자체가 signed custody가 되지 않는다.
결과는 hash/pin/source/epoch/session·retained0/ACK0·pending만 출력하며 세 권위 flag는 false다.

같은 uid/root의 협력 설치자 경계다. root 공격자에 대한 격리나 중앙 distributed provisioning lease를 만들지 않는다.
중앙 조회는 시점 관측이지 launch lease가 아니다. 실제 실행은 기존 current central/native·원래 owner/signed custody를 계속 요구한다.
응답 유실/철회/경로 교체/fsync 실패/프로세스 종료 이후 partial root/file은 삭제·채택·수리·덮어쓰지 않는다.
initialize 두 번째 호출은 항상 거절한다. 기존 원문을 열고 복구하는 것은 원래 loader/서명 bootstrap의 영역이다.

정식 명령은 `python -I -B -m gpu_platform_agent.runtime_allocation_source_install --initialize PRIVATE_CONFIG`다.
실패는 닫힌 code 하나만 stderr에 출력한다. source.json과 result hash를 원래 운영 설치 기록에 보존한다.
가짜 첫 allocation/ACK/원래 Gap 지우기·Unknown/Credit/slot 해제·tenant/project 우회는 없다.

## 중앙 공개 등록 조회

GET `/internal/v1/allocation-authority-registration`과 release 대응 경로를 추가했다.
기존 authenticate/revoke lock으로 인증한 source의 현재 공개 registration과 digest만 반환한다.
사용자/운영자 token·다른/폐기/회전 전 source 자격은 이 경로에 대한 권한이 아니다.
private key/token hash/tenant/project 내부 값은 반환하지 않는다. 회계/반환/실행 flag는 모두 false다.
등록/철회 CAS·현재 admin/project 검사·멱등·불변 이력·원자 감사/회계 경로는 변경하지 않았다.
OpenAPI는 신규 GET2와 기존 구현의 snapshot 누락 runtime 경로3/schema4를 동기화했다.
기존 공개 경로 변경/삭제0·SQL001..062와 uv.lock 변경0이다.

## 실제 실행한 로컬 시험

고정1,319·관련13파일 source/새 offline7제품31의존성 prefix 각각 **481 수집/실행/통과**·신규41 양쪽 통과다.
원래4 Popen씩 terminal/JUnit·143.360/127.951초·실패/오류/skip0이다.
신규 시험은 실제 /tmp file/SQLite·loopback TLS·새 /tmp PostgreSQL/API/UoW·정식 CLI child를 사용한다.
현재 auth·회전/철회·키/등록/token/parent/leaf 변동·16 창조자 경쟁·fsync 실패4·원래 process exit73 뒤 재시작 거절을 검증했다.
빈 source의 원래 loader reopen·immutable partial·기존 중앙 snapshot의 lost-root 거절을 확인했다.
중앙 등록/장치/allocation 양성은 TEST이며 actual pilot allocation/fence/GPU/정산으로 승격하지 않는다.
기존 outbox/head/ACK/publisher·signed bootstrap/provision·권한/부분 이력/Unknown/경쟁/재시작 회귀를 함께 실행했다.
raw 사례 ID478은 양쪽 같고, 기존 import-time random UUID3만 알려진 테스트명/field별로 정규화해481 일치를 확인했다.
원래 양쪽 UUID 차이는 공개 검증과 JUnit에 보존했다. 신규41 raw ID는 모두 같다.
636payload/module371·별도 -I import·Ruff/format1,155/mypy560·OpenAPI·보호63/11/45/native62/history·v433 private147 통과다.
TEST dependency/peer bridge는 남고 공식 all-child wheel-only 사용자 여정은 아직 아니다.
전체459파일 **11,702는 수집만**·전체 실행/통과0이다.
예비71/72의 random group FK 실패는 TEST group을 기존 intake 계약에 맞췄다. 예비40+CLI1은 최종 수에 합산하지 않는다.

## 실제 pilot 확인과 남은 수용

현재 같은 cluster/두 node UID·boot/Ready·subject/namespace/API350를 읽기 전용 대조했다.
기존 helper RO host root에서 custody 부재·원래 install44/mount4635/pin을 확인했다.
product UID10001에서 설치된 authority transport 원문 hash가 image350 기준과 같고 새 GET route가 없음을 확인했다.
DB/config/token을 읽지 않았고 source/key/outbox/S1/GPU·host/resource·API/worker/DB/RBAC 변경0이다.
보존35/managed PostgreSQL 접촉0·기존 Unknown/Credit/slot/source 불변이다.
새636 capsule은 로컬 준비만 했으며 실제 host에 설치/기동하지 않았다.

다음 같은 actual API 보정 배포·original 등록/키 공급→FIRST source→원래 signed first/restore custody→적격 user LWS다.
현재 권한·original RPC/native/central에서 최초 실행·응답 유실·worker 재시작·drain을 검증한다.
이어서 actual GPU/whole-owner 소실·독립 fence·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드/진척·ETA다.
same P2 offline 분리 DB/API/CLI/worker 여정→P3 배포·장애·복구/RC·최종 전체 회귀가 첫 배포판 종료 조건이다.
첫 배포판 미완료·동일 승인 재질문 없음·CNI NET_ADMIN/NET_RAW 확대 해석 없음이다.
