# v0.673 — 양성 free 경계의 세대 안전한 관측 보정

기준 `8d71f97` / 개발 v0.673 / schema062. 제품 source7b63306/image657은 그대로다.
[최종 실제·LOCAL 증거](../evidence/rm-positive-free-correction-v0673-2026-10-16.json). 첫 팀 배포판·사용자 GPU/물리 반환·중앙 비영 정산은 미완료다.

## 원인과 보정 범위

[v672 원래 publication/typed free 연결](rm-publication-generation-v0672.md)은 실패 뒤 조회된 OS
행의 원래 생성 세대가 이미 public RW free 복귀와 연결됨을 보였다. 같은 고정 binary의 free는
kfree/vfree로 이어져 os_free_mem 심볼을 통과하지 않았다. 이 차이를 이전 오류 삭제/무조건
key 제거로 통과시키지 않고 **별도 명시적 보정 profile**에서 실제 공개 free 복귀에 반영한다.
기본36+OS 오류4+v672 세대8, 총48 bytecode SHA와 과거 실제 거절/원문은 그대로 보존한다.

`correct_rw_lifecycle=True`는 기존 OS 오류 관측을 요구하고 v672 진단 옵션과 혼합을 거절한다.
기존 generator·typed 공개 인자/반환·cgroup 선택·현재 권한·프로그램/link 검증·FD 소유/정리를
재사용한다. 기존 `_compiled_profile/_loaded_profile`의 고정 module SHA/build-id/srcversion과
현재성 검사는 유지된다. 같은 검증 build 밖의 free 경로를 추정해 일반화하지 않는다.

새 raw profile은 `runtime-target-rm-positive-free-generations/v1`이다. v672의 원래 OS profile을
다른 의미로 바꾸거나 과거 pending/errors5/3을 소급0으로 수정하지 않는다. 새 source/key/S1·
물리 issuer·ALL fallback·usage/release/원장/Credit/SQL·회계기 변경0이다. 이 코드는 관측 metadata의
수명 보정이지 GPU allocation/fence 권위가 아니다. host-heap-zero를 새로운 제품 gate로 만들지 않는다.

## 세대 CAS·보존 이력 계약

master map의 key는 private 주소이고 value는 **세대와 typed 표식/상태를 묶은 단일64-bit word**다.
원래 성공 publication의 단회 token은 atomic FETCH_ADD로 예약하고1024개 이내로 제한한다.
OS→RW 연결은 같은 원래 생성 frame/depth1/빈 pair 슬롯·동일 공개 output을 요구한다.
이 값/주소·kernel/private 구조·PID/FD는 보고하지 않는다.

| 관측 단계 | 원자 조건/효과 | 보존 이력 |
| --- | --- | --- |
| 새 세대 시도 | 새 token 예약·이력 slot0→1 CAS | identity/address/initial stamp를 한 번만 기록 |
| 최초 주소 publication | BPF_NOEXIST만 | 성공 stage bit 추가·실패 시 시도/오류 보존 |
| 이전 주소 재사용 | 이전 세대 phase3와 그 세대의 양성 terminal 이력 확인 후 전체 word CAS | 과거 row는 덮어쓰지 않고 새 token row 추가 |
| free 진입 | 같은 세대/type의 live1→free2 CAS·원래 free frame에 stamp 결박 | entry bit만 추가·반환 완료 아님 |
| free 복귀 | **원래 free-entry stamp**의2→3 CAS | terminal bit 추가·OS/RW 관측 counter 반영 |

일반 OS free와 고정 public RW free는 같은 master/이력을 쓴다. RW 종료는 원래 RW entry/return과
OS 수명 counter 양쪽에 반영한다. 새 회계나 물리 반환 사실을 만들지 않는다. 여러 actor가 같은
live/free-inflight 세대를 재사용하거나 CAS에서 패배하면 오류를 latch하고 재시도/현재 행 채택을
하지 않는다. 과거 free 복귀가 새 세대 행을 종료할 수 없다. free 진입만·timeout·부재는 phase3이 아니다.

key 삭제/BPF_ANY/lookup→delete/rollback은 없다. 신원 필드는 write-once이고 stage는 관측된 bit를
추가하는 CAS만 한다. 실패한 publication 시도와 원래 오류/frame도 남는다. 이미 양성 종료된
retired 행의 외부 free는 live 세대로 재채택하지 않는다. 원래 observer를 잃은 새 빈 map은 이전
수명/연속성을 승계하지 않는다. 장기/실제 대상 owner 상실·원래 pin 복구 수용은 별도다.

보존 소비자는 token 순서·각 history의 exact 신원/종류/stage·같은 주소의 모든 과거 세대가
양성 종료됐는지·최신 master stamp·OS/RW counter·현재성/전후 안정성을 대조한다. 합계0만으로
통과시키지 않는다. 미완료 시도/누락/변경/불일치는 거절하고 원문을 보존한다. 명시적 보정 probe는
이 이력이 검증돼야 하며 기존 errors0/entry-return/coverage·자기 root/FD 정리 guard도 그대로다.

## 실제 실행과 효과 경계

같은 승인 namespace/node/helper UID·boot·현재 exec 권한·RO host mount·Ready4/원래 DB UID,
kernel7.0.0-1019-nvidia/driver580.178.04/module SHA/build-id/srcversion/public ftrace10을 확인했다.
v672와 **동일92 transient FD/24 공개 hook**, 새 symbol/host 파일/상주 observer/Pod/RBAC/mount/
OS/제품/DB 변경0이다. 기존 map 소유권을 재사용하며 master1024×8·history1025×24·counter1×8·
OS/RW thread 각64×32·sidecar64×24로 한정한다. 자기16KiB NONCONTIGUOUS NO_MAP·부모 root2/
원래 child root1/import1·수신FD 먼저 close·정상/SIGKILL 두 순차 실행이다. GPU VA/연산/reset0이다.

| 최종 실제 자기 실행 | 생성/free 진입/free 복귀 | 오류/미종료 | 보존 주소/이전 세대 | 결과 |
| --- | --- | --- | --- | --- |
| 정상 child 종료 | 175/175/175 | 0/0 | 85/90 | terminal0·component 균형 |
| 원래 child SIGKILL | 174/174/174 | 0/0 | 79/95 | terminal0·component 균형 |

각 public RW 생성/free2·오류0, 일반 OS 양성 free173/172와 이력이 일치한다. 마지막 부모 FD 종료
당시에는 child import가 계속 page1/DMA2를 보유했다. **child 종료 뒤** 같은 import release1/
page free1/unmap2·exact backing link1/unlinked imported SGT1을 확인했다. 종료 확인만을 반환으로
쓰지 않는다. 24hook 누락/recursion0·각92 trace FD/export2FD/child/socket/pidfd 정리다.

각24 module SHA는 최종 source와 일치한다. 처음 읽기 전용 preflight 때의 sampler profile 이름
변경 전 source는 별도 보존했다. GPU/BPF 효과0인 preflight를 최종 native 동작 수용으로 쓰지 않는다.
고정 binary의 static free 경계는 v663 근거와 같은 module SHA를 재대조한 것이며 이번에
disassembly를 재실행한 것은 아니다. 과거 v672의 errors5/3·terminal1 원문/해시도 그대로다.

이번 수용은 **이 원래 자기 참조 실험의 관측 완결**이다. preexisting/pool/deferred/peer/전체 target,
실제 사용자 GPU 계산·원래 S1/end/fence/완전 host FD-VMA·중앙 비영 정산 수용은 아니다.
모든 물리/실행/회계 권위는 false이고 제품 image657/ARM 설치를 새로 수용했다고 표시하지 않는다.

## 최종 시험·보존과 다음

관련36파일 **2421 수집/2421 실행/2421 통과·신규122**·경고 총17회(8 shard)·실패/오류/skip0·collection/JUnit exact·source1670 전후SHA 일치/기존1663 불변·전체0다.
신규122는 일반/typed 양성 복귀·주소 재사용·불변 이전 세대·겹침/진입만/늦은 복귀·CAS 패배·
실패 시도/오류 latch·빈 재시작·history 변경/누락/합계 drift·closed 입력/CFG/48 기존SHA·
정확한 TEST setup58곳의 실패/32FD 단회 정리·원래 probe 거절/정리와 미검증 history 거절을 검증한다.
실재하지 않는 TEST syscall59..64 오류 주입 기대를 port의 실제58개와 대조해 보정한 예비 결과는
합산하지 않는다. 합성 성공과 위 실제 두 component 수용은 분리한다. RC source 고정 뒤 전체
프로젝트 회귀는 남으며 이번 전체 수집/실행/통과0이다. 정적7개 명령/exit는 증거에 기록한다.

사후 같은 설치 Ready4/restart0/runtime15 SHA·공식 사용자 TLS GET·원래 Secret non-release/PVC/
DB UID/node boot/helper·Unknown180µC/Credit 차단/예약active·meter source0/report없음/
releasefalse를 확인했다. 보존35DB·운영 SQL 접촉0·로컬 DB는 새 /tmp만, SQL001..062/uv.lock/
원본11/동결45/역사적 서명/민감 dump/oldGap을 보존한다. 첫 배포판은 미완료다.

다음 **P1-O3/R2:** 보정된 세대/history를 기존 OriginalTargetDriverLifecycle·actor/pins·원래 S1 capture에 연결하고 지원 target의 shared/import/export/preexisting/pool/deferred 완전성과 owner 상실/경쟁/재시작을 검증한다. 단순 자기 귀속 실험 반복이나 component 균형의 물리 권위 승격0이다. 같은 원래 current/end/fence/완전 host FD-VMA→실제 공식 user GPU/raw/archive/headACK/기존 중앙 비영 정산·다중노드→같은P2/P3/RC·고정 source 전수로 진행하며 oldGap/Unknown 소급 해제0다.
