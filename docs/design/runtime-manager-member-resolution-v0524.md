# v0.524 — 원래 manager와 현재 member 해석 연결

기준 `240ba3a` / v0.523 / schema062. [검증](../evidence/runtime-manager-member-resolution-v0524-2026-10-11.json).
P1-O3 첫 기동의 실제 입력 연결에 필요한 구현 증분이다. 첫 배포판·실제 GPU 수용 완료가 아니다.

## 원인과 변경

v517의 공식 whole 명령은 실제 group/Pod selector를 기존 중앙에서 해석하지만,
v522 부모 manager는 이미 해석된 execution만 받아 `inputs()`에서 미해석 입력을 거절했다.
부모 호출자가 binding·attempt·generation·시간을 다시 조립하거나 별도 해석 호출을 해야 했다.
`OriginalKubeletManager`가 같은 `resolve_startup`을 직접 사용하도록 연결했다.
새 API·CLI·dispatcher·상태 권위·journal·회계기·SQL은 추가하지 않는다.

부모는 승인된 host view에 이미 진입하고 **완전한 현재 SELF**를 승인한 상태여야 한다.
닫힌 whole-v4 외부 입력, 원래 custody/current, 실제 kubelet handle, 원래 primary peer를 먼저 확인한다.
맞지 않으면 operator/Kubernetes credential 보존이나 중앙 조회를 시작하지 않는다.
미해석 execution은 기존 prelude가 같은 private 설정·credential/CA와 원래 SELF pidfd를 유지하며 해석한다.
중앙의 기존 operator-only 현재 심사→같은 Pod/LWS/Node/RuntimeClass graph→중앙 preparation 재확인→graph 재확인을 그대로 사용한다.
조회 뒤 custody와 같은 원래 primary 객체를 다시 대조하고 기존 closed execution/first-input 검사를 수행한다.
legacy bound 입력은 중앙 해석 없이 기존 검사를 계속한다.

해석 결과는 부모 frame의 detached 입력이다. 원래 private 파일을 덮어쓰거나 signed S1/creator/이력을 수정하지 않는다.
자식은 한 번 해석된 입력과 원래 FD를 받아 기존 공식 first serve/publication/native/current 경로를 실행한다.
현재 권한 조회를 native allocation/fence 권한·readiness lease로 해석하지 않는다.
실제 Pod UID를 합성하지 않고, image/device/driver/source/native/opaque 정책을 중앙 결과나 들어온 Run으로 승인하지 않는다.
지연·철회·Stop·generation/시간 변화는 기존 효과 직전 심사에서 다시 검사한다.
읽기 전용 해석 실패는 listener/child/S1을 만들지 않는다. 기존 first-attempt latch·ACK 유실·Unknown 무재전송은 유지한다.

## 실제 읽기 검증과 영향

같은 승인 대상에서 owner/cluster·양 노드 UID/boot·기존 helper와 독립 제품 image523/Ready·Secret UID를 재확인했다.
workstation1 기존 read-only host helper로 원래 kubelet ELF/argv SHA·start ticks,
고정 kubelet.conf.d inode/기존 defaults inode·bytes SHA·99 leaf 부재를 확인했다.
PID 탐색 결과는 진단일 뿐 execution authority가 아니다. 효과에는 새로 독립 보유한 원래 kernel FD가 필요하다.
같은 RO helper로 기존 설치 capsule10의 전체 파일 SHA/mode, source/material119의 SHA/mode,
원래 host parent·link-pin mount·defaults inode/bytes·route leaf 부재·비어 있는 기존 stage mountpoint도 확인했다.
이는 기존 입력 보존 확인이며 현재 source 권한 조회·allocation/fence grant나 새 prefix 설치가 아니다.
현재 GET 권한과 kubelet configz의 endpoint는 `unix:///run/k3s/containerd/containerd.sock`이다.
configz의 featureGates 미표시만으로 false를 추정하지 않았다.
같은 원래 ELF를 보유한 FD로 `--help`만 실행해 EventedPLEG 컴파일 기본값 false를 확인했고,
원래 실행 argv에 feature-gates override가 없음을 전후 ELF/argv/start-ticks 비교로 확인했다.
이는 현재 unary Owned 경로의 feature 호환성 확인이지 실제 whole endpoint/GPU 기동 증거가 아니다.
효과 직전에는 현재 configz/인자/원래 객체를 다시 확인해야 한다.

같은 installed TLS API/CLI의 사용자/운영자 신원, Draft revision1/placement1,
Ready scope revision5·원래 만료 `2026-10-11T15:08:20.940314Z`, policy2/Credit 금액은 유지됐다.
만료 연장·source CAS·새 group/예약/dispatch·host 설정 변경·원래 kubelet signal·GPU·수동 DB 접속0이다.
보존35DB/기존 pilot DB를 접속·기동·migrate하지 않았다. 독립 제품 API의 정상 읽기 경로와 수동 SQL 연결을 구분한다.

## 시험과 증거 수준

신규16은 실제 로컬 private 파일/Unix/pidfd·isolated 제품 자식/SCM_RIGHTS와 기존 TEST 중앙/member graph를 연결한다.
manager 연결의 opaque/native/Pod/중앙 긍정은 TEST다. 별도 중앙 API 심사는 새 /tmp PostgreSQL로 실행한다.
실제 unprivileged native preflight는 첫 writable S1 전에 거절한다.
32 first-start 경쟁/단일 해석·publication, 원래 입력/정책 보존, 외부 profile/SELF/kubelet/primary 거절,
Pod 교체/404·철회·응답 유실·설정/token 교체·해석 후 세 credential/CA 교체·새 reader의 현재 재검사를 다룬다.
초기31 실행은30 통과/1 실패였다. TEST mapping의 tuple/list를 raw Python equality로 비교한 오류다.
동일 canonical bytes로 비교하도록 TEST 기대만 보정했고 제품 policy/guard를 약화하지 않았다.
집중31 최종 통과는 최종 관련 회귀에 중복 합산하지 않는다.
최종 관련17파일 **602 수집/실행/통과**, fail/error/skip0·경고2·806.19초다.
동일 final source·고유 사례·collection/JUnit nodeid602 exact를 대조했고 새 /tmp PG는 종료·제거·프로세스 잔존0이다.
전체547파일 **15,054 수집만/전수 실행0**이다. 전체 수집을 전체 통과로 보고하지 않는다.
source1475 중 manager/test2만 변경·기존1473/native70·SQL/lock63·원본11/frozen45·signed history·직전private164를 보존했다.

## 다음 필수 작업

실제 installed image는523이다. 개발524 연결·새 whole host prefix/manager native 기동은 아직 미설치다.
actual group/Pod selector와 독립 opaque/native 입력·같은 capsule/source·원래 manager FD 수명을 한 실행으로 연결한다.
입력 준비 없이 새 group/Unknown을 만들거나 fixture UID/들어온 Run을 권위로 채택하지 않는다.
완료 image import/제품 rollout·standalone helper를 대체 작업으로 반복하지 않는다.
같은 승인 범위에서 효과 직전 현재 scope/UID/boot/권한/feature/영향 검사→workstation1 checked first whole/조건부 원복·Owned endpoint 복구다.
양 arch CNI/NetworkPolicy·지원 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 정산/멀티노드가 남는다.
그 뒤 같은 P2 offline 설치/API·CLI·worker 사용자/복구→P3 운영/runbook/RC/최종 전수 실행으로 끝낸다.
동일 승인 재질문·Unknown 강제 해제·중복 회계기·선택 기능·첫 배포판 종료 조건 축소는 없다.
