# v0.486 — 기존 whole owner의 공식 최초 listener 시작 경로

기준 `706399f4c3fc2184d914c1745301dfd56f2544a7`/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-kubelet-whole-resources-v0486-2026-10-09.json).
기존 pilot을 보존하는 독립 신규 설치 기준을 유지한다. 이번은 로컬 구현·회귀이며 실제 노드 재배포가 아니다.

## 필요한 결함과 최소 변경

v485에서 두 노드의 공식 offline 설치는 수용했지만 실행 daemon은 시작하지 않았다.
기존 startup v2는 첫 private listener를 만들고 scoped v1 FD만 내보낸다.
whole v3는 원래 primary 외에 수동으로 준비된 listener/kubelet FD도 요구했다.
같은 공식 시작 경로로 최초 whole listener를 준비할 연결이 없었다.

명시 startup **v4** `gpu-platform-original-kubelet-startup/v4`를 추가했다.
기존 `_Custody`, exact kernel identity/pidfd, `primary_pin`, private parent pin,
sealed ELF, atomic bind, original frontend/supervisor/Owned/중앙 회계를 그대로 사용한다.
새 observer/source/provider/registry/key/epoch/journal/회계기는 만들지 않았다.
native GPCRID05/동결 descriptor/SQL/lock/legacy release 계약은 그대로다.

| startup | 최초 listener 준비 | 이미 보유한 primary | 내보내는 기존 FD envelope |
| --- | --- | --- | --- |
| v1 | 없음 | 없음 | scoped inherited v1 |
| v2 | 있음 | 없음 | scoped inherited v1 |
| v3 | 없음 | 필수 | whole inherited v3 |
| v4 | 있음 | 필수 | whole inherited v3 |

v4는 정확히 `profile startup actor kubelet listener frontend primary`만 받는다.
`kubelet`은 `identity`만, `listener`는 `path parent_pin`만 받는다.
`primary`는 기존 v3와 같은 `fd peer_fd identity descriptor_pin`이다.
listener FD/socket pin/callback/authority 확장·동일 FD·bool FD·외부 신원은 거절한다.
parent는 actor 소유의 private0700·listener는 native daemon RPC와 다른 경로다.
actor/kubelet/peer의 원래 boot/UID/GID·peer와 kubelet의 구분은 유지한다.

## 실제 자원 순서와 보존

공식 `--serve-kubelet`은 원래 host entry/권한 심사와 custody 승인 후,
이미 연결된 원래 primary socket/peer pidfd의 **duplicate만** 보유한다.
기존 AF_UNIX/STREAM/connected/non-listener/O_NONBLOCK/SO_PEERCRED와
pidfd current identity/device/inode/mode를 확인한 뒤 첫 listener 준비에 전달한다.
primary path 검색·connect/reconnect·프로세스 discovery·flag 변경은 하지 않는다.

`OriginalKubeletResources`는 primary를 빌린다. primary pin 검사는 bind 전에 수행하며,
parent/exact declared kubelet/current sealed ELF/custody 검사를 거친 뒤 atomic bind한다.
기존 파일·디렉터리·symlink·socket에는 bind가 실패한다. unlink/rebind/adoption은 없다.
생성 listener0600/nonblocking·원래 socket/path/FD pin·kubelet pidfd를 현재성 tuple에 넣는다.
원래 primary pair/pin도 같은 tuple에 넣어 이후 current/inherited 때 다시 검사한다.
v4에서 v3로 내보내는 primary는 현재 보유한 원래 FD 번호이며 새 peer를 얻지 않는다.

예측 가능한 FD/신원/ELF/parent/custody 실패는 첫 writable S1 전에 거절한다.
이후 기존 supervisor의 prepare→same-owner frontend→whole handle 순서와
stop/close/thread drain→execution/runtime drain 순서를 재사용한다. eager native 실행은 없다.
drain 불확실성에는 원래 `_uncertain_originals`가 custody/자원/중앙 연결을 보존한다.
resources.close는 자신이 생성한 listener/kubelet duplicate만 닫고 빌린 primary는 닫지 않는다.
launcher는 자신이 보유한 primary duplicate만 닫는다. listener leaf는 정상·실패 모두 보존한다.
owner 종료 뒤 새 v4로 남은 leaf를 인수하지 않는다. 살아 있는 원래 owner의 기존 재시작 계약과 구분한다.

`--inspect-kubelet`은 closed shape의 metadata 확인뿐이다. 실제 FD/pidfd/bind/S1 IO를 하지 않으며
execution/physical release/settlement 권위는 false다. 숫자 FD/JSON/설치 hash는 살아 있는 권위가 아니다.

## 시험 수준과 실패 기록

관련12파일 **386 수집/실행/통과**·신규42·고정 source·397.02초·fail/error/skip0·기존 경고2다.
전체519파일 **14,119 수집만/전수 실행0**·이번 Go race/DB/installed node pytest0이다.
Ruff/format2·scoped mypy1·설계/OpenAPI/descriptor/diff를 검토했다. 원문은 연결한 검증 JSON에 기록한다.
신규42개: metadata-only1·bad primary/shape20·v3 FD export/borrow/restart leaf1·late change6·
경쟁 bind1·기존 inode4·원래 실제 peer 종료1·공식 supervision 실패/drain7·실제 Go full packet1이다.
기존 v1/v2/v3 및 frontend/routed/domain/ingress/query/Owned/startup/creator lease 회귀를 함께 실행한다.

실제 **로컬** Unix gRPC/연결된 socket·kernel pidfd·sealed Go·Python 같은 owner의 최초 listener다.
Version의 처음 받은 primary bytes를 그대로 보내고 scoped Run/Create/Start와 같은 owner의 worker
재시작을 수용한다. scoped 요청의 primary fallback/native 재실행이 없음을 확인한다.
domain snapshot/source/native/중앙 응답·supervisor lifecycle ports는 명시 **TEST**다.
실제 클러스터 source/allocation/fence/GPU/비영 중앙 정산이나 노드 전체 route 수용이 아니다.

초기 집중 시험37개는 36pass/1fail이었다. TEST의 tuple namespace와 canonical JSON의 list를
직접 비교한 기대값 문제로, 기존 canonical 동등 비교로 보정했다. 제품 guard는 낮추지 않았다.
초기 결과는 최종 통과에 합산하지 않고 private 로그/JUnit/source pin에 보존한다.
보존 재검사 출력의 같은 파일 재작성은 O_EXCL로 거절됐다. 기존 원문을 유지하고
동일 읽기 전용 검사를 새 review 출력에 기록했다. 제품·pytest 실패와 구분한다.
새 /tmp PG parent는 빈 상태이며 DB 시험·보존35DB 접촉0이다.

SQL001..062/uv.lock63·원본11/frozen45·native70·기존 중앙 회계/Unknown·원래 signed history와
직전 검증의 private130 SHA를 보존했다. 제품 변경1파일·신규 시험1파일이다.
이번 actual cluster/node/자격/GPU 접촉·primary/unit/RKE2/kubelet/containerd 설정 변경0이다.

## 다음 필수 개발·실제 시험

P1-O3: 변경된 전체 package source의 현재 pair/wheel/capsule·manifest와 source-execution binding을
검증한다. v485 노드 설치본은 이전 bytes이며 이번 v4를 배포했다고 표시하지 않는다.
source458의 old455 binding을 새 manifest로 자동 인수하거나 과거 Gap을 소급 증명하지 않는다.
실제 시점의 original kubelet/connected primary FD를 다시 hold해 공식 same-owner 시작과
실제 full packet·effective whole route/RuntimeClass handler·두 arch/CNI/NetworkPolicy를 수용한다.
node-global 변경이 필요하면 정확한 현재 영향·backup/rollback과 승인 권한을 대조한다.
기존 범위 재승인 질문이나 새 선택 기능으로 이 작업을 대체하지 않는다.

같은 독립 설치에서 지원 GPU/독립 allocation/fence/physical-return source·raw/archive/head-ACK/
재전송/current/철회→같은 사용자 LWS 비영 기존 usage/release·원장/Credit/claim·지원 멀티노드,
이후 P2 공식 full offline/API·CLI·worker/사용자/권한/실패·복구,
P3 지원/운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀를 완료해야 한다.
ACK/event/404/Pod/timeout/fixture를 물리 반환·fence·Unknown/예약/Credit/slot 해제 권위로 쓰지 않는다.
첫 배포판은 미완료이며 완료율·날짜를 확정하지 않는다.
