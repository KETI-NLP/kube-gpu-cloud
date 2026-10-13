# v0.622 — 실제 두 GPU 노드의 ALL 호환성·그래픽 소비자와 발행 전 보정

기준 `aa684d7` / schema062. [직전 복구 연결](original-failure-central-stop-v0621.md) 후 실제 환경을 조사하고 독립적인 로컬 구현·시험을 마쳤다. [증거](../evidence/same-node-driver-readability-v0622-2026-10-13.json). 새 GPU/H200/클러스터는 필수가 아니다. 현재 두 노드를 사용하는 데 필요한 소프트웨어·운영 조건이 실제로 확인됐다.

## 실제 읽기 결과

기존 exact UID GPU operator helper의 승인된 read-only host root에서 same boot/prefix/native-root pin·원래 journal·NVIDIA FD와 고정 NVML 조회를 읽었다. 새 observer/권한/Pod·BPF·GPU 실행/reset·unit stop·DB 변경은 없다. 실제 사용자 TLS·제품 Ready4·Unknown180/예약·모듈 SHA는 전후 유지했다. 원래 journal2/parent 내 attempt 목록은 비어 있었고, 이를 삭제/반환/격리 증거로 쓰지 않았다.

| 실제 노드 | 현재 드라이버 | 고정 ALL mode3 | 추가 진단 |
| --- | --- | --- | --- |
| workstation1 / TITAN RTX | 610.43.02 | code0·새 probe ALLReadable | FD owner3은 선언된 인프라 PID와 일치. ALL의 추가 PID는 관찰자 자신이다. |
| spark-6bd6 / GB10 | 580.95.05 | code2·새 probe ALLReadabilityRejected | mode0/1/2는 code0. graphics 목록에 Xorg·gnome-shell PID가 있고 FD owner6 중 선언 인프라 외3개가 있다. |

FD 조회는 race1을 관찰한 일회성 진단이며 원래 kernel custody/ALL census/물리 반환이 아니다. 각 NVML 진단의 init/shutdown0을 확인했다. Compute/Graphics/MPS 부분 목록은 완전한 ALL inventory로 결합하지 않는다. [NVIDIA의 구형 13.0 헤더](https://raw.githubusercontent.com/NVIDIA/go-nvml/v0.13.0-1/pkg/nvml/nvml.h)는 Compute/Graphics/MPS 모드를 기술하고, [현재 헤더](https://raw.githubusercontent.com/NVIDIA/go-nvml/main/pkg/nvml/nvml.h)는 ALL=3을 별도로 정의한다. 동일 ABI에서 부분 모드만 성공하는 실제 차이는 구형 ALL 미지원과 일치하지만, 모든 580/GB10 조합에 대한 일반 보증은 아니다.

systemd private socket의 일반 busctl GetUnit 조회는 exit1이다. 그 실패를 unit 부재/소유권/정리 완료로 해석하지 않는다. 기존 원래 PrivateSystemdManager의 peer/FD 검증과 구별한다. helper에서 uname nodename은 Pod의 UTS 이름이지 호스트 이름이므로 API node UID/boot로 대상을 고정했다.

## 발행 전 구현

`runtime_first_driver_probe.probe`는 기존 `_Process`/`_Detail` ABI와 root-owned ELF/hash 검사를 재사용한다. 원래 current callback·scope·PID/thread를 확인하고 고정 ALL 조회의 version/mode/배열 크기·pointer/count를 검사한다. init 후 원래 current가 상실돼도 같은 metadata session의 shutdown을 수행하며 partial/unsupported/변조/cleanup 실패는 준비 성공으로 반환하지 않는다. receipt의 quiescence·물리/실행/회계 권위는 항상 false다.

공식 packet은 helper의 현재 source/SHA만 내장하고 caller code/hash와 변조를 write 전에 거절한다. 원래 native frame은 이를 S1 준비 및 ready 응답 **전에** 수행한다. 따라서 이미 확인한 ARM ALL 실패를 중앙 group 발행 이후에 처음 발견하지 않는다. 기존 실제 inventory·kernel/source/권한·CAS·usage/release/원장/Credit 경로는 그대로다. 새 authority/profile fallback·회계기·SQL·host 설치 변경은 없다.

실제 승인 helper에서 동일 저장소 helper source SHA를 실행해 AMD 성공/ARM 거절을 재현했다. 이 component 검증의 callback은 boot/prefix 현재성을 확인하는 진단이며, full original startup/custody·GPU 실행·정산을 실제 수용한 것이 아니다.

## 유지보수 영향과 아직 필요한 범위

Spark는 Ubuntu24.04/aarch64·커널6.11.0-1016-nvidia·580 계열 패키지다. 로컬 cache에 unversioned `nvidia-driver-open`/`libnvidia-compute` 610.43.02-1ubuntu1 후보가 있다. versioned 610-open 이름 부재를 후보 자체 부재로 일반화하지 않는다. 단순 두 패키지/동일 버전 의존 추가 simulation은 exit100이었다. 원래 580 패키지의 명시적 교체를 포함한 **simulation만** exit0이며, 커널6.17.0-1018-nvidia·펌웨어·DKMS·Xorg/GL/encode/decode·persistent daemon 변경을 포함한다. 후보/의존 계산 성공은 설치·GB10 지원·롤백 성공 증거가 아니다.

Spark에는47개의 배치 Pod 기록(Running42/Succeeded4/Failed1)이 있으며 cattle/Rancher/Fleet·Longhorn·GPU operator·kube-system을 포함한다. **Rancher3개가 모두 Spark에 있어 재시작 시 현재 Rancher proxy 관리 접속이 끊길 수 있다.** 제품 DB postgres-0은 원래 UID로 workstation1에 있다. Spark 재시작은 관리/스토리지 가용성 및 인프라 PID/boot·source 현재성에 영향을 줄 수 있다. 기존 hostPID/cap/read-only mount 승인과 달리 **그래픽/원격 그래픽 세션 종료·OS/커널/드라이버 변경·노드 재시작**은 영향이 추가된다. 이번에는 이를 실행하지 않았다.

실제 적용 전에 이 Spark 유지보수 범위·관리 서비스 영향과 원복 가능한 패키지/커널·스토리지/DB 보존 계획을 승인 범위에 연결해야 한다. 적용 후 current boot/인프라/native pin·source/key/epoch를 새 실행의 전향적 입력으로 검증하며 과거 원문과 Unknown을 소급 해제하지 않는다. 자동 desktop kill·driver update·reboot·새 tenant/예산 우회는 없다.

## 시험·다음 티켓

최종 같은 source1589의 관련5파일147 수집/실행/통과·신규21·literal collection/JUnit exact·경고2·fail/error/skip0이다. 실제 로컬 TEST ELF/ctypes·CPU pipe/SQLite와 합성 root/current/kernel/NVML 응답을 구분한다. 초회60pass/12fail은 pytest의 재사용 `/proc/self/fd` 이름이 다른 TEST ELF의 loader cache를 참조한 fixture 오류였고, 기존 unique TEST fd 범위로 분리해72pass를 확인했다. 제품 가드를 완화하지 않았고 예비를 최종에 합산하지 않는다. 이번 pytest DB 접촉/전체 회귀 수집·실행0·보존35DB 접촉0이다.

진단 도구의 PID1/busctl hash 비교·문자열 조합/syntax 실패와 Rancher HTTP414는 별도 보존했다. HTTP414는 원격 실행 전 거절됐으며 기존 공식 bounded stdin launcher로 같은 읽기를 완료했다. 이를 제품 실패·실제 GPU allocation/fence 권위로 표시하지 않는다.

다음 필수 P1-O3는 **Spark의 새 유지보수 범위/가용성/롤백을 확정하고 실제 ALL·headless/native gate·독립 복구를 수용**하는 것이다. 기존 pilot/Unknown/DB/PVC/원문을 보존한 수용 경계에서 실제 NRI/raw/headACK/current·다중 노드 GPU·독립 반환·기존 중앙 비영 정산→그 동일 설치 P2 사용자/설치/복구→P3 운영/RC·고정 source 전수다. 첫 배포판은 미완료이며 마친 공급/로컬 준비 반복·선택 확대0이다.
