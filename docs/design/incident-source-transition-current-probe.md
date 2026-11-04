# 사고 source 전환과 현재 GPU 진단

2026-11-04 · 기반 `4b5d6ec6` · v0.829 후속 / schema067 유지.
[검증 자료](../evidence/incident-source-transition-current-probe-2026-11-04.json).

원래 사고의 양 노드 source 전환과 실제 After의 중앙 보존을 완료했다. 별도 현재 장치 진단에서는
TITAN RTX와 GB10 모두 자체 CUDA context·4KiB 메모리 검증과 정리에 성공했다.
이 진단은 중앙에 보존할 적격 서명 driver journal이 아니다. 독립 최종 심사와 사고 회계는 남아 있고,
원래 ExecutionUnknown·GPU 예약2·Credit hold180·호출 slot0은 그대로다.

## 원래 source와 After 연결

기존 공식 material v2와 FIRST CLI를 설치본967에서 실행했다. 같은 source ID 네 개의
revision을9→10으로 CAS 전환하고, 새 epoch/key·실제 After boot·같은 node/GPU·설치 신원을 결속했다.
기존 allocation/operational release 의미와 중앙 회계 경로는 변경하지 않았다.

| 노드 | 실제 After boot | 전환과 현재 자격 | 원문 보존 |
| --- | --- | --- | --- |
| workstation1 | `ae9485a9-9073-4a85-97d5-53bdae5f5be2` | source2개10세대·구 자격401 | 이전41·새63파일 |
| spark-6bd6 | `7b06cbeb-57cc-42ae-a81f-ead108aa6ca5` | source2개10세대·구 자격401 | 이전41·새56파일 |

각 등록의 동일 요청 replay와 빈 FIRST를 확인했다. 새 outbox의 retained/ACK는 모두0이며,
유실된 과거 할당·반환·사용량을 새 세대로 재구성하지 않았다. 키와 source token은 원래 노드에 남는다.
gp_api READ ONLY/verify-full TLS로 현재4행과 불변9/10세대 이력을 대조했다.

workstation1의 첫 등록은 임시 관리자 token 경로 `/dev/shm`의 공유 쓰기 ancestor 검사에서 거절됐다.
비밀 없는 파일로 `/dev/shm` 거절과 `/run`의 tmpfs/0755 허용을 실제 확인했다. 중앙9세대와 원래
부분 material을 조회한 뒤, 같은 키·불변 요청을 `/run` 아래 private 메모리 경로로 재개했다.
키 재생성이나 경로 보안 검사 완화는 없고 임시 token은 삭제했다. 처음의 실패 기록도 보존했다.

원래 Prepared와 두 전체 Before→Dispatch→After journal을 공식 observe API에 보존했다.
같은 멱등키의 동일 receipt와 `KernelTransitionsRetained/current=true`를 확인했다.
현재 driver 입력2개와 `source_handover_ready=true`가 연결됐지만, probe receipt와 readmission cut은 없다.
source·서명·ACK만으로 실제 fence나 예약 해제를 승인하지 않는다.

## 장치 접근 실패와 제품 보정

첫 workstation1 공식 probe는 GPU를 배정받지 않은 비privileged 검사 Pod에서 실행했다.
실제 journal은 Dispatch1만 남고 CLI가 exit1로 끝났다. 같은 scope의 호스트와 설치 모듈은 일치했지만,
같은 프로세스에서 NVIDIA 장치3개를 단순 open/close한 진단은 모두 EPERM이었다.
hostPID·host mount·CAP만으로 컨테이너의 장치 접근 제한이 사라지지 않았다.
이 실패를 driver 고장이나 GPU 반환 성공으로 해석하지 않고 원래 journal을 그대로 보존했다.

`incident_driver.device_access`를 추가해 실제 `/dev` dirfd와 NVIDIA control/UVM/대상 장치를
read/write로 열 수 있는지 **CUDA Dispatch 전에** 검사한다. root 소유·문자 장치·link·major/minor와
경로/열린 FD의 신원을 대조하고 자기 FD를 닫는다. IOCTL·CUDA·권한/cgroup 변경은 하지 않는다.
실패하면 sequence0이라 같은 빈 journal을 재개할 수 있지만, 이미 Dispatch된 journal은 계속 재발행을 거절한다.
이 보정은 로컬 구현·시험까지 완료했고 실제 노드의 설치본967에는 아직 공급하지 않았다.

GPU1을 명시 요청한 별도 검사 Pod는 기존 maintenance guard가 서버 dry-run에서 거절했다.
PSA 경고와 실제 guard 거절을 구분했으며 Pod 생성·GPU 배정·guard 예외 추가는0이다.
사전 생성된 자기 NetworkPolicy만 원래 UID/RV로 정리했다.

## workstation1 관리 Pod 복구와 별도 CUDA 진단

SSH의 실제 `nvidia-smi`는 원래 TITAN RTX와610.43.02를 정상 조회했다. GPU operator의 toolkit init은
모듈 복구 전06:15의 host driver 탐지 실패 후 `.driver-ctr-ready`를 계속 기다리고 있었다.
node의 pre-installed 표기와 실제 탐지 결과를 대조했다. NVIDIA는 사전 설치 driver 사용과 자동 탐지를
[공식 설치 안내](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/getting-started.html)에 설명한다.
현재 오류 원인은 해당 노드의 실제 초기/후기 로그와 호스트 조회로 확인했다.

Pending인 원래 toolkit Pod 하나를 UID/RV 조건으로 삭제했다. 원래 DaemonSet의 같은 template이
새 UID `c5b1a344-8d00-4f70-a574-427d154efdc3`를 만들었고 driver-validation과 toolkit Ready를 확인했다.
기존 operator의 정상 초기화 과정에서 장치 링크 생성 로그가 남았다. driver 버전·ClusterPolicy·RBAC·
guard 수정, 추가 reboot/reset은 없으며 readiness 파일을 임의로 만들지 않았다.

복귀한 toolkit과 Spark의 기존 helper에 **공개 scope만** 전달해 설치본의 고정 CUDA 자식을 단회 실행했다.
각 노드의 실제 host snapshot·버전 libcuda SHA와 현재 API 입력을 전후 대조했다.
context 생성→4,096바이트 할당→패턴 채움→동기화→호스트 복사/검증→메모리 해제→context 파괴의
7호출 모두 status0이었다. 4KiB는 명시적 buffer 크기이며 내부 context 전체 사용량 상한은 아니다.

관리자/source 자격·private key를 GPU operator에 전달하지 않았고 source 키도 읽지 않았다.
별도 진단에는 공식 부모의 현재 권한 검사와 서명 journal 보존 전체가 없으므로 중앙 driver-retain에
제출하지 않았다. 실패한 원래 Dispatch를 새 directory의 성공으로 대체하지도 않았다.

## 시험과 보존

관련5개 전체 파일 **199수집·실행·통과**, 신규14·실패/오류/skip/중복0이다.
장치 거절·누락·symlink·잘못된 소유자/유형/link/번호·경로와 FD 교체, FD 정리,
Dispatch 전 실패/빈 journal 재개와 기존 Dispatch 후 timeout·응답 유실·권한 철회·재시작을 검증했다.
이 pytest의 CUDA/host는 TEST이고 API·새 `/tmp` PostgreSQL·서명 journal은 실제 로컬이다.
별도 실제 GPU 진단2건을 pytest 통과 수에 더하지 않는다.

정확 수집/JUnit ID와 전후2,440 SHA, Ruff/format2·mypy1을 대조했다.
전체 **35,461은 수집만** 했고 전수 실행/통과는0이다. 이전185 등 과거 통과를 합산하지 않았다.
자기 임시11UID 정리·자기 quota/Pod0·기존 NetworkPolicy3개 보존, 노드3/DB5 Ready와
Longhorn10 healthy/3복제를 확인했다. 기존 toolkit Pod1 교체는 임시11UID 정리와 별도다.
SQL001..067·uv.lock·원본11/동결45·원래92 SHA쌍·기존 감사 참조를 보존하고 보존35DB는 시작하지 않았다.

## 다음 구현과 시험

다음은 **현재 권한 검사와 source10 서명을 갖춘 적격 driver journal**을 실제 운영 실행 경로에 결속하고,
독립 최종 심사·기존 중앙 운영 부담/hold/quota/호출 slot 원자 사고 종결을 완성하는 것이다.
관리자 자격의 무분별한 복사나 guard 우회 없이 실행 경로를 정하고, 현재 principal이 관리자1개뿐인
상태를 자기 심사로 넘기지 않는다. 필요한 정식 신원 등록·심사 경로와 실패/경쟁/재시작 시험을 구현한다.
완료 source 회전·reboot·Before·백업·별도 진단을 반복 출시 gate로 삼지 않는다.
이어 실제 P1 비영 정상 정산/다중노드 → 같은 설치 P2 → P3/고정 RC를 수용한다.
