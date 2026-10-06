# v0.382 — 실제 CRI handler 선언과 배포 진입점

기준 `4dddf83`, 제품 소스 v0.379·DB schema062 유지. 실제 image350/node payload9b8e9c8/
native pair365는 새 개발 설치물이 아니다. [검증](../evidence/runtime-declared-handler-audit-v0382-2026-10-07.json).
이번 증분은 실제 읽기 전용 진단과 계약 검토이며 제품 구현·실제 GPU 수용을 주장하지 않는다.

## 실제 확인 범위

2026-10-06 14:49:01 UTC 두 노드의 고정 RKE2 생성 TOML을 읽었다. version3/imports1이며,
읽기 전후 파일 신원이 일치했다. 생성 파일만으로 실행 daemon의 설정을 판정하지 않았다.
14:56:13 UTC 같은 subject/namespace/node UID·boot/helper UID를 전후 재검사하고, 기존 RO
host-root helper에서 고정 RKE2 `crictl`의 `info`를 읽었다. endpoint는
`unix:///run/k3s/containerd/containerd.sock`, config는 `/dev/null`, timeout은10초다.
전체 설정·info·registry 자격은 원격 자식 메모리 안에서만 처리하고 선택 metadata만 출력했다.

| 두 노드의 CRI 선언 handler | runtime type | 설정된 binary basename |
| --- | --- | --- |
| nvidia | io.containerd.runc.v2 | nvidia-container-runtime |
| nvidia-cdi | io.containerd.runc.v2 | nvidia-container-runtime.cdi |
| runc | io.containerd.runc.v2 | 미지정 |
| runhcs-wcow-process | io.containerd.runhcs.v1 | 미지정 |

전후 API 목록의 RuntimeClass는 crun/nvidia/nvidia-cdi/nvidia-experimental/nvidia-legacy 다섯이다.
두 endpoint의 응답에는 정확한 플랫폼 native runtime type/path 선언이 없고 플랫폼 RuntimeClass도
없다. 이것은 선택된 endpoint의 **선언** 확인이다. basename은 실행파일 provenance가 아니며
숨은 alias의 부재·모든 런타임 경로의 부재·할당·GPU context·반환·fence를 증명하지 않는다.
다른 기존 RuntimeClass와 handler의 불일치를 이 범위에서 변경하지 않았다.

기존 helper에서 총10회 read-only chroot 진단을 수행했다. 최종 CRI 확인은 두 노드 성공이다.
CRI info CLI 시도는4회다. 첫 고정 K3s 파일 부재, private wrapper의 잘못된 문자열 치환에 따른
중복 TOML 조회/O_EXCL 거절, bare timeout 시도의 상태 거절, unset binary 처리의 parser 거절을
보존했다. 이들은 제품 pytest 실패가 아니며 실패한 시도의 세부 원인을 추가로 단정하지 않는다.
wrapper 보정은 마지막 outer exec 한 줄만 제거했고 기존 로그/receipt를 덮어쓰지 않았다.

실제 새 Pod/RuntimeClass/CNI/native task/host 설정/NET/GPU/DB DML/RBAC/자격/Unknown 변경0,
보존35DB 접촉0이다. 이미 승인된 host 조합은 다시 묻지 않았다. 실행 전 자동 검토에서 거절된
추가 NET 생성은 기존 helper로 우회하지 않았다. 이번 CRI 조회는 읽기 전용 진단이다.

## 왜 handler 추가만으로는 연결되지 않는가

기존 native `creatorport`는 `GPU_PLATFORM_ORIGINAL_CREATOR_PIDFD`로 상속받은 원래 creator를
검사한다. `crihook`은 같은 creator가 별도로 등록한 전체 승인 protobuf와 보유 연결을 요구한다.
Python `OriginalDaemonProcess`는 원래 creator가 기동한 private daemon을 검증하며 host RKE2
설정·kubelet endpoint를 자동으로 변경하지 않는다. 기존 RKE2 containerd가 이 Python creator의
자식인 것처럼 간주하거나 PIDFD/등록/lease/current 조건을 생략하지 않는다.

GPU node는 GPUSpec과 trusted current reader를 요구한다. publisher/head/ACK는 원래 issuer가
발급한 raw를 전달·검사하는 기존 경로이지 물리 할당 구현이 아니다. source/key 이름을 생성하거나
CPU reader를 GPU provider로 대체하지 않는다. 따라서 누락은 더 높은 Kubernetes 권한만의 문제가
아니라 실제 cooperating allocation issuer/current provider와 운영 실행 진입점의 미연결이다.

다음 구현은 원래 allocation effect/result를 기존 signed journal·source 현재성·중앙 permission과
연결하고, 하나의 original creator/enrollment/creation lease/native dispatch를 유지하는
kubelet-facing CRI 실행 경로를 구현한다. 기존 중앙 usage/release·원장·Credit을 재사용한다.
단순 RKE2 handler append, ordinary CRI와 별도 runc의 중복 실행, default-positive provider는 제외한다.
독립 deadline/launch fence/physical release issuer도 실제 effect를 검증해야 한다. 프로세스 이름
분리나 BPF open/mknod 제한만으로 GPU context 회수·독립 반환을 발급하지 않는다.

global RKE2/kubelet/CRI endpoint 변경·공유 CNI cache/socket mount는 기존 임시 host 조합과 다른
영향이다. 구현과 적용 계획을 먼저 구체화하고 기존 승인과 대조한다. 현재 진단은 그런 변경을
허가받았거나 실행한 것으로 기록하지 않는다. 과거 raw 누락을 새 source로 소급 채우지 않는다.

## 회귀와 다음 필수 작업

원래 v381 source1,213/400파일9,854의 비중복4묶음은 같은 session86159에서 계속 실행 중이다.
새 pytest 실행0이며 이전575 통과·중간 PASSED 로그를 최종 통과 수로 올리지 않는다. 새 `/tmp`
PostgreSQL만 쓰고 고정 소스를 변경하지 않았다. 원래 terminal 뒤 정확한 실행/통과/실패/오류/skip를
확정하고 결함 보정 후 관련 회귀를 수행한다. 성장 중 로그/XML은 완결 SHA로 기록하지 않는다.

중앙 상태의 마지막 조회는 v381의14:06:33 UTC READ ONLY다. 이번 handler 조회가 그 timestamp를
갱신하지 않는다. 적격0/Unknown 예약·Credit1/usage·ledger0/독립 source·원문0은 이전 실측이다.
지정 custody path 부재나 API404를 GPU 물리 반환/fence로 해석하지 않는다.

다음은 원래 전수 종료/보정 → **P1-O3 실제 issuer/current provider와 운영 CRI 연결 구현·시험** →
same CPU/GPU 독립 집행·비영 중앙 정산/멀티노드 → 동일 offline P2 공식 API/CLI/worker 여정 →
actual P3 복구/RPO/RTO·고정 RC다. 첫 팀 배포판은 미완료다. missing software를 외부 승인 문제로
넘기거나 새 DB/tenant로 기존 Unknown·상위 예산 위험을 우회하지 않는다. 선택 기능 추가 없음이다.
