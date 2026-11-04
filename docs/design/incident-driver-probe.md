# 사고 복구용 자체 CUDA context 검증

2026-11-04 · 기반 `563f5c42` · v0.829 후속 / schema067 유지.
[유지보수 이력](incident-maintenance-history.md) · [중앙 실행 격리](incident-launch-quarantine.md).

후속 [source 전용 현재 입력 읽기](incident-driver-source-read.md)는 관리자 token을 노드로 복사하지 않고
기존 release source 자격으로 자기 node 입력만 조회하는 공식 위임·`--source-read`를 제공한다.
5분·현재 source/위임자/plan 재검사를 추가하지만 기존 journal 형식·중앙 보존·독립 심사·권한 false는 유지한다.
관련375통과/신규34이며 이 변경의 실제 공급·적격 journal 수용은 아직 없다.

최신 [source 전환과 실제 진단](incident-source-transition-current-probe.md)은 양 GPU의 별도 실제 CUDA 진단과
장치 접근 실패를 구분한다. 제품 부모에 `/dev` dirfd·대상/control/UVM의 실제 RW 접근·문자 장치/신원 검사를
추가해 CUDA Dispatch 전에 거절한다. 거절은 sequence0을 보존하며 기존 Dispatch 재발행 금지는 유지한다.
관련199통과/신규14이고, 실제 설치본967에는 이 사전 검사 보정이 아직 공급되지 않았다.
실제 별도 진단2건은 서명 driver journal과 중앙 수용을 대신하지 않는다.

후속 [호출 slot 현재 cut](incident-invocation-cut.md)은 원래 미확정 호출 실행 신원을 사고 계획에
포함한다. 응답 철회 같은 실행과 무관한 metadata 변경만으로 유지보수/probe를 다시 요구하지 않는다.

후속 [source 세대 전환과 재수용 입력](incident-source-handover.md)은 불변 등록 이력·원래 자격 교체/철회를
현재 driver 서명에 연결한다. 진단 probe와 최종 권한을 구분하며 source 철회 뒤 현재 cut만 제거한다.

현재 사고의 driver 재수용 판단에 필요한 자체 context 검증을 공식 API/client/CLI와
노드 실행기에 연결했다. 새 context의 제한된 메모리 동작과 정리가 성공했다는 기록이며,
과거 실행 종료·노드 fence·장치 전체 반환이나 사용자 GPU 정산을 대신하지 않는다.
이 증분은 원래 Unknown·예약·Credit 보류와 중앙 실행 격리를 해제하지 않는다.

## 유지보수와 현재 source 연결

중앙 입력은 현재 사고 계획·등록 장치·source와 보존된 유지보수 After를 결합한다.
기존 maintenance journal을 수정하지 않고 별도 `incident-driver-probe/v1` 서명 journal에
maintenance ID/원문 SHA/head·plan SHA·quarantine SHA·cluster/node/boot·장치 UUID/PCI/번호·
현재 source ID/epoch/revision/등록 SHA/공개키와 CUDA library 경로/SHA를 고정한다.

유지보수 metadata 검토 전후에도 원래 `KernelTransitionsRetained` 사건을 anchor로 사용한다.
source가 바뀌면 현재 등록과 일치해야 하며, After 보존 전에 source 키가 회전했다면 새 probe는
그 현재 키로 서명한다. 이전 maintenance 서명이나 유실된 과거 owner/FD를 재구성·채택하지 않는다.
현재 입력이 없거나 철회됐어도 기존 probe 이력은 조회할 수 있지만 `probe_current=false`다.

## 제한된 노드 실행

공식 노드 모듈 `gpu_platform_agent.incident_driver`는 `plan`, `run`, `status`를 제공한다.
plan은 현재 중앙 입력과 명시적인 library 경로/SHA로 private binding을 만들고 GPU를 호출하지 않는다.
run은 root 소유·private·단일 link인 `/var/lib/gpu-platform` 아래의 내구 키와 journal을 사용한다.
symlink를 따라 library를 선택하지 않으며 root 소유·쓰기 제한·정규 ELF의 원래 FD와 SHA를 유지한다.
library는 x86_64/aarch64 시스템 경로의 숫자 버전 `libcuda.so`만 지원한다.

부모는 현재 중앙 입력·호스트 snapshot·library 신원을 확인하고, Dispatch를 fsync한 뒤
고정 Python 자식을 실행한다. 자식에는 binding·공개 호스트 신원·원래 부모 PID와 library FD만
전달한다. source private key·운영자 토큰·CA 자격이나 caller program은 전달하지 않는다.
자식은 상속 FD를 되감아 library hash를 재검사하고 고정 CUDA symbol만 로드한다.

장치는 caller ordinal이 아니라 UUID와 PCI를 대조해 선택한다. 각 장치에서 자체 context를 생성하고
명시적인 4,096바이트 buffer에 고정 패턴을 채워 동기화·호스트 복사·비교한 뒤 그 buffer와 context만
정리한다. application kernel·임의 프로그램·과거 handle·GPU reset은 사용하지 않는다.
4KiB는 명시적인 buffer 크기이며 **driver 내부 context 할당의 전체 상한이 아니다**.
memset 등의 driver 내부 GPU 작업이 없다는 주장도 하지 않는다.
호출 계약은 NVIDIA [context](https://docs.nvidia.com/cuda/archive/12.9.0/cuda-driver-api/group__CUDA__CTX.html)와
[memory](https://docs.nvidia.com/cuda/archive/12.9.0/cuda-driver-api/group__CUDA__MEM.html) API에 맞춘다.

자식은 동일 PID/TID·boot·40초 기한을 각 일반 호출 전에 확인하고 부모는 45초 timeout을 둔다.
샘플링 조건이 철회되어도 자기 소유 handle의 정리는 시도하되, 불확실한 destructor를 재호출하지 않는다.
실패한 호출이나 정리는 Completed를 만들지 않는다. 부모가 사라지면 자기 진단 자식만 종료되도록
`PR_SET_PDEATHSIG`를 설정하고 전후 원래 부모를 대조한다. 이는 host 설정이나 GPU 반환 증거가 아니다.
[Linux 부모 종료 신호 계약](https://man7.org/linux/man-pages/man2/PR_SET_PDEATHSIG.2const.html)을 사용한다.

## 내구 기록과 재시작

journal은 `DriverProbeDispatch`와 `DriverProbeCompleted` 최대2기록/128KiB다.
Completed는 정해진 CUDA 호출 순서와 엄격한 정수 status0, 고정 패턴 SHA, 같은 호스트 전후 SHA를
요구한다. 부모도 자식 종료 후 호스트·library 원래 FD·내구 경로와 현재 중앙 권한/source/plan을
재검사한 뒤 Completed를 기록한다.

Dispatch만 남으면 불확실 상태로 보존하고 같은 journal에서 CUDA를 재발행하지 않는다.
Completed의 응답이 유실되면 원래 journal을 재생해 과거 결과만 반환한다. 현재 source/권한이
달라졌다고 새 CUDA 동작을 수행하지 않는다. 새 directory로 원래 불확실 실행을 완료한 것처럼
대체하지 않으며, 이 계약을 host 전체의 전역 exactly-once 하드웨어 보장으로 확대하지 않는다.

## 공식 중앙 경로와 독립 검토

| 공식 경로 | 동작 |
| --- | --- |
| GET `/api/v1/user-serving-deployments/{id}/incident/driver-probe` | 현재 입력과 보존 이력·현재성 조회 |
| POST 같은 경로 | 현재 권한·revision CAS·멱등키와 현재 source 서명의 최대2 journal 보존 |
| POST 같은 경로의 `:review` | 원래 probe ID/receipt SHA·현재성을 검사하는 독립 관리자 검토 |
| `gpuctl serving incident-driver-probe` | 공식 조회 |
| `gpuctl serving incident-driver-retain` | private evidence 파일 보존 요청 |
| `gpuctl serving incident-driver-review` | 독립 검토 요청 |

중앙은 기존 principal/Credit/deployment/group/workload/예약 잠금과 불변 group journal·
operations 멱등 기록·감사를 재사용한다. group당 보존 receipt 하나만 허용하고 동시 같은 key는
같은 응답으로 수렴한다. 감사 실패는 receipt와 함께 rollback된다. 권한은 멱등 재생 전에도 검사한다.
사고/재계획/유지보수/reboot/probe 기여자는 probe 심사를 할 수 없다.

상태는 `DriverProbeRetained` 또는 `DriverProbeReviewed`이며 권한8개는 모두 false다.
library 선언과 서명만으로 host 실행의 진실성이나 장치 반환을 보증하지 않는다.
중앙 격리 해제·reserve/hold/slot 해제·정상 사용량 생성·원장/Credit 차감은 이 API에 없다.

## 시험과 실제 수준

[검증 기록](../evidence/incident-driver-probe-2026-11-04.json)에 고정 소스의 수집/JUnit/종료와
보존 검사를 기록한다. CUDA 함수는 모두 명시적 합성 fixture이며 실제 GPU library를 로드하지 않는다.
새 `/tmp` PostgreSQL의 공식 API·잠금·감사·멱등성과 내구 서명 journal은 실제 로컬 시험이다.
자기 부모 종료 시 자기 자식이 끝나는 검사는 실제 로컬 CPU 프로세스로 수행한다.
이 증분의 실제 cluster 조회·설치·host 서비스 변경·reboot·GPU/제품 DB 회계 쓰기는 없다.

고정 관련9전체파일 **258수집/실행/통과**·신규41·실패/오류/skip/중복0이다.
두 pytest 묶음120/138의 정확 수집/JUnit ID·각 exit0과 전후2,304 SHA 불변을 대조했다.
Ruff/format11·mypy10을 통과했다. 전체 **35,250수집만/전수 실행·통과0**·이전35,209 ID 보존이다.
예비 중단/fixture 실패와40통과·선택4통과는 최종258에 가산하지 않는다.
원래92 SHA쌍·SQL001..067/lock·원본11/동결45·보존35DB 비기동/잔여 임시PG0을 감사했다.

## 다음 필수 작업

실제 guard·구세대 발행 명령/host 경로·유지보수 전후 신원과 이 probe를 연결한 현재 장치 재수용,
독립 최종 심사와 기존 중앙의 운영 부담·hold/quota/호출 slot 원자 사고 종결을 완성한다.
필요한 공급·내구 key·보존 DB/원문 backup/복구와 실제 DB isolation/영향·기존 승인을 대조해
같은 장치 실제 복구를 수용한다. 이어 새 사용자 GPU 비영 정상 정산·지원 다중노드 → 동일 설치
P2 공식 여정 → P3 복원/운영/RC를 마친다. 선택 backing/firmware 연구나 반복 공급·전수·routine
재승인을 새로운 출시 조건으로 추가하지 않는다.
