# v0.505 — 기존 최초 whole 시작의 쓰기 없는 사전 검사

기준 `88b63b5f7fc0dfd23a9d78af0ea0eceebbac4c4b`/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-kubelet-preflight-v0505-2026-10-09.json).
기존 v504 양 node 공급/동일 source4 CAS와 v494 GET-only 두 역할의 수용을 반복하지 않는다.
이번은 로컬 구현·회귀와 실제 GET 확인이다. 실제 전환·새 CLI 설치·GPU 수용이 아니다.

## 전환 전에 거절할 입력과 최소 변경

기존 전환 activate는 bootstrap/configz/원래 kubelet pidfd를 검사하고 한 번 종료를 요청한다.
최초 whole serve의 actor/primary/frontend/private parent 검사는 그 뒤에 있었다.
잘못된 시작 입력 때문에 불필요하게 kubelet 재기동 단계까지 진행하지 않도록
같은 정식 `runtime_gpu_host_runtime` CLI에 `--check-kubelet PRIVATE_FIRST_START`를 연결했다.
새 profile/source/provider/journal/회계기나 migration은 없다. 기존 wire v1..v4는 보존했다.

check는 **whole first-start v4와 bootstrap startup v4만** 받는다.
기존 listener inherited wire나 post-transition route/transport 예외 인수는 거절한다.
`--inspect-kubelet`은 기존대로 metadata-only·FD/네트워크/namespace 준비 없음이다.
check는 실제 FD를 검사하지만 **미래 시작 권한·readiness lease를 발급하지 않는다**.

기존 private input custody와 invoking actor full kernel identity/pidfd를 유지한다.
원래 already-connected primary의 socket/peer pidfd duplicate만 사용하고
AF_UNIX/STREAM/non-listener/nonblocking/SO_PEERCRED/full peer identity/pin을 검사한다.
primary connect/reconnect/discovery/flag 변경은 없다. FD 숫자를 다른 exec 사이에 전달해 인수하지 않는다.
operator는 승인된 같은 과정에서 살아 있는 원래 FD와 actor 선언을 준비해야 한다.
private cgroup namespace의 `..`를 정상화하거나 다른 PID/actor로 입력을 고치지 않는다.

host environment가 명시됐으면 기존 `enter`의 사전 subject/access/UID/boot/Ready 심사 후
독립 원래 PID1 namespace pin으로 invoking thread의 view만 진입한다.
check는 정상 concrete bootstrap을 재사용하여 검사 전후 현재성을 조회한다.
Ready=True 요구나 native/user admission을 완화하지 않는다. guarded NotReady transport는 check에 없다.
원래 held view는 성공·실패 모두 복원하며, 복원 실패는 거절이다. 다른 namespace 변경은 없다.

## 동일 검사·FD 정리·경쟁 경계

`_first_resources`를 기존 `OriginalKubeletResources`와 사전 검사가 함께 사용한다.
정확한 concrete custody·actor·primary wire pin·private parent FD/path pin·declared kubelet
full incarnation·sealed frontend ELF를 검사하고 custody/parent/peer/kubelet을 다시 조회한다.
자신의 parent/kubelet duplicate만 보유하며 빌린 primary pair는 닫지 않는다.
실제 constructor는 그 다음 원래 atomic bind/0600/socket pin/listen을 계속 수행한다.

사전 검사는 두 번의 현재성/leaf 부재 관측만 한다. file/directory/socket/dangling symlink는 거절하며
unlink/rebind/adoption/입력 repair는 없다. 검사 뒤 다른 inode가 생기면 실제 atomic bind가 거절한다.
두 번 읽었다는 이유로 미래 경쟁이나 privileged writer를 통제했다고 주장하지 않는다.
첫 writable S1/manager/runtime/daemon/native 실행에 들어가지 않고 listener도 만들지 않는다.
성공 출력은 input digest와 검사 metadata뿐이며 execution/physical release/settlement 권위는 false다.

검토에서 `socket.socket(fileno=os.dup(...))`의 constructor 실패 전 duplicate 소유가
정리 frame에 등록되지 않는 경로도 확인했다. 기존 serve와 새 check 모두 `_primary_channel`을 사용한다.
복제 FD의 실제 descriptor pin/socket type을 생성 전에 확인하고, 실패·interrupt에도 그 복제본만 닫는다.
socket은 disposal 전에 detach하고 현재 inode가 달라진 foreign replacement는 닫지 않는다.
원래 borrower FD/연결/flags는 유지하며 불확실 drain의 기존 pop_all stack은 새 frame도 보존한다.

## 검증 수준과 보존

최종 고정 source 관련15파일 **475 수집/실행/통과**·신규34·JUnit447.608초·fail/error/skip0·경고2다.
전체528파일 **14,463 수집만/전수 실행0**·초기/교정 전 결과는 최종 통과 수에 합산하지 않는다.
신규34: 반복 snapshot/이후 inode 거절·기존 leaf4·changed inputs7·끼어든 inode·동시16 검사·
partial interrupt2·공식 CLI/late bootstrap/FD/ELF/view restore·닫힌 profile/route 인수·
primary 정상 정리·non-socket2·constructor interrupt2·foreign FD 보존이다.
실제 로컬 /tmp pidfd/Unix/sealed ELF/S1/Go 회귀이며 bootstrap/root/systemd/source/native 긍정은 TEST다.
actual node/GPU/원문/반환/LWS 비영 중앙 정산·RC 수용으로 표시하지 않는다.
PostgreSQL 시험/접속0·로컬 S1 SQLite는 사용·보존35DB 접촉/시작/migrate0이다.

초기 집중26 통과와 FD 보완 전 관련469 통과는 최종 통과 수에 합산하지 않는다.
그 다음 관련474pass/1fail은 새 TEST가 Python socket wrapper의 timeout 캐시를 kernel nonblocking 상태로
직접 기대한 오류다. kernel F_GETFL/원래 FD flags 동등 비교로 교정했고 제품 코드는 바꾸지 않았다.
초기 Ruff B017/타입 pin narrowing 교정은 guard 완화가 아니다. 원문 도구 관찰과 private 회귀 로그를 구분한다.
실제 GET 역할 확인 driver의 첫 public key 읽기는 KeyError로 GET 전에 멈췄다.
원래 driver를 보존하고 새 reviewed driver로 정확 두 UID/rule/subject GET만 수행했다.
프로세스 metadata 진단의 자동 승인 검토가 timeout됐다. 안전성 거절로 해석하거나 승인 없이 재시도하지 않고
기존 시험 terminal 조회로 진행했다. 그 진단의 실제 프로세스 조회 결과는 없다.

실제 제품4 원래 UID/spec/Ready1·node/boot/helper/기존 primary endpoint·RuntimeClass 부재를 GET으로 확인했다.
GET-only ClusterRole `ce5c1ff5-4282-4b82-ad84-eca051796606`과 Binding
`44d60787-42f1-441a-b9c3-a3816f4fc351`·kube-system GET/원래 SA 결속은 현재도 유지한다.
두 객체 생성·철회·재설치 수용을 다시 수행하지 않았으며 RBAC/Pod/host/DB/source/epoch 변경0이다.
제품 모듈2 수정/신규 시험1·source1444·기존 나머지1441/native70·SQL/lock63·원본11/frozen45·
서명 history·직전 private336 SHA를 보존했다. 설치된 prefix/image는 v504 조합/image455 그대로다.
새 CLI를 노드에 공급하거나 실제 실행했다고 표시하지 않는다.

## 다음 필수 실제 개발·시험

P1-O3의 한 node actual 전환/공백/비소유 pass-through/실패 운영 원복이 다음 수용 항목이다.
operator 입력/FD 준비와 사전 검사→원래 pidfd 1회 전환→fresh held kubelet/connected primary→
기존 최초 whole listener를 같은 설치·현재 source 결속·정식 경로로 묶어 검증한다.
단독 helper 공급/CAS 반복이나 완료 GET-only/identity/named worker 작업으로 대체하지 않는다.
설치 v504와 개발 v505의 bytes 차이는 실제 전환 묶음에서 명시하여 검증하며 자동 인수하지 않는다.

새 kubelet.conf.d RW/추가 SETPCAP·NET_ADMIN·NET_RAW/한 node 재기동·공유 Pod30/42 영향은 미적용이다.
현재 요청한 변경분 응답은 아직 없으며, 기존 SYS/mount/RBAC 승인은 다시 묻지 않는다.
원래 defaults/containerd/NVIDIA/DB/PVC/old pilot·원래 FD/Unknown을 보존하고 전체 RKE2 재시작은 하지 않는다.
이어 RuntimeClass/full packet/양 arch CNI·실제 NP→지원 GPU/독립 raw/archive/headACK/재전송/current/철회/
물리 반환→same-user LWS 비영 기존 usage/release·원장·Credit/claim·지원 멀티노드/진척·ETA/중지/drain,
같은 P2 offline/API·CLI·worker 사용자/권한/복구→P3 지원/장애/upgrade/backup/restore/RPO/RTO/RC·최종 전수 회귀다.
404/Pod/ACK/fixture/timeout로 fence/물리 반환/Unknown/Credit/slot 해제를 추정하지 않는다. 첫 배포판 미완료다.
