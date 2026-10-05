# 최초 CRI shim 신원과 원래 bootstrap 연결

2026-10-05 KST, 개발 v0.310, 기준 `303b752`, DB schema062.
[검증 기록](../evidence/runtime-cri-origin-v0310-2026-10-05.json)은 actual endpoint 읽기와 로컬 구현 수용을 구분한다.
기존 OCI handoff·factory·중앙 권한·signed journal/bootstrap을 연결하며 새 권위/store/회계·key·SQL·console을 만들지 않는다.

## 최초 신원의 출처와 단계

`ManagedShimEndpoint`는 설치 소유 sole creator가 원래 launch handoff에서 공급한 container ID·bundle pin·
bootstrap SHA·socket/parent pin·boot·승인 shim ELF SHA·mnt/pid/user namespace만 받는다. 첫 BinaryName 요청의 부모나
이름/label 검색 결과를 자동 채택하지 않는다. creator의 원래 lease는 endpoint/OCI writer·일반 CRI·할당/철회를 함께
직렬화해야 한다. 해시·private 경로·fixture RLock이 실제 독점성이나 GPU allocation/fence를 대신하지 않는다.

원래 bundle의 containerd `bootstrap.json`을 bounded/no-follow로 읽고 v3/ttrpc·고정 Unix endpoint를 대조한다.
원래 0644 파일은 읽기만 하며 inode/owner/mode/nlink/size/mtime/ctime·SHA와 parent/socket pin을 검사한다.
소유자가 쓰는 원문을 0600으로 고쳐서 다른 containerd 기록으로 만들거나 legacy 주소로 downgrade하지 않는다.

Task.Create **이전**에 같은 endpoint로 `containerd.task.v3.Task/Connect`를 한 번 보낸다. timeout·원문/중복 field·
잘못된 stream/type/flags·잘림·oversize·remote failure 때 재시도/우회하지 않는다. service PID의 승인 ELF·boot·
namespace·UID/GID를 확인하고 기존 ProcessHandle로 원래 kernel PID object를 유지한다. service network namespace의
LISTEN 행과 실제 보유 FD inode를 대조하므로 self-reported PID나 socket inode 하나만으로 신원을 채택하지 않는다.
observer 자신의 net table·같은 pathname의 accepted socket을 원래 listener로 혼동하지 않는다.

outgoing endpoint의 SO_PEERCRED/SO_PEERPIDFD는 listener 생성자의 신원일 수 있으며 service shim PID가 아니다.
이 경로의 출처는 explicit original manager handoff와 보존 endpoint/ELF/서비스 listener다. 받아들인 BinaryName client는
기존 CRIShimAuthorizer의 accepted-socket SO_PEERPIDFD·직접 부모/argv/현재 중앙 검사 아래에 그대로 남는다.
이는 미지원 accepted peer의 숫자 PID fallback이나 첫 connecting client 부모의 채택이 아니다.

upstream Create는 native 호출이 끝날 때까지 container map mutex를 잡고, Connect도 그 map을 조회한다. 따라서
BinaryName/Create 안에서 Connect를 기다리면 순환 대기가 생길 수 있다. 이는
[v2.2.3 서비스 코드](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/cmd/containerd-shim-runc-v2/task/service.go)에서
도출한 실행 순서 제약이다. origin을 pre-Create 단계에 공급하고 이후 current()는 pidfd/보존 pins/원래 listener만 재검사한다.
containerd의 원래 bootstrap 위치는
[v2.2.3 복원 코드](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/core/runtime/v2/shim.go)를 기준으로 한다.
wire는 [ttrpc 1.2.7 framing](https://raw.githubusercontent.com/containerd/ttrpc/v1.2.7/channel.go)과
[request/response](https://raw.githubusercontent.com/containerd/ttrpc/v1.2.7/request.proto)의 닫힌 unary subset이다.

## 같은 최초 생성과 재시작

active/process-local ShimOrigin을 `create_cri_node`에 명시적으로 전달한다. original CID/boot/bundle/pin·같은 creation lease·
typed CRI/central remote를 검사하며 peer SHA와 original identity의 caller 대체 입력은 거절한다. 기존 handoff와 factory를
한 원래 lease 아래 호출하고 그 전후 origin을 재검사한다. 이 함수는 native Create/Start를 실행하거나 GPU bit를 올리지 않는다.

최초 신원은 **같은 signed runtime-bootstrap.json**의 선택 필드 original_shim에 보존한다. 같은 root/key/서명과 target boot·
CRI·중앙 reader의 peer SHA에 묶고 기존 immutable publish를 사용한다. legacy descriptor는 필드가 없으면 원래 bytes/포트를
유지한다. 새로운 optional field를 구버전 reader가 수용한다는 downgrade 보장은 하지 않는다.

bootstrap.load/restore는 이 원래 record를 재구성할 뿐 PID를 새로 발견하지 않는다. 재시작 때는 retained identity로
기존 중앙 reader와 authorizer를 재연결한다. 원래 shim 소멸/교체·boot 변경은 새 shim 채택을 허용하지 않으며 원래
Known/Unresolved와 controller owned 복구는 보존한다. 중간 origin 상실 때 authority만 닫고 원래 claim/journal/bootstrap은
남긴다. 새 journal/key로 다시 만들거나 Pod/API404/timeout을 물리 반환으로 해석하지 않는다.

## 최종 로컬 검증

관련44파일 수집/실행/통과1,670/1,670/1,670·실패/오류/건너뜀0이며 신규58개를 포함한다. 비중복19/13/12파일의
650/447/573개가 terminal exit0·경고각2로 끝났다. 전체340파일8,114는 수집만이다. 초기26통과9실패·11개 call 통과/
teardown 오류1·focused35/50/149통과는 최종 합계에서 제외하고 원래 XML SHA와 함께 기록했다.
fresh offline console27/product module7/wheel7/dependency31, 별도 wheel-only14module/549payload, Ruff/format7·mypy5 통과다.
보호63/원본11/동결45/capture/raw 보존·최종 pytest/새 /tmp PostgreSQL 잔여0이며 rendering/실제 GPU 수용으로 해석하지 않는다.

## 실제 pilot과 남은 필수 수용

이번 actual은 같은 승인된 두 기존 readOnly helper가 **자기 shim** endpoint에 Connect만 보낸 읽기다. 진단2exec와
고정 새 source의 codec/listener 함수 excerpt2exec에서
원래 cluster/namespace/node UID·boot/Ready·helper UID/image/container/restart/RO mount를 전후 대조했다.
두 node의 socket0600, listener 보유 FD, service와 socket 생성자의 서로 다른 PID를 확인했다. outgoing peer pidfd의
errno22는 신원 획득 불가 결과이며 이 값만으로 프로세스의 죽음을 증명하지 않는다. lifecycle RPC·직접 host 파일 쓰기·
resource/GPU/Secret/managed DB 변경0이다. helper의 task_pid는 제품 사용자 실행이나 GPU 반환/정산 증거가 아니다.
초기5회 읽기 실패와 그중1회 Connect를 성공4exec로 숨기거나 시험 통과에 합산하지 않는다. 합계9exec/Connect5회이며
lifecycle RPC는0이다. 초기 probe의 live=false는 pidfd 획득 불가를 나타내며 죽음 증거가 아니다. product excerpt wrapper의
task_pid=0도 반환값을 저장하지 않은 placeholder로 폐기한다. 실제 task 부재나 원래 task_pid 변경으로 해석하지 않는다.

actual source excerpt는 _fields/_connect/_listener와 보조 codec 함수만 실행한 것이며 전체 ManagedShimEndpoint.scope/
ProcessHandle/첫 creator factory 설치 수용이 아니다. 실제 default shim endpoint의 읽기와 source wire 호환성이지
새 product origin/manager·전용 handler 설치가 아니다. 새 로컬 시험의
shim/creator/creation lease·정책·GPU/current/OS/BPF/Kubernetes·boot는 명시적 fixture다. 실제 /proc·Unix/FD/pidfd·ELF·
원래 journal/bootstrap과 fixture를 구분한다. 새 /tmp PostgreSQL만 사용하고 보존35DB·SQL001..062·uv.lock·원본11·
동결45·역사적 source capture/raw·원래 Gap/Unknown·중앙 usage/release/원장/Credit은 보존한다.

다음 P1-O3는 actual manager의 **pre-Create handoff hook과 최초 caller 인증/OCI 준비**를 원래 owner/CRI에 배포하고,
실제 독점 allocation effect/result·원래 Open·device/deadline/fence·source/head/ACK와 연결하는 것이다. 완료한 origin/
중앙 최초 연결/peer/원문 연결이나 같은 endpoint 진단을 반복하지 않는다. exact 설치/host child·권한·자격 목적지/
재시작·타 workload 영향/rollback을 기존 승인에 직접 대조하며 동일 승인은 다시 묻지 않는다. 실제 GPU/우회/기한·
단절/재시작·전체 generation/thread/FD/context/DMA 반환·같은 LWS 비영 정산·지원 다중 노드·진척/ETA/중지/drain,
동일 offline 설치 P2 API/CLI/worker 여정·P3 장애/배포/복구·고정 전체 RC까지 첫 팀 배포판 범위는 유지한다. 아직 미완료다.
