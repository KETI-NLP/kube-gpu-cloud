# v0.479 — 같은 Python owner로 whole CRI 분할 전송·원래 primary FD 연결

기준 `4750ddbcc3a06ec29b45ebdec72f2d7c85aed150`/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-kubelet-routed-v0479-2026-10-09.json).
기존 pilot/독립 설치457/image455/node471 보존·이번 코드 미배포다.

## 실제로 연결한 범위

v478의 Python 분류와 v477의 Go 원래 primary 전송을 같은 인증 ingress에 연결했다.
Go main의 명시 `--whole-original`은 기존 kubelet pidfd/channel/listener 외에 이미 연결된 nonblocking
primary STREAM FD와 별도로 보유한 원래 daemon pidfd를 상속받는다. path/PID 검색·connect·재연결0이다.
Python `OriginalKubeletFrontend`도 원래 `(socket, KernelProcessHandle)`만 빌려 검토·같은 sealed ELF에 전달한다.
새 CLI startup **v3**는 inherited primary FD/peer FD/identity/descriptor pin을 요구한다.
identity/boot/UID/GID·중복 FD·원래 stream/peer/nonblocking/inode를 writable S1 전에 검토한다.
v1 inherited/v2 first-listener profile과 기존 운영15개/V1 packet/dispatch/handle_once는 유지한다.
v3 inspect는 metadata-only이며 실제 FD/native/Ready 수용이 아니다.

원래 capless/NNP sealed spawn·exact kubelet process gate·Python creator/current/member guard를 재사용한다.
새 marker는 legacy marker와 다르다. 자동 mode 전환·환경 자격·source/provider/registry/key/journal/회계0이다.
same-owner scoped는 기존 `dispatch_selected`→전체 승인/current/Owned로 호출한다.
primary는 **처음 받은 raw**를 기존 whole relay에 전달·reserved metadata/header/trailer/status/retry 방지는 유지한다.
원래 parent pidfd와 authenticated kubelet stream도 primary IO 전후에 확인한다. 이 guard는 transport이지 allocation/fence 권위가 아니다.
borrowed primary/peer/kubelet/listener는 보존하고 child/launcher가 소유한 duplicate만 닫는다.

**공통 Status/list/image/stats/events view 통합은 잔여다.** merge 요청은 FailedPrecondition으로 거절한다.
unsupported/철회/scoped 거절을 primary로 내리지 않는다. 현재 Status의 primary metadata를 scoped health로 쓰지 않는다.
새 v3 entrypoint의 로컬 연결 수용이지 whole-route production 수용이 아니다.
RKE2/kubelet primary 설정·RuntimeClass를 변경하거나 불완전 경로를 실제 primary로 활성화하지 않았다.

## GPCRID02 — bounded framing과 불확실성

동결35개 method의 sorted path 인덱스·nonce16·code1·total4/offset4·magic8의33-byte header다.
한 chunk는16KiB·요청 최대16MiB·정확한 길이/순서/일정 chunk·동일 nonce/code/total을 확인한다.
빈 protobuf도 frame1개다. 마지막까지 받기 전 분류/효과0·unknown method는 Go에서 먼저 거절한다.
권한/ownership 판정은 framer가 아닌 기존 original classifier/dispatch다. scoped 승인/응답32KiB는 불변이다.
일반32KiB 초과를 처리한다고 scoped16MiB를 승인하지 않는다.

하나의 원래 IPC mutex에서 요청/응답을 완결해 동시 nonce를 섞지 않는다. primary native IO는 exchange 뒤 별도로 수행한다.
Go exchange는 request→reply 전체의70초 absolute 관측 한계다. Python receive/send도 각 transfer의 absolute70초다.
단순 fragment 수만큼 timeout을 갱신하지 않는다. 실제 native deadline/중앙 시간 제한은 기존 계약이다.
EINTR 관측은 최대8회로 같은 pending reply만 기다리고, 불확실 send/부분/순서/nonce/extra rights/EOF는 재발행0이다.
모든 받은 SCM_RIGHTS duplicate를 닫고 원래 caller FD는 보존한다. truncation/ancillary는 거절한다.
Go/Python lost latch는 **이 채널 재사용을 막는 metadata**뿐·새 journal/물리·정산·회수 상태가 아니다.
원래 native 이력과 기존 실행은 보존하며 새로운 helper/owner로 불확실 fragment를 인수하지 않는다.
같은 retained owner의 확인된 응답·worker 재시작은 기존 fresh 검토/원래 tuple을 재사용한다.

## 시험과 실패 기록

관련21파일 **703 수집/실행/통과**·신규46(분할16/연결15/CLI15)·단일 최종 고정 source·518.14초·fail/error/skip0이다.
포함 Go race2패키지 최상위29(helper1)/하위73·신규4/12·Python 수에 미가산이다.
전체510파일 **13,792 수집만/전수 실행0**·installed node pytest/DB 시험0·새 /tmp PG parent empty다.
Ruff/format8·scoped mypy5·gofmt4·Go vet2·동결 descriptor 검사 통과다. 실제 결과는 연결된 검증 JSON에 기록한다.
초기 **19pass/4fail**은 TEST가 current-check event를 native 효과로 센 가정·기존 unsupported/단계별 refusal 코드
기대값·transport를 잃고도 reply를 기대한 가정이었다. 효과 event와 원래 계약·graph-loss fixture로 보정했다.
보정23pass·확장44pass·parent guard/16MiB/철회/연결 경계31pass는 모두 최종 수에 미가산이다.
Ruff 초기 import/E701 진단은 format/검토로 보정·mypy owner Optional1개는 실제 start 뒤 assertion으로 보정했다.

실제 local sealed Go/Python/HTTP2/Unix/pidfd/caps/NNP·16MiB bytes·동시16·Go race/양 arch offline compile다.
new whole fixture의 original snapshot/중앙/source/native callback은 **TEST**다. 기존 실제 typed resolver 회귀도 별도로 포함한다.
CLI v3 custody/FD preflight는 실제 local이고 supervision 성공/실패/drain은 기존 **TEST** lifecycle ports다.
node kubelet/containerd/driver/GPU/독립 authority/비영 기존 중앙 정산 수용이 아니다.
이번 cluster/host/제품·보존35DB/GPU/source/자격/외부 network 접촉·변경0이다.

SQL/lock63·원본11/frozen45·old native64/legacy 본문/descriptor/central accounting/역사 signed raw/직전 private21 보존이다.
Go manifests와 기존 release/capsule/pair profile·frontend8 명시 pin 목록은 바꾸지 않는다.
새 helpers는 full package payload 범위지만 실제 current release inventory/pair/capsule 갱신·tamper 검증·배포는 잔여다.
앞으로 new-mode에 필요한 모든 module을 검증 범위에 넣되 역사적8개 contract를 조용히 확장하지 않는다.

## 다음 필수 작업

P1-O3: 원래 primary와 scoped의 공통 Status/list/image/stats/events를 통합한다.
scope 숨김/중복·short-ID/공통 image 충돌·양쪽 실패/철회·stream 순서/취소·경쟁/재시작·fallback0을 시험한다.
모든 필수 view와 lifecycle/current release inventory가 검증되기 전 actual primary를 변경하지 않는다.
current pair/capsule/full input·actual kubelet incarnation/effective route·두 architecture/CNI/NP를 수용한다.
node-global actual 현재 영향/backup/rollback 미준비·v475 Pod30/42는 과거 조회다. NET 추가 미답변/적용0이다.
same independent install actual GPU/독립 source/raw/head-ACK/current·철회/물리 반환→같은 사용자 LWS
비영 기존 중앙 usage/release·원장/Credit/claim·멀티노드→P2 공식 full offline/API·CLI·worker/복구→P3/RC·전체 회귀다.
source458 old455 자동 인수0·기존 pilot/Unknown/목표 유지·선택 기능/완료율·날짜 확정 없음·첫 배포판 미완료다.
