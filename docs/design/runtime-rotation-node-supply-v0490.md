# v0.490 — source rotation 지원 코드의 실제 양 node offline 설치

기준은 `955bb7e` / v0.489 / schema062다. 기존 pilot을 보존한 독립 신규 설치 수용 기준과
이미 승인된 격리 system namespace의 hostPID·Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·
read-only host root·RW exact `/var/lib/gpu-platform` 범위만 사용했다.
새 provider·회계·observer·SQL·dependency lock 변경은 없다.

## 계약과 실제 구현 적용

v489의 같은 source/new epoch material v2를 실제 target Python에서 사용할 수 있도록
기존 공식 whole builder·wheel·v6 capsule·installer 경로를 재사용했다.
기존 source는 old455 manifest에 묶여 있으므로 설치 metadata만으로 자동 인수하지 않는다.
현재 ELF6·제품 wheel7을 offline 재빌드하고 각 arch에 dependency wheel31·Python payload683·
native 입력38·GPCRID05 pair v3·artifact46을 묶었다. uv.lock export와 원래 pause 이미지를 대조했다.

workstation1/AMD와 spark-6bd6/ARM 각각 새 immutable prefix에 공식 installer를 한 번 실행했다:
`/var/lib/gpu-platform/runtime-pilot-12b282f8a74032e71581c2dfa9c7706c`.
실제 fresh Python은 startup v4·allocation/release material v2를 import·확인했다.
CLI27·전체683 payload·artifact hash/mode/owner·native version/config dump exit0·
FD 없는 frontend의 무출력 exit2 거절을 확인했다. daemon과 실제 source 등록은 실행하지 않았다.

## 현재성·보존·실패 경계

매 단계 current subject/cluster·namespace/node UID·boot·helper UID/container/image·제품4 UID/spec/Ready1을 대조했다.
hostNetwork/privileged/SA token/GPU request0·cached toolkit Never pull·256Mi emptyDir·전용 deny-all label policy다.
이 정책 metadata를 실제 CNI/NetworkPolicy enforcement 수용으로 표시하지 않는다.
기존 AMD capsule7/318파일/source35·ARM capsule3/137파일·원래 mount/pin/partial와 parent inode를 보존했다.
임시 Pod2·정책2는 알려진 UID 조건으로 정리하고 실제 부재를 GET-only로 확인했다.
정리 전후 installed readback은 동일하며 새 prefix2와 빈 stage leaf2는 보존했다.
기존 API/worker image455·source458·primary/RKE2/kubelet/containerd·Unknown/예약/Credit/slot·보존35DB 변경0이다.

실제 source key/token/epoch 교체·allocation/fence/deadline/physical 권위·GPU 반환·비영 정산은 이 증분의 수용이 아니다.
O_EXCL/private intent·각 terminal·원문 hash를 보존했으며 외부 설치 재진입0이다.
source 회전의 실패/CAS 경쟁/프로세스 종료/재시작은 아래 로컬 회귀로 재확인했으며 actual node 권위와 구분한다.

## 시험과 증거

관련17파일 **816 수집/실행/통과**, fail/error/skip0·경고2·379.22초다.
v489 material rotation56·v4 startup42·bundled Go TEST IO3은 816에 포함되며 별도 가산하지 않는다.
실제 local 파일·process loss·Unix/pidfd·새 `/tmp` PostgreSQL과 TEST 외부 source/native/HTTP ports를 구분한다.
PG fixture는 종료·parent empty다. 전체520파일 **14,177 수집만**, 전수 실행0이다.
이번 신규 pytest0·Go race0·installed node pytest0·actual GPU/비영 정산0이다.
제품/scripts/tests1432·native70·SQL/lock63·원본11·frozen45·서명 이력과 직전 private20 SHA를 보존했다.
원문은 private `/tmp/gp490.RAGhJKxv`(부모700/기록600)에 보존하고
[공개 검증](../evidence/runtime-rotation-node-supply-v0490-2026-10-09.json)에 경로·SHA·크기를 고정한다.

## 다음 필수 개발·시험

1. 기존 같은 source ID 네 개의 v2 새 epoch/key/token을 현재 설치 manifest에 공식 중앙 CAS/current로 연결한다.
   기존 선언·키·token·outbox·원문·Gap은 보존하고 replay·old token 거절·현재 public 등록·중앙 불변 이력을 검증한다.
   이번 supply/설치 또는 v488 scope 회수 완료를 다시 다음 작업으로 반복하지 않는다.
2. 같은 project의 정상 현재 scope·fresh held original FD·공식 actual startup/full packet·whole route/RuntimeClass handler·
   양 arch CNI/NP와 당시 host 영향/backup/rollback을 대조한다. 추가 SETPCAP/NET 적용은 이 증분에서0이다.
3. same-install 실제 GPU·독립 raw/archive/head-ACK/재전송/current/철회·물리 반환→
   같은 사용자 LWS 비영 기존 usage/release·원장/Credit/claim·지원 멀티노드를 수용한다.
4. 같은 설치의 P2 API/CLI/worker 사용자·권한/거절/철회/복구→P3 운영/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전체 회귀다.

첫 배포판은 미완료다. 공급/설치/fixture/ACK/Pod/404/timeout을 실행·fence·GPU 반환 또는 Unknown 해제 권위로 사용하지 않는다.
선택 기능·목표 축소·근거 없는 완료율/완성 날짜는 추가하지 않는다.
