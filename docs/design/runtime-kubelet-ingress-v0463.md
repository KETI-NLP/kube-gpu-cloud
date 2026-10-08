# v0.463 — 사전 고정 kubelet 진입점과 같은 원래 실행 연결

기준 `7ef8c42c86b21849afeaec5865cbf3a6beb09f2a`/schema062.
[검증](../evidence/runtime-kubelet-ingress-v0463-2026-10-08.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md).
기존 pilot 보존·독립 설치457 내부 P1→P2→P3 수용 기준을 유지한다. 실제 image/node455는 미재배포다.

## 연결 계약과 구현

기존 private daemon의 원래 Python creator gate를 kubelet/root UID 허용으로 완화하지 않는다.
새 Go `internal/kubeletbridge`는 설치자가 연결 전에 고정해 넘긴 **원래 kubelet pidfd**와
상속 Unix listener를 기존 `creatorport`로 인증한다. 같은 UID의 다른 프로세스는 거절한다.
여기서 ingress kubelet 신원과 private daemon의 Python creator 신원은 별개의 역할이다.

Go→Python은 원래 creator가 만든 상속 SOCK_SEQPACKET socketpair다. Go는 원래 부모
SO_PEERCRED/SO_PEERPIDFD의 생존을 검사한다. Python `OriginalKubeletIngress`는 원래
kubelet/helper KernelProcessHandle·Go ELF SHA·부모/cgroup/namespace/boot/uid/gid와
socket inode/peer를 재검사한다. 실행 조정기의 prepared 단계에서 한 번만 bind/retain하며
동시 constructor·실패 후 교체·첫 요청 enrollment는 허용하지 않는다.
런처/capability/NNP 설치 수용을 이번 시험으로 주장하지 않는다.

HTTP/2의 정확한 CRI protobuf bytes를 전달하고 기존 same-owner
`run_sandbox`/`create_container`/`start_container`만 호출한다.
사전 고정된 요청/template·원래 Pod/member/lease/source/current 검사를 재사용하며
32KiB 한계·unary extra message·unsupported method·ancillary/truncation·nonce/status를 검사한다.
낯선 요청은 원래 실행 전에 거절하고 정당한 시도를 소모하지 않는다.
새 allocator/source/key/journal/observer/accountant/SQL/provider는 없다.

원래 RPC가 성공·검증된 뒤에만 CRI response를 같은 객체에 보존한다. 원래 source/권한/
native/current와 원래 RPC를 재검사해 확정 metadata를 반환할 수 있지만 native RPC는 다시 발행하지 않는다.
원래 실행 응답 자체가 유실되면 기존 failed latch/Unknown을 유지한다. Go transport 오류/변조는
lost latch이며 재접속으로 그 포트에서 실행을 재발행하지 않는다.
client deadline은 실행 deadline이나 cancel/release 권위가 아니다.
응답 CID/빈 Start response는 Ready·GPU allocation/fence·물리 반환·정산 증거가 아니다.

metadata worker restart는 같은 ingress/원래 handles/cache를 유지한다. whole-owner loss는
기존 signed Owned 복구 경로이며 ID/cache로 실행을 다시 만들지 않는다.
close는 같은 ingress 잠금의 완료를 기다리고 채널만 닫는다. borrowed pidfds/native/source/
예약/Credit/호출 slot을 해제하지 않는다. 기존 중앙 usage/release·원장·Credit/CAS/감사는 변경하지 않는다.

## 발견한 신호 중단 결함과 보정

중간283 pass 뒤 확장284 실행에서283 pass/1 fail이 발생했다. Python은 확정 원래 결과를
보냈지만 client deadline 또는 Unavailable이 관측됐다. 5→10초 관측 시간 변경만으로 해결되지 않았다.
별도 original TEST helper stack와 strace를 보존했다. `polltrace.431136`의 응답 이후
`ppoll(original pidfd, timeout=0)`가 Go SIGURG에서 ERESTARTNOHAND로 중단됐고 응답이 전달되지 않았다.
이를 timeout/신원 상실/실행 유실로 뭉뚱그리지 않는다.

기존 `creatorport.livePID`와 새 ingress 부모 검사에서 **같은 FD의 side-effect-free poll만**
EINTR일 때 최대8회 재검사한다. dead/reused/invalid FD·다른 오류·지속 중단은 여전히 거절한다.
typed pidfd/현재 PID/SO_PEERPIDFD/ELF·source gate를 완화하지 않는다. Send/native RPC 재시도는 추가하지 않는다.
확장 동시 시험에서 남은 reply 관측 실패를 발견해 같은 pending nonce/FD의 Recvmsg가 EINTR이고
bytes/rights를 수신하지 않은 경우만 최대8회 계속 관측한다. 원래 절대70초 관측 한계는 연장하지 않는다.
수신 bytes/rights가 있거나 다른 오류이면 재관측하지 않는다. command Send/원래 native는 다시 호출하지 않는다.
기존 native62 중 custody 구현/시험2개를 수정했고60개·go.mod/go.sum은 불변, 새 Go 구현/시험2개다.

## 최종 시험·증거 수준

신규50·관련7파일288 수집/실행/통과·fail/error/skip0·경고2다. 독립 TEST 실행5회의
Run/Create/Start→worker restart→확정 응답 재조회·외부 같은 UID/원래 process loss·source 철회·
원래 응답 유실3단계·nonce/wire/rights/한계/변조·32 Python 경쟁·32 실제 HTTP/2 경쟁·
bind 경쟁·close 대기·client 응답 유실을 검증했다.
Go `test -race -count=1 -json ./creatorport ./internal/kubeletbridge`는 두 package 최상위14
(그중 helper-only1)·그 아래 pidfd 신호 관측6/reply 관측7 subcase 통과다.
바이너리의 실제 gRPC/Unix/kernel IO는 Python 시험에서 실행했다. pytest 수와 합산하지 않는다.

전체486파일13,069는 수집만/실행0·installed pytest0이다. Ruff/format3·mypy2·gofmt4 통과다.
원래 setup mapping/ELF 권한 오류·4pass/1fail·39/283 중간pass·283pass/1fail·diagnostic failures·
잘못된 관련 파일명으로 수집 전 exit4·offline cache 미지정19setup error/268pass/동시1fail·
umask077의 기존0755 image fixture286pass/2setup error를 최종에 합산하지 않는다.
최종 프로세스 umask022/로그0600/부모0700이며 이미지 gate는 완화하지 않았다. 모든 로그/JUnit/stack/trace는
private `/tmp/gp463.csFU6lwp`에 보존하며 공개 증거는 파일/hash만 연결한다.

실제 개발 호스트 Go/Unix/HTTP2/pidfd와 명시 TEST kubelet·실행/source/native 포트를 구분한다.
이번 실제 cluster/host 설치/DB/GPU/source/key/자격 접촉·변경0·PostgreSQL 필요 없음·보존35DB0이다.
SQL001..062/uv.lock63·원본11·frozen45·과거 raw/history·직전 private16 hash를 보존했다.
실제 kubelet/클러스터 CNI/GPU/LWS 비영 정산을 이번 로컬 시험으로 수용하지 않는다. 첫 배포판 미완료다.

## 다음 필수 구현·실제 수용

1. 이 ingress의 같은 원래 owner에 CRI Version/Status/List/status·image 조회·Owned Stop/Remove/
   상태/종료/복구를 연결한다. unsupported인 현재3-method server를 kubelet primary endpoint로 설치하지 않는다.
   사전 고정 Pod/member의 실제 kubelet wire·원래 handles 상속 런처·caps/NNP/유실·재시작을 검증한다.
2. 현재 primary endpoint/effective 설정·두 architecture artifact·클러스터 CNI/NetworkPolicy를
   좁은 RO로 대조한다. 노드 endpoint 전환/전역 RKE2·containerd 변경은 기존 Pod에도 영향을 주므로
   private prefix/독립 namespace 승인에서 추정하지 않는다. NET_ADMIN/NET_RAW 질문 미답변·적용0이다.
3. 새 scope TTL/current policy/이미지/명령/placement/route/network→FIRST/native/독립 source→
   GPU 원문/head-ACK/current·철회/반환→같은 사용자 LWS 비영 기존 중앙 정산/claim·멀티노드다.
   이어 같은 설치 P2 전체 API/CLI/worker·offline 사용자/실패·재시작→P3 복구/RPO/RTO/운영/RC·전체 회귀다.

old Unknown/source437/S1/PVC 보존·소급 증명/SQL·timeout 회수·완료한 설치/metadata 반복·선택 기능 확대·목표 축소 없음이다.
전체 완성 날짜는 필수 실제 수용 통과 근거가 아직 없으므로 확정하지 않는다.
