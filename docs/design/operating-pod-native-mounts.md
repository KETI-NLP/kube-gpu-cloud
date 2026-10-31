# 원래 Pod/sandbox의 native 마운트 연결

[검증](../evidence/operating-pod-native-mounts-2026-10-31.json) · [현재 상태](status.md) · [계산용 입력](operating-native-compute-mounts.md).

2026-10-31 · 기준 `71690a4d` · v0.829 후속 / schema066 유지.

## 구현

기존 actual member/중앙 prepared template/원래 Run·Create 요청·CNI·종료 로그 객체에 `OriginalPodMounts`를 연결했다.
새 source·allocation/fence 발급자·journal·회계기는 없다. 중앙 usage/release·원장·Credit 경로와 현재 권한/CAS/멱등성/감사는 그대로다.

| 목적지 | 독립 입력과 원래 객체 | 모드 |
| --- | --- | --- |
| /tmp | 같은 Pod UID의 Memory emptyDir scratch, 현재 fsGroup 및 TMPFS 확인 | RW |
| /etc/hosts | 같은 Pod UID의 etc-hosts | RO |
| /dev/termination-log | 기존 OriginalTerminationMount의 원래 O_PATH FD를 빌림 | RW |
| /etc/resolv.conf | 원래 daemon root의 같은 실제 sandbox CID 파일, 원래 Run DNS bytes 대조 | RO |
| /etc/hostname | 같은 실제 sandbox CID 파일, 원래 Run/현재 Pod 이름 및 OCI hostname 대조 | RO |

선택 입력은 `execution.rpc.native_pod_mounts`의 닫힌 세 필드다.
`profile=runtime-original-pod-native-mounts/v1`, 독립 `daemon_root`, 원래 `daemon_root_pin`을 지정한다.
기존 deferred Run/Create와 termination_mount가 함께 있어야 한다. compiler는 root가 독립 runtime TOML의 root와 같은지 IO 전에 검사한다.
새로운 미래 Pod UID/CID를 만들거나 받은 CRI를 승인 정책으로 채택하지 않는다.

고정 containerd2.2.3 원본의 실제 CRI plugin 디렉터리는
`<daemon_root>/io.containerd.grpc.v1.cri/sandboxes/<same actual sandbox CID>`다.
DNS/hostname은 호스트 resolver에서 가져오지 않는다. 원래 Run이 만든 파일을 읽기 전용으로 열고 search/nameserver/options 및 hostname bytes를 대조한다.
필수 scratch/hosts/log의 원래 Create host_path도 정확히 일치해야 한다. 선택 DNS/hostname mount가 CRI에 있으면 같은 경로여야 한다.

기존 독립 base/driver mount와 TLS를 덮어쓰지 않는다. 실제 member가 materialize된 뒤에만 동일 원래 실행에 FD를 보유하고 다섯 bind를 합성한다.
같은 OriginalGPUOCIApproval → GPUSpec/원래 renderer → 원래 store/assembly → handoff_bundle/InitialBundle의 전체 검사를 통과해야 한다.
hand-off는 같은 creator lease·CNI·upstream·target·mount·hostname을 검사하고 원래 config bytes/inode를 유지한다. 새 OCI 재작성이나 별도 실행 권위는 없다.
일반 source_pin의 writable 거절은 변경하지 않았다. 예외는 해당 원래 Pod 객체가 보유한 scratch/log에만 한정되며 unrelated writable 파일은 계속 거절한다.
새 hook/BPF·장치·서비스·host 권한·RBAC·driver/reset·loader env를 추가하지 않았다.

## 생성과 정리

생성/Start와 초기 bundle 검사는 현재 graph/Pod/중앙·원래 Run/Create·CNI·root/FD/경로·파일 유형/owner/mode/nlink를 재검사한다.
scratch/log의 정상 내용 쓰기는 허용하지만 inode 교체·symlink/hardlink·정책 변경·다른 대상·DNS/hostname 변경·현재성 유실은 거절한다.
32 동시 조회에서도 원래 FD를 유지하고 detached mount 목록만 반환한다. 닫힌 객체를 새 객체로 재채택하거나 fork에서 부모 객체를 사용/정리할 수 없다.

정리는 새 admission 검사를 요구하지 않고 보유한 자기 FD만 닫는다. Pod/파일 이름이 사라지거나 mode가 바뀌어도 원래 inode를 확인해 자기 metadata를 닫는다.
빌린 종료 로그 FD는 닫지 않으며 기존 원래 종료 로그 객체가 나중에 정리한다.
새 Pod 검사는 기존 InstalledGPUCurrent의 Owned 중지/삭제 경로에 넣지 않았다. 이 로컬 정리 시험을 실제 native 복구나 물리 반환 수용으로 확대하지 않는다.

## 실제 결과와 시험 범위

관련63전체파일은 소스 환경 **2,514수집/2,514실행/2,514통과**, 별도 새 offline 설치 환경도 **2,514수집/실행/통과**다. 두 환경을 합산하지 않는다.
동일4,642파일 SHA·신규39·최종 failure/error/skip0·잔여 자기 TMP PG0이다.
전체 **33,474는 수집만/전수 실행0**이며 직전33,435 ID를 보존했다.
Ruff/format9파일·scoped mypy7파일·diff 검사를 통과했다. 이번 standalone Go 시험0이며 paired 빌드는 Go 회귀 통과 수가 아니다.

신규39시험은 real local FD/inode/O_PATH·원래 renderer/전체 bundle 인계·내용 변경·경로 소실·hardlink/symlink·잘못된 TMPFS·FD 누수·32 동시 조회·실제 fork·닫힌 객체 재채택 거절·recipe preflight를 검증한다.
Pod/중앙/CNI/device/lease와 scratch TMPFS/group은 명시적인 TEST 포트다. 양 아키텍처 바이너리를 만들었지만 이 회귀는 x86 개발 호스트이며 실제 ARM GPU 실행 수용이 아니다.

고정 build 도구161·7제품 wheel/31의존성·TEST 전용 packaging29·양 아키텍처 paired 바이너리6·v6 capsule 각45입력·공개9공급물을 검증했다.
최종 제품933파일 SHA는 `ceaac8780d3a9c93520617076f2ebb5e4a2fad3537e750c4b8313c7ed869d7a9`다.
별도 설치 회귀는 제품을 설치본에서 import했고 source bridge는 없다. 공급물은 backup의 `.local/release-pod-mounts-ceaac8780d3a/`에 보존했다.

현재 클러스터 metadata GET/whoami/can-i로 기존 subject·cluster UID·workstation1/Spark node/helper UID·boot·권한이 같은지 확인했다.
이번 실제 host exec/설치·native/Go daemon/GPU/LWS/TLS/정산 실행은0이다. 현재 metadata 양성은 실제 실행이나 미래 권한을 보장하지 않는다.
SQL001..066·uv.lock·원본11/동결45·직전 audit107 및 기존 FIRST/cache/35DB 경계를 유지했다. 보존35DB 접근/시작/migrate0이다.

## 개발 중 실패와 보정

처음 신규25중24통과/1실패는 기존 TEST 실행 fixture에 독립 mounts 필드가 빠진 문제였다. fixture 입력을 원래 producer pin 이전에 채웠다.
전체 인계 시험 추가 후 intent에 ended_at만 덧붙인 TEST 입력과 달라진 TEST boot/scope의 mapping 포트를 보정했다. intent는 원래 닫힌 계약 그대로 사용하며 제품 검사는 완화하지 않았다.
그 후 신규39 예비 통과는 최종 수에 가산하지 않는다.

정적 검사에서 새 Start 경로의 미정의 rpc와 타입 지적을 발견해 보정했다.
그 소스의 중간 회귀8묶음은 성공 집계에서 제외하고 실패/부분 기록과 이전 공급물을 보존했다. SIGINT를 TEST catch가 삼킨1개는 원래 PID/start ticks를 확인해 종료하고 해당 새/tmp PG1개만 정상 중지했다.
PG 중지 도구의 root-owner 가정 실패도 기록하고 정확한 기존 pgserver TEST 배포 경로/사용자를 확인해 정리했다. 최종 회귀는 중단하지 않았다.
캡슐의 첫 시스템 Python import는 pydantic 부재로 실패했다. 새 설치본 Python으로 실행했으며 의존성/lock을 바꾸지 않았다.
최종 wrapper의 stage export import 오류도 보정·분리 기록했다. 최종 검증은 별도 새 설치/빌드/회귀 결과만 사용한다.

private 최종 audit 329참조 SHA `ccca94b338fa0d17f2867734624d18b3e6ffd78c81fdaebabb7b6a776639e16e` 및 원래 로그는
`.local/regression-evidence/operating-pod-mounts-final-20261031/`에 보존한다.
중간 실패는 `.local/regression-evidence/operating-pod-mounts-20261031/`에 분리 보존한다. /tmp 전체 삭제로 증거를 정리하지 않는다.

## 다음 필수 작업

P1-O3/R2의 로컬 Pod mount 연결은 완료했다. 실제 종단 수용은 아직 아니다.
현재 전체 operating template에 독립 compute 입력·actual member LWS/TLS recipe·이번 Pod recipe를 함께 연결하고, 필요한 최종 공급·원래 이미지 cache 재사용·현재 총량/권한/source/pin을 확인한다.
이어 같은 원래 installer/Go child/live FD에서 startup·실제 GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산·지원 다중노드를 수용한다.
완료한 캐시/설치/진단 probe를 무조건 반복하거나 가짜 Group/FD·닫힌 native probe 재채택·Unknown SQL 해제로 우회하지 않는다.
그다음 동일 P2 설치/공식 사용자 여정 → P3 배포/복구/RC → 최종 전수다.
API404·종료·누락·파일 pin·이번 TEST/ACK를 물리 반환/fence/정산 권위로 해석하지 않는다. `physical_backing_verified=false`, 첫 배포판 미완료다.
