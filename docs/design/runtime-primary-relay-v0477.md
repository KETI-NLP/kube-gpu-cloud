# v0.477 — 기존 primary 전체 CRI 전송과 재전송 차단

기준 `b98c580805347bffe68788117334d29fe52c7ede`/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-primary-relay-v0477-2026-10-09.json).
기존 pilot/독립 설치457·image455/node471 보존·이번 코드 미배포다.

## 구현과 수용 경계

기존 frontend15개만으로 primary를 대체하면 일반 Pod/이미지/통계/Exec/events를 유지할 수 없다.
같은 Go 패키지에 원래 daemon으로 **전체 CRI35개(Runtime30/Image5)**를 전달하는 코드를 구현했다.
GetContainerEvents stream·raw protobuf·header/trailer/binary metadata·status code/details를 전달한다.
unary request1개만·여분 메시지/다른 서비스/debug/미정의 method는 원래 효과 전에 거절한다.
32개 동시 요청을 직렬화하지 않는다. 원래 status/NotFound/cancel을 물리·정산 권위로 쓰지 않는다.

**main/공식 Python startup/domain 선택에는 아직 연결되지 않았다.** TEST caller만 명시적으로
primary를 선택했다. 기존 운영15개/상속 계약은 그대로·자동 fallback0이다.
로컬 전송 구성요소 수용이지 실제 whole-route/복구/GPU 수용이 아니다.
다음에 scope/원래 ID/Unknown/Owned를 분리해야 하며 잘못된 scoped 요청을 primary로 보내면 안 된다.

## 기존 FD/custody와 재전송 경계

원래 connected nonblocking Unix STREAM FD와 독립 상속 원래 daemon pidfd만 받는다.
기존 creatorport의 exact process/UID/GID/SO_PEERPIDFD·현재 IO guard를 ClientConnection API로 재사용한다.
기존 custody 구현/서버 인증 본문은 보존·path/PID 검색·root fallback·새 source/provider/권위0이다.
own CLOEXEC duplicate만 닫고 원래 프로세스/차용 FD를 보존한다. blocking FD는 공유 flags 변경 전에 거절한다.
연결 상실 후 path 재연결/자동 재시작/재기준화0·정상 복구 계약은 다음 작업이다.

원래 [containerd defaults](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/defaults/defaults.go)의
16MiB 일반 메시지와 기존32KiB scoped 승인을 분리·scope 검증 완화0이다.
고정 [grpc stream](https://raw.githubusercontent.com/grpc/grpc-go/v1.78.0/stream.go)/
[options](https://raw.githubusercontent.com/grpc/grpc-go/v1.78.0/dialoptions.go)에서 DisableRetry만으로
transparent retry가 꺼지지 않음을 확인했다. stream Context로 요청 전 attempt를 고정·buffer0도 적용한다.
두 방지 수단을 제거한 private Go overlay는 실제 HTTP2 REFUSED_STREAM에 빈 요청 DATA/HEADERS가2회,
제품은1회다. 제품/시험 source를 바꾸지 않은 대조군이다. Context만 제거하고 buffer0을 유지한
초기 대조는 통과했으므로 실패 증거로 표시하지 않는다. native 거절/details·응답 유실/cancel·연결 상실은 자체 재발행0이다.
원문/자격은 전달만 하고 출력·새 journal/이력 저장하지 않는다. 중앙 usage/release·원장/Credit 불변이다.

## 실제 시험과 실패 기록

관련7파일 **175 수집/실행/통과**·신규 Python3·단일 최종 source·132.88초·fail/error/skip0이다.
포함된 Go race2패키지 최상위25(helper1)/하위61 통과·신규10/41·Python175에 미가산이다.
offline amd64/arm64 compile/ELF header만·실제 node 실행0이다.
전체505파일 **13,588 수집만/전수 실행0**·installed node pytest/DB 시험0·fresh /tmp PG parent empty다.
actual local Unix/HTTP2/pidfd·서버/domain 선택은 TEST·actual containerd/kubelet/GPU/fence/정산 수용 아님이다.

초기 Go는 TEST 소유 original duplicate를 server.Stop보다 늦게 닫아 idle handshake 정리가 지연됐다.
정확한 live TEST PID를 확인·SIGQUIT 스택/종료 후 TEST 정리 순서를 보정했다. 초기 일부 출력 잘림/시험 중
TEST 추가로 최종 수용에 미가산이다. 초기 Python3pass는 FD flags 검토 전 소스다.
그 뒤2pass/1fail은 긴 TMPDIR+Go TEST 이름의 Unix 경로 제한 오류였다. Go TEST TMPDIR만 /tmp로
보정하고 기존 시험 본문/제품 한계 보존·보정3pass도 최종175에 미가산이다.
Ruff/format1·gofmt3·Go vet2·동결 descriptor·설계/OpenAPI/diff 검토다.
SQL/lock63·원본11/frozen45·기존 native63/custody본문/Go manifests·기존 Python/시험/중앙 회계·signed 역사·직전 private28 보존이다.
보존35DB/제품DB·클러스터/host/GPU/source/자격/외부 network 접촉·변경0·비밀 출력/커밋0이다.

## 다음 개발·시험

P1-O3: 공식 인증 frontend/startup에 원래 primary FD custody·명시 domain 선택을 연결한다.
현재 중앙 member/handler·원래 ID·Unknown/Owned·공통 list/status/image/events를 분리·거절/철회/유실/owner loss의 primary 우회0을 시험한다.
이후 current release pair/capsule/full request·실제 kubelet incarnation/effective route·두 architecture/CNI/NP다.
node-global 실제 현재 영향/backup/rollback은 미준비·v475 Pod30/42는 과거 조회·이번 실제 조회/설정 변경0이다.
부분15-method primary 전환0·NET 추가 미답변/적용0·source458 old455 자동 인수0이다.
same-install actual GPU/독립 source/raw/head-ACK/current→같은 LWS 비영 기존 중앙 정산/claim·멀티노드→
same P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀가 남았다.
첫 배포판 미완료·목표 축소/선택 기능/새 회계/완료율·날짜 확정 없음이다.
