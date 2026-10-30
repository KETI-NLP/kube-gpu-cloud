# 검증 이미지의 실제 저장 공간·native 복사량 사전검사

2026-10-31 · 기준 `c1f89ec51cfe2c7cf9ea79abd0f8124519c0da19` · v0.829 후속 / schema066 유지.
[현재 상태](status.md) · [검증](../evidence/operating-image-storage-preflight-2026-10-31.json) · [완료된 이미지 준비](operating-gpu-image-supply.md).

## 구현과 이번 실제 결과

기존 `runtime_image._archive_tree`의 같은 원문 FD·전체 compressed layer hash/diffID·config·가상 tree 검증에
read-only 저장량 report를 연결했다. 새 검증기·회계기·GPU 권한 경로는 만들지 않았다.
`archive_storage`와 `scripts/inspect_runtime_image_storage.py`는 실제 FS block geometry를 명시적으로 받는다.
기존4항목 반환·SandboxImageApproval·기본 실행 경로는 유지한다. 선택 보고서만5번째 항목으로 추가한다.

layer마다 hardlink 원래 node identity를 한 번씩 세고, 서로 다른 inode의 같은 내용 파일은 따로 센다.
파일별 block 반올림·디렉터리/링크/파일 수·누적 committed copy·한 개 active copy를 보고한다.
최종 이름의 no-follow pin도 재검사한다. 추출/import·snapshot 생성·예약·native 승인·DB 쓰기는 없다.
이미지 config/argv/env·파일명·파일 본문은 출력하지 않는다. 잘못된 입력은 고정 오류만 반환한다.

실제 RO helper에서 원래 prefix/manifest·boot를 대조해 `statvfs`와 mount 종류를 읽었다.
양쪽은 ext4/4096-byte block이며 현재 runtime 설정의 snapshotter는 native다.
helper의 RO host mount flag는 **조회 view**다. host가 본래 read-only라는 뜻으로 해석하지 않는다.
free space는 그 시점 관측이며 예약·향후 여유 보증이 아니다.

| 실제 노드 | 관측 available bytes | 최종 regular copy bytes | committed layer copy bytes | +한 active copy bytes | cold inode 추정 / available |
| --- | ---: | ---: | ---: | ---: | ---: |
| workstation1 | 56,329,310,208 | 19,759,529,984 | 785,301,164,032 | 805,060,694,016 | 10,933,813 / 8,465,611 |
| spark-6bd6 | 3,644,063,608,832 | 18,539,941,888 | 745,366,102,016 | 763,906,043,904 | 10,858,724 / 248,932,055 |

각76 layer·최종269,515/268,044 entry다. 이전에 검증한 동일 두 이미지의 manifest/config/tree SHA가 다시 일치했다.
이 수치는 실제 소비된 디스크/물리 GPU 사용량이 아니라, **모든 layer를 보존하는 full-copy cold native 경로의 계획량**이다.
raw TAR/content store·디렉터리/xattr/DB/journal overhead·다른 이미지·동시 변화는 별도이며 안전한 총량 상한이라고 하지 않는다.
임의 reserve 여유나 timeout을 새 승인 조건으로 만들지 않았다. Spark의 숫자가 작다고 native/사용자 실행을 승인하지 않는다.

근거는 [native snapshotter의 parent CopyDir](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/plugins/snapshots/native/native.go),
[continuity의 regular file/hardlink 복사](https://raw.githubusercontent.com/containerd/continuity/v0.4.5/fs/copy.go),
[Linux 계열 copy 구현 선택](https://raw.githubusercontent.com/containerd/continuity/v0.4.5/fs/copy_nondarwin.go)이다.
CRI는 readonly rootfs 요청에서도 mountpoint 준비를 위해 active snapshot을 만든다.
[고정 CRI 생성 구현](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/internal/cri/server/container_create.go)을 확인했다.
실제 빌드 cache의 관련 소스6개 SHA도 별도 보존했으며 버전 문자열만으로 pristine upstream이라고 주장하지 않는다.

## 실행에 반영한 결정과 아직 구현하지 않은 수정안

workstation1에서 일반76-layer native import/unpack을 시작하지 않았다. 약805GB는 available뿐 아니라
160GB 파일시스템 총량도 넘고 inode 추정도 available을 넘는다. 개발 호스트 keti/backup의 여유와 혼동하지 않는다.
더 높은 kubeconfig·H200·다른 GPU 노드·Rancher 이동·driver 교체·강제 cache/Unknown 해제를 요구하지 않았다.

후속 설치 구현은 같은 immutable image reference/config/tree와 기존 native/현재 권한 검사를 보존하면서
불필요한 중간 full-tree 복사 없이 bounded image 준비를 수행해야 한다. 아직 그 준비기를 구현·수용한 것은 아니다.
단일 final/active/TAR regular bytes만 더하면 workstation1 약48.09GB지만 metadata·content cache·pause·새 설치물 등이 빠져 있다.
압축 content도 TAR 크기만큼 유지하면 약56.66GB이므로 이것만으로도 관측 available을 넘는다.
따라서 제안 숫자를 곧바로 설치/실행 가능 판정으로 올리지 않는다. 같은 raw archive와 원래 full verifier가 필요하다.
대형 이미지 준비의 reserve 전 완료와 실제60초 실행 한도·원래 current 재검사도 후속 시험에 포함한다.

## 실패·로컬/설치 시험·보존

개발 호스트 Python으로 ARM archive를 읽던 첫 조사는120.20초·스택 덤프 시점에 SIGSEGV(-11)로 종료됐다.
실패 stderr/terminal을 보존했다. ARM 코드를 실행한 것이 아니며 GPU/노드/driver 장애로 해석하지 않는다.
원인은 확정하지 않았다. 새 설치물의 system Python으로 같은 제품 bytes를 사용해 재검증했다.
timed traceback 대신 원래 child의 PID/start-ticks·CPU/RSS를 외부 관찰했고 정상 종료·같은 image/tree를 확인했다.
이는 실패 원인의 확정이나 대상 클러스터 수용이 아니다. 기존 AMD 조사는 재시작하지 않고 원래 handle의 정상 종료를 받았다.

고정4,590 파일 SHA·관련11전체파일 **453수집/453실행/453통과(신규49)**·실패/오류/skip0·경고2다.
새 **928/5e3887dfea52aa5ce9b8dd35856b1b3dcca003aab0a8833d3245e3e702f42abe** offline7wheel/31의존성 설치에서도453재검증했다.
제품 source bridge0·두 실행 합산0·새TMP/잔여 PG pidfile0·보존35DB 미접촉이다.
전체 **32,905는 수집만/전수 실행0**·직전32,856 ID 유지+신규49다. 집중157통과를 더하지 않는다.
block geometry의 bool/범위/shape·전체 hash/diffID/footer/경로 거절·hardlink/whiteout·짧은 파일·FD/이름 경쟁·병렬·fresh-process·CLI 비밀 비출력을 시험했다.
프로젝트 Ruff/format3·mypy2·diff 검사를 통과했다. 처음 pytest가 없는 product venv 호출은 시험 실행 전 거절됐고 수에 포함하지 않는다.

host18c/중앙41b8353f/gateway fa36542f는 그대로다. 이번 product source 변경은 runtime_image 하나이며 실제 설치되었다고 보고하지 않는다.
현재 node/helper UID/boot·단일 worker/Ready 유지·source/키/epoch/RBAC/서비스/DB/Unknown/Credit·GPU/native/LWS/정산 변경0이다.
SQL001..066·uv.lock·원본11·동결45를 최종 대조했다. 직전 audit194참조 중191개는 SHA를 재검사하고,
대형 공개 TAR3개는 직전 전체 SHA와 같은 정확한 no-follow 파일 pin을 재대조했다.
이번 private audit73참조 SHA는 `4129e0b6dfa045c543329b2250cc6029a5a3dc6e7db6a3a370c4826ec083dd23`다.
원문 위치는 `.local/regression-evidence/operating-image-capacity-20261031/`다.

**다음 필수 P1-O3/R2:** 이번 수치에 맞는 bounded 검증 이미지 준비 구현/실패·경쟁·재시작 시험→필요한 보정 설치물 공급·
완전 operating-v4 template/제한 executor 현재 GET·원래 startup/live FD·grant 전 policy/pin/NRI/실제 Group 권한→
같은 실제 GPU/LWS/TLS·raw/archive/headACK/current/유실·재전송·재시작·기존 독립심사/원자 usage·원장·Credit 정산/정산 후 claim·
지원 다중노드→동일P2/P3/RC·최종 고정 전수다. 완료 이미지 검증·worker 전환/무관한 설치·회전은 반복하지 않는다. 첫 배포판 미완료다.
