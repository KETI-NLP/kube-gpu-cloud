# NVML 반환 backend의 아키텍처 적격성 누락 보정

## 현재 공급 보충 — 보정909/5f35f904 로컬 입력, 실제 backend 수용은 아님

[공식 입력](observation-control-offline-inputs.md) · [검증](../evidence/nvml-required-output-offline-2026-10-28.json). 아래 필수 출력 보정은 새 wheel7/AMD64·ARM64 V6 및 별도 FIRST 소스에 반영됐다. 새 설치909 SHA·합성 미기입2거절/정상0·empty2수용·capsule bytes/mode/실패·경쟁·재시작을 확인했지만 실제 host/ARM/GPU/source/중앙은 바꾸지 않았다. 아래 미공급은 당시 이력이다. 제품/scripts/TEST가 같아 직전481을 재사용하며 새 pytest/새PG0이다.

일반 DGX OS7 release 표의 다른 driver 버전이나 OS8 문서 존재를 Spark의 ALL 수정 근거로 사용하지 않는다. [OS8.1 upgrade 안내](https://docs.nvidia.com/dgx/dgx-os-8-user-guide/latest/upgrading-the-os.html)는 기술 미리보기·비생산용이고 OS7→8.1 업그레이드 미지원을 명시한다. 이번 upgrade/reimage·ALL/reset0이며 적격 실제 생산 경로·원래 source/S1·비영 중앙 정산·지원 다중노드→동일P2/P3/RC는 미완료다.

## 현재 보충 — 필수 native 메모리 출력의 미기입을0으로 채택하지 않음

2026-10-28 · 기준5822c194 · [검증](../evidence/nvml-required-memory-output-2026-10-28.json). 아키텍처 gate와 별도로 반환 inventory/공식 FIRST의 필수 출력 검사를 보정했다. [공식 API](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html)는 반환 process의 used/protected memory 필드를 정의하지만, 이번 결함은 실제 driver의 오류가 아니라 **부분 응답 시 우리 reader의 초기값 해석**이다. TEST ELF가 success/count/PID/instance 및 한 메모리 필드만 쓰는 두 경우를 만들자 두 reader에서4개 기대 거절이 실패했다. 초기 정상 empty2통과와 구분한다.

두 reader 모두 호출마다 새4096행의 `used`/`protected`를 기존 unavailable 값 `2**64-1`로 채운다. agent는 기존 `inventory()`의 숫자 계약으로 이 값을 거절한다. FIRST도 보고된 행의 가용성만 확인한다. 보고되지 않은 행의 sentinel을 검사해 실제 빈 목록을 거절하지 않으며, 완전히 기록된 비영 usage를 quiet로 요구하지 않는다. driver 성공·필드 가용성은 여전히 physical proof가 아니고 기존 current/architecture/ALL/kernel/end/fence는 유지한다. wire/API/schema·원문 replay·과거 서명은 바꾸지 않는다.

관련11전체파일481수집/실행/통과(신규15)·1443phase·exit0·249.71초·기존 warning3·실패/오류/skip0이다. 신규는 미기입 두 필드/fresh·이전 정상 조회 뒤 재호출8개, 실제 empty2개, 비영 readability2개, 실제 로컬 child exec의 미기입 거절2/empty1개다. 기존 같은 session shutdown·권한 철회/32경쟁·응답 유실/immutable Close/physical 재시작도 회귀했다. C/NVML/root/kernel 양성은 TEST이며 실제 GPU authority/클러스터 수용이 아니다. 집중10/초기4실패·2통과는481에 더하지 않는다.

정적3·제품 AST는 sentinel loop2/가용성 check1 외 동일·고정4385파일/SQL64/lock/원본11/동결45 보존·새/tmp PG teardown/그 범위 pidfile0·35DB 접근0이다. 감사37참조 SHA `441ff4df3a75a951867a21976e27b5ee166b8196fbb06a46b4828886d136a1bb`다. 개발 package909 SHA는5f35f904…로 바뀌었지만 새 wheel/캡슐·host/중앙 설치는0이다.

공식 [Spark release 표](https://docs.nvidia.com/dgx/dgx-spark/release-notes.html)를 다시 확인해도 OS7.6.0/driver580.178.04다. 최신 API 문서의 Hopper 이상 조건은 TITAN 지원 근거가 아니며 이번 실제 ALL/driver 교체/reset0이다. 기존 RM/GSP의 부분/진단 결과를 새 반환 backend로 승격하지 않는다. 다음 P1-O3/R2는 적격 실제 생산 경로→같은 실행 source/S1/Raw/headACK·기존 비영GPU/LWS·다중노드 정산→동일P2/P3/RC이며 첫 배포판 미완료다.

## 이력 보충 — 공개 API의 버전 차이와 cgroup 한도 후보 배제

2026-10-26 · 기준 `19757ad1` · [정적 검증](../evidence/nvml-contract-version-review-2026-10-26.json).

현재 backend를 막는 조건을 다시 대조하며 최신 문서의 cgroup 메모리 한도 API가 대체 경로인지 조사했다.
새 observer/setter/backend를 구현하거나 실제 ALL/reset을 재호출하지 않았다.
전체 공개 header를 내려받아 다음 차이를 확인했다. 함수 이름이 같아도 지원하는 mode는 버전별로 다르다.

| 확인한 공개 header | 명시 ALL enum3 | GetMemoryLimits_v1 | SetMemoryLimits_v1 |
| --- | --- | --- | --- |
| 580.178.04 | 없음 | 없음 | 없음 |
| 615.71.09 | 있음 | 있음 | 있음 |
| 개발 main의 고정 commit ac85dc0b | 있음 | 있음 | 있음 |

[고정580](https://github.com/NVIDIA/nvidia-settings/blob/580.178.04/src/nvml.h),
[고정615](https://github.com/NVIDIA/nvidia-settings/blob/615.71.09/src/nvml.h),
[main 파일의 마지막 변경 commit](https://github.com/NVIDIA/nvidia-settings/blob/ac85dc0b7dc4b6dd4fdcd734ccf8146581b3a160/src/nvml.h)을
각각 전체 bytes/SHA로 보존했다. main commit 시각은2026-10-07이며 main을 R580 계약으로 사용하지 않는다.
580의 기존 실제 library ALL 거절은 [기존 동일 bytes의 입력 분기 증거](current-arm-r580-mode-diagnosis.md)이며
이번에 실제 installed library/export·runtime/GPU 지지를 새로 확인한 것은 아니다.

한도 API는 지정 cgroup의 제한/사용량용이며 setter는 관리 권한을 요구한다.
615 header는 cgroup 제거 시 한도도 사라진다고 설명한다. 이 getter의0이나 setter 성공만으로
완전한 allocation/backing·공유/위임·지연/firmware 또는 지속적인 fence를 증명할 수 없다.
현재580의 고정 공개 ABI에도 없으므로 기존 physical 경로에 fallback/setter를 넣지 않는다.
이는 영구적으로 모든 GPU에서 사용할 수 없다는 단정이 아니라 **현재 수용 근거가 부족한 후보의 배제**다.

[Spark 공식 release 표](https://docs.nvidia.com/dgx/dgx-spark/release-notes.html)는 여전히
OS7.6.0/driver580.178.04/kernel7.0.0-1019이고,
[공식 OS 안내](https://docs.nvidia.com/dgx/dgx-os-7-user-guide/additional_software.html)는 Spark에580 open 계열을 지정한다.
[별도580.196.07 notes](https://docs.nvidia.com/datacenter/tesla/tesla-release-notes-580-196-07/index.html)의 존재를
Spark 호환성/ALL 수정 입증으로 사용하지 않는다. notes에서 해당 함수의 명시 수정 설명을 찾지 못했다는 것은
그 binary가 반드시 미지원이라는 증명도 아니다. 문서 안의 apt/purge/reboot 예시는 실행하지 않았다.

### 초기 판단의 정정과 실제 수행 수준

웹 find가615 header에 일치 없음이라고 반환해 main에만 한도 API가 있다고 설명한 것은 잘못이었다.
보존한615 전체 원본에서 두 선언을 확인해 바로 정정했다. 최초 임시 checker의
580 ALL enum 존재 기대와 두 번째 checker의615 API 부재 기대가 각각 AssertionError로 중단됐으며
두 원본과 실패 원인을 보존했다. 제품 검사/decoder/권한을 완화한 것이 아니다.
웹 검색 결과 부재를 전체 파일의 부재 근거로 사용하지 않는다.

최초 공개 다운로드3개는 sandbox DNS 실패(exit6)·파일 수신0이며, 제한된 공개 다운로드를 별도 허용 실행해
문서/metadata/header8개를 보존했다. 고정4352 repo파일 SHA·문서 정적 대조 감사13참조이며
**pytest 수집/실행/통과0**, actual cluster/host/GPU/source/DB/설치/전환0·새PG/35DB 접근0이다.
감사 `/tmp/gp-nvml-contract.m7SuyQas/audit-result.json` SHA
`f260d8ef2d312288f8e630c6a94b8a819256265990c747e8c770a5026b246fd8`다.
직전 고정 active64 packet/감사33참조와 SQL64/lock/원본11/동결45를 재검사했으며 제품/scripts/tests 변경0이다.
과거223/33 통과를 이번 시험으로 가산하지 않는다.

**다음 실제 단계는 변경하지 않는다:** 별도 확인 중인 활성 범위 확정 → 현재 대상/UID/boot/권한·영향 대조 →
이미 고정된 active64 자기 할당 packet1회 → private/tmp 전체 원문 내구 보존 → 기존 해석기의 실패/미관측 판정이다.
새 한도 API/드라이버 교체로 우회하지 않는다. 이 단회 자료도 적격 전체 physical composite나 실제 사용자/source/S1/
중앙 비영GPU/LWS 정산·다중노드, 동일P2/P3/RC·최종전수를 대체하지 않는다. 첫 배포판은 미완료다.

## 이전 구현·실제 검증 이력

2026-10-23 · 기준 `b4a6b0f20794c20b33b5a85439a6d033ba41fd16` · v0.829 후속 · schema064.
[검증](../evidence/nvml-physical-architecture-eligibility-2026-10-23.json) · [현재 상태](status.md).

**후속 현재:** 이 문서의 아래 미설치는 구현 당시 이력이다. [양 노드 gate 실제 설치/검증](nvml-architecture-gate-actual-install.md)에서 새 비활성 prefix75d7d814·실제 TITAN 사전 거절/임시UID 정리까지 수용했다. 중앙image/source 바인딩은 그대로이며 적격 독립 물리 backend와 P1 실제 정산/다중노드는 여전히 미완료다.

## 같은 진단을 반복하지 않고 확인한 필수 공백

직전의 실제 CPU VMA clone 성공은 부모와 자식 수명을 구분한 것이지 완전한 GPU 반환 backend가 아니다.
현재 backend의 필수 API 전제를 대조하다가 **아키텍처 적격성 검사 누락**을 확인했다.
[NVIDIA process-detail API 문서](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html#nvmlDeviceGetRunningProcessDetailList)는
Hopper 이후의 fully supported device를 적용 대상으로 설명한다. 이전에 보관한
[정확 R580 header](https://github.com/NVIDIA/nvidia-settings/blob/580.178.04/src/nvml.h)에도 같은 조건이 있고,
Turing=6/Hopper=9/Blackwell=10 상수를 확인했다. 현재 코드는 mode3 호출 성공만 확인하고 이 전제를
검사하지 않았다. **문서 범위 밖의 실제 호출 성공은 완전한 inventory 적격성 증명이 아니다.**

이는 모든 Turing GPU의 학습이 불가능하다는 판단이나 제품의 지원 목표를 자동 축소하는 변경이 아니다.
현재 NVML v1 반환 backend를 무엇으로 수용할 수 있는지의 경계다. Hopper/H200 하나를 필수 장비로
새로 지정한 것도 아니다. Blackwell도 적격 후보지만 아키텍처만 맞는다고 ALL/API·현재성·독립 end/fence가
확보되지는 않는다. 새로운 진단 profile을 추가하거나 RM 진단을 물리 권위로 승격하지 않는다.

## 실제 현재 메타데이터 — ALL 재호출 없음

같은 승인 두 노드의 현재 subject/cluster/namespace·node UID/boot·helper UID/spec/container 상태·exec
권한과 완료 parent/Secret/core4를 대조했다. 설치된 root-owned NVML 파일 신원/SHA를 확인하고 별도
helper exec에서 version/count/architecture만 읽어 원래 metadata session을 닫고 종료했다.

| 현재 노드 | 실제 driver | 실제 architecture | 현재 NVML v1 판단 |
| --- | --- | --- | --- |
| Spark/GB10 | 580.178.04 | 10/Blackwell | 아키텍처 후보. 정확 library의 기존 ALL3 거절은 여전히 별도 미해결 |
| workstation1/TITAN RTX | 610.43.02 | 6/Turing | 해당 API의 입증된 적용 범위 밖. 과거 ALL readable을 release 적격성으로 채택하지 않음 |

Spark의 실제 library SHA `7370807084c21b4a71a8a3b8a4877547975800c1ef1a933b31b3e0ed9e01c53b`는
[기존 exact R580 입력 분기 증거](current-arm-r580-mode-diagnosis.md)와 같다. 그 증거는 같은 bytes의
mode>2 거절을 분석한 것이며, 이번에 ALL을 다시 호출하거나 새 동적 branch trace를 얻은 것은 아니다.
TITAN library SHA는 `2dc828b3f5027f98e05c7607c1d8129d11bd28de4c2091c5cd7e32dbc21ec172`다.
실제38명령/원래 session35364 exit0·전후 source4128 동일이다. 새 source/S1/Raw·관측 key/export·
사용자 GPU 실행/compute/reset·host/배포/DB 변경0이며 NVML 내부 metadata 초기화 효과를 GPU 반환으로
해석하지 않는다. 이번 중앙 Credit 잔액은 새로 조회하지 않았다. 직전 Unknown180/quota2/2는 마지막
확인 이력이며 이번 작업에서 이를 변경하거나 새 사용자 실행을 발행하지 않았다.

[현재 Spark 공식 release 표](https://docs.nvidia.com/dgx/dgx-spark/release-notes.html)는
DGX OS7.6.0/driver580.178.04/kernel7.0.0-1019를 제시한다.
[공식 update 안내](https://docs.nvidia.com/dgx/dgx-spark/os-and-component-update.html)는 Dashboard를
권장 경로로 설명한다. [별도 datacenter archive](https://developer.nvidia.com/datacenter-driver-archive)의
580.196.07 등 존재만으로 Spark 호환성/ALL 지원을 추정하지 않는다. OS 재업그레이드·수동610 교체·
apt purge·서비스 중지/reset을 실행하거나 이 문서의 명령을 작업 승인으로 해석하지 않는다.

## 구현 계약

- `gpu_platform_evidence.runtime_gpu_driver.physical_architecture`가 **정확한 int9/10**만 이 backend의
  현재 적격 후보로 허용한다. bool/문자열/음수/unknown/future ordinal을 변환·범위 비교로 채택하지 않는다.
- `OriginalGPUDriverInventory`가 고정된 `nvmlDeviceGetArchitecture` 함수/ABI를 원래 library/FD/함수
  신원 검사에 포함한다. 같은 handle의 ALL 전후 architecture를 읽고 적격성·동일성을 확인한 후에만
  inventory를 반환한다. 성공해도 출력 포인터를 쓰지 않은 경우는 sentinel로 거절한다.
- 공식 FIRST v3 사전검사도 ALL 전후 같은 검사를 수행하며 첫 architecture 읽기 뒤 current를 재검사해
  철회 후 ALL 호출을 막는다. API 실패는 기존 고정 operation/숫자 status로만 전달한다.
  fresh exec의 기존 정리/응답 한도·원래 child 회수·권한/FD 검사는 그대로다.
- RM 진단과 v2 관측 전용 경로에는 이 NVML 전제를 덧붙이지 않는다. 진단을 release로 쓰지 못하는
  기존 경계는 유지한다. inventory/preclose/Raw의 wire shape·SQL/API·usage/release·원장/Credit 변경0이다.
  보존 raw replay에 현재 architecture를 삽입하거나 과거 서명을 재작성하지 않는다.

## 실패·경쟁·재시작 시험과 검토

생산 보정 전 TEST ELF에서 legacy6/8의 ALL 성공을 잘못 수용하는 **4수집/4실행/4실패**를 재현했다.
보정/형식 안정화 뒤 관련11개 전체 파일 **406수집/406실행/406통과**(신규46),1218phase,
JUnit347.236초·원래 pytest/driver exit0·실패/오류/skip0·경고3이다. 최초 감사의 경고2 집계 누락은
stdout의 실제3으로 별도 검토 감사에서 고쳤고 원본 감사/시험을 덮어쓰거나 재실행하지 않았다.
미지원/unknown/future ID·출력 미기입·API error·함수 교체·전후 architecture 변경·현재 권한 상실·
새 호출 재검사·실제 로컬 exec/FD 정리와 기존 v2/v3/physical/preclose/중앙 raw 거절 경계를 회귀했다.

실행 파일은 `test_runtime_gpu_driver`, `test_runtime_first_driver_probe`, `test_runtime_first_driver_process`,
`test_first_release_required_boundaries`, `test_runtime_first_observation_preflight`,
`test_runtime_first_vma_preflight`, `test_runtime_gpu_preclose_driver`, `test_runtime_gpu_preclose_contract`,
`test_runtime_gpu_physical_fact`, `test_runtime_gpu_host_execution`, `test_runtime_gpu_host_execution_stages`의
11개 전체 `.py` TEST 파일이다. 로컬 C/NVML·kernel/physical 양성은 TEST이며 실제 GPU 반환이 아니다.
API/PG 회귀는 기존 conftest의 새 `/tmp` session fixture를 사용했고 teardown이 통과했으며 해당
fresh PG 디렉터리 잔여0을 확인했다. 원래 PG PID를 별도 관측했다고 주장하지 않는다.
보존35DB 접근/시작/migrate0·전체 프로젝트 수집/실행0·과거475 합산0이다.
Ruff6파일/format-check6파일·mypy3모듈·diff가 통과했고 최종 시험 중 source4128 SHA가 동일했다.
검토 감사89참조/SHA는 연결된 증거에 기록했다.
마무리 검토에서 그89개 참조의 바이트/SHA·추가 상대 링크20개·JSON/diff를 검증했다.
최종 시험 manifest4128파일 중 문서8개만 이후 달라졌고 제품/TEST 포함 나머지4120개는 같으며,
새2파일도 설계/증거뿐이다. 문서 편집 뒤 시험을 재실행하거나 새 통과 수를 더하지 않았다.

## 미완료 조건과 다음 개발·시험

**새 gate는 개발 소스에만 있고 실제 ARM891/중앙image에는 아직 설치되지 않았다.** 해당 설치를 새
적격성 검사 통과로 표시하지 않는다. 무엇보다 현재 두 GPU를 기존 NVML v1만으로 수용하는 경로는
충족되지 않았다. 추가 Kubernetes 권한·reader 갱신·단독 VMA 진단 반복으로 이 공백을 닫을 수 없다.

다음 **P1-O3/R2 필수 backend 적격성**은 현재 driver/device에 대해 공급자가 보장하는 경로 또는
allocation/end/fence·공유/위임·FD/VMA·지연 완료를 모두 닫는 동등한 독립 생산자를 확정·구현·검증하는
것이다. 단순 부분 목록 합집합·RM quiet·reset 재시도·API 부재로 대체하지 않는다. 현재 두 GPU 지원과
실제 다중노드 목표를 삭제하거나 CPU만의 첫 배포판으로 축소하지 않는다.
그 다음 정상 admission/원래 source·FD 전향 실행창에서 보정 포함 공식 산출물·같은 실행 S1/Raw/
archive/headACK/유실·재전송·재시작/current·적격 물리 증거/비영 GPU 중앙 정산·다중노드를 수용해야 한다.
Unknown을 timeout/SQL/새 프로젝트로 우회하지 않고 모든 역사 Unknown=0도 새 종료 조건으로 삼지 않는다.
동일 설치P2·P3 실제 무결성/공동 복구/RPO-RTO·동시/in-flight/최종 전체 회귀/RC는 남는다.
**첫 배포판 미완료**다.
