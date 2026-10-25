# 최신 진단64 전달물 보정과 실제 단계 승인 경계

2026-10-25 갱신: 이 문서의 준비/승인 대기 기록은 아래 날짜의 이력이다. 이후 사용자가 이23모듈·두 정확한 전달물·목적지 범위를 승인했고 [실제 사전 읽기1회와 비활성64link1회](client-storage-actual64.md)가 통과했다. 아래 pending 원문은 수정하지 않으며 같은 승인/단회 검사를 다시 요구·실행하지 않는다. source/S1·GPU/물리/정산 수용은 별개로 미완료다.

2026-10-24 · 개발v0.829 후속/schema064 · 기준 `6584fbcc`.
[검증](../evidence/client-storage-current-packet-2026-10-24.json) · [현재 상태](status.md) ·
[원래 고정 검증 함수](client-storage-inactive-qualification.md).

## 확인한 현재 상태와 잘못된 대기 자료

실제 읽기7명령은 모두 exit0이다. 로컬 config 일치1·현재 subject 조회1·namespace3/node1/helper Pod1
GET을 수행했고 자격 원문/Secret은 출력·저장하지 않았다. subject `user-25cp2`,
namespace3·Spark node UID/boot·helper UID/spec/imageID/재시작3이 동결 시점과 같았다.
Kubernetes상 Spark Ready=True/uncordon·helper Ready/running이다. 이는 GPU 건강·현재 driver library·
prefix 전체·BPF/실행 적격성 검증이 아니며 해당 host 재조회는 하지 않았다.
노드가 꺼졌거나 새 Kubernetes admin config가 없다는 이유로 대기하는 것이 아니다.

로컬 코드를 대조하니 과거 임시 transport는 HEAD `b21d3b12`·906 payload·15 agent-only 모듈을
강제했다. 최신907에는 기존897 설치와 다른 **공개 Python23개**가 있고 server/evidence도 포함된다.
옛 전달물을 최신 코드에 그대로 적용하면 해당 guard에서 실행 전에 거절된다.
과거 packet/pending·최초 자동 검토 거절·감사63참조는 보존했고 재전송하지 않았다.

이에 동일 kernel 검증 함수를 유지하면서 새 **로컬 준비물**만 만들었다.
host loader의 차이는907/23 수량과 정확한23 파일 allowlist뿐이다.
역변환하면 원래 host source와 완전히 같고 Source finder AST도 같다.
임의 package/path 허용·capture/GPU/native 실행 확대·권위 flag 승격은0이다.

## 새 고정 공개 전달물 — 아직 원격 실행0

root는 `/tmp/gp-next-p1.VH0qMHKO`다. 새23모듈 source는 모두 현재907 payload의 SHA와 같고
각각 compile했다. qualifier SHA는 기존
`053be93f33d8fb2c83b5d44829a6bbd6ac231640ead7641811a054818fc1f248`와 같다.
source/key/관측 Raw/DB/자격 값은 포함하지 않는다. 실제 whole release 설치는 아니다.

| 작업 | 전체 전달 byte | SHA256 |
| --- | ---: | --- |
| 사전 import/compiled·공개 ABI 읽기1회 | 208688 | `a9f758fd3e06cf88d6a5bd58400d820620d8d30fcd42ad62ed19d8dd0391b3d8` |
| 비활성64link 단회 검사1회 | 208686 | `5a36f916b4c8a4c011efc5dc47b62688266e2901cf9275860300676b13cfd3a5` |

각 원문은 `preflight-wire.public`·`qualify-wire.public`, packet/pending JSON은 같은 root에 있다.
host loader는 7510byte/SHA
`32714a324e30e6ad803583d62cf375b9deefd5a5a41a961759b2346205fe387e`다. 전체 wire는262144byte·해제한 source는1MiB 미만이다.
폐쇄23파일 이름과 SHA는 연결된 evidence의 `packets[].module_SHA256`에 모두 기록했다.
server2/agent19/evidence2다. 준비만 했으며 새 자동 검토/원격 전달/exec/장착 시도는0이다.

목적지는 기존 `gpu-operator/nvidia-container-toolkit-daemonset-jg55w`,
container `nvidia-container-toolkit-ctr`, helper UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`,
Spark node UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`,
boot `1c87abbf-9d3a-4f78-b1d1-1a8e79b0b525`다.
기존 RO /host chroot·새 root Python **프로세스 메모리**에서만 import overlay를 사용한다.
기존 prefix `runtime-pilot-3d7913d95a3d395b6b5c6e9b461614fc`/897파일은
실행 전후 원래 root stat/manifest/hash로 읽기 검증하며 설치·교체하지 않는다.

preflight/qualify의 current·SIGALRM 검증 구간은45초다. 앞의 설치물 hash/import와 뒤의
최종 읽기 검증은 이 구간 밖이며 전체 exec의 wall-time 상한으로 표현하지 않는다.
client 조회 timeout도 원격 종료 증거가 아니다. qualify는 같은39/getter+storage6 map/free2의64link를1번 열고
arm0·admission0·miss·map/link ID·FD inode/device/mode 전후 복귀를 검사·자기 FD를 정리한다.
일시적인 kernel probe/JIT·CPU/map 메모리 부하는 생긴다. 추가 free2의 map6/program2/perf2/link2는
예상 소유 FD12이며 실제 수치는 실행 뒤에만 보고한다. pin/daemon/host 파일 설치·
arm/seal/sample·GPU 호출·source/키·DB/Unknown/Credit/slot·서비스·노드 설정·자동 재부팅 변경0이다.
완료62 코드를 재실행하는 것이 아니라 추가2를 포함한 새 조합이다. 성공해도 synthetic scope이며
source/S1·allocation/fence·physical/정산 권위는 false다.

## 독립 로컬 검증

정확한 기존897 wheel7의 전체 payload를 원래 manifest와 대조하고 새 /tmp Python3.12.3 환경에
기존 pinned 의존31개와 offline 설치했다. 개발 dependency bridge0·pip check 통과다.
새 host의 **동일 finder class AST**만 실행해 메모리23 overlay를 연결했다.
host bootstrap/current/compiled ABI/native/capture/qualify는 로컬에서 실행하지 않았다.

최종 새 독자4개는 정상2회 동일·옛 wire로 fallback하는 누락과 storage LIMIT 변조 거절2회다.
41frame/361104byte·v4/profile·무권위 기본값·FD집합 복귀를 확인했고 설치897은 보존했다.
실제로 import한 overlay는16개이며23개를 모두 실행했다고 주장하지 않는다.
최초 양성1 뒤 누락 wire가 ImportError로 거절됐지만 TEST helper가 그 예외를 분류하지 못해 exit1이었다.
기존 원문/실패 helper를 보존하고 TEST 분류만 보정한 뒤 최종4개를 다시 실행했다.
이는 제품 거절 조건 완화가 아니며 초기2는 최종4에 합산하지 않는다.

같은4293 SHA의10전체파일 **375수집/375실행/375통과**·1125phase·원래exit0이다.
JUnit22.150초/pytest wall25.20초·기존 경고2·실패/오류/skip0이다.
원래 qualifier·storage trace/capture/decode·mapping/VMA/root/native/verifier 회귀이며
kernel/FD/syscall 포트는 TEST다. 새BPF/GPU/DB/PG fixture·전체 프로젝트 수집/실행0이다.
제품/scripts/TEST/SQL/lock 변경0·새 Ruff/mypy0이며 이전375/311/562를 합산하지 않는다.

감사 `/tmp/gp-next-p1.VH0qMHKO/audit-result.json` SHA
`07a3428848659e47a6bf59a8c0daca4939140302fd6b450fe2ee1e863411baf8`/77참조가
원래 읽기·현재 metadata·고정 전달물·단순 host 차이·CPU4/초기 반례·원래 pytest의
collection/phase/JUnit/PID/birth/terminal/source SHA를 결속한다.
SQL64/lock·동결45/원본11·역사 Raw/Gap·35DB·실제 Unknown/Credit/slot은 보존한다.

문서 후 변경9파일·감사77참조·나머지4293 source pin·요구사항268/원본hash11·상대 링크8181개·
fence 균형·diff를 검토했다. 같은 root의 `review-result.json` SHA는
`9194d204c7284b67337d79fc498242aa9898940aa5d7a9e2430efee819925fbe`다.

## 승인 후 순서와 목표 대기 판단

필요한 것은 **위 두 정확한 전달물의 같은 helper root-memory 전달 및 비활성64 단회 검증**
범위 확인이다. 기존4425byte/62link 단회 승인을208686byte/23모듈로 확대하지 않는다.
옛15모듈 packet 승인 대기를 새23모듈의 승인으로 바꾸지도 않는다.

승인 후에도 wire를 재생성하지 않고 승인된 원문 bytes/SHA를 그대로 사용한다.
매 단계 최신 subject/UID/boot/exec 권한·source907/qualifier/host/wire SHA·897 prefix를 재검사하고,
사전 읽기가 거절되면 qualify를 실행하지 않는다. 문서-only 새 commit 때문에 옛 HEAD 고정 guard를
재사용하거나 같은 public bytes의 재생성/재승인을 반복하지 않는다. 제품 bytes/대상이 달라지면
변경분을 별도로 대조한다. 실패는 보존하며 자동 retry·다른 설치 경로 우회는 없다.

동일한 '추가 공개 code payload/목적지 승인 확인 부재'는 직전 df647e1d·6584fbcc와 이번
goal turn에서 계속됐다. 그동안 S1/user/TLS·최신 공급·검증을 진행했고 이번에는 stale 대기 자료도
보정했다. 현 단계에서 이를 합성 시험이나 추가 준비 도구로 실제 수용에 대신할 수 없다.
목표 전체/완료 조건은 줄이지 않으며 실제 실행 전 확인 대기로 기록한다.

다음 P1-O3/R2는 승인 후 위 actual64·최신 공식907 실제 설치·같은 실제 user/source/S1/Raw/
archive/headACK/응답 유실·재전송·재시작/current·적격 독립 GSP/backing/end/fence·
기존 중앙 비영GPU 정산/지원 다중노드다. 기존 NVML backend의 완전성/장치 적격성 문제도
여전히 독립 검증이 필요하며 이번 K8s 읽기나 unarmed 성공으로 해결되지 않는다.
같은P2/P3 사용자·설치·장애/복구·고정 지원 범위·RC/최종 전수까지 **첫 배포판 미완료**다.
