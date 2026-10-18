# v0.728 — 예약 전 driver 실패 식별·현재 지원 경로 대조

2026-10-18 KST. 기준b48eb07/schema062. 실제 CPU 제품718·설치된 패키지 source5bdb283/ARM 설치724와 [이전 V6 operator 복구](installed-v6-owner-loss-acceptance-v0726.md)는 보존했다. [코드·시험·실제 원문](../evidence/pre-reserve-driver-status-v0728-2026-10-18.json). **사용자 GPU 실행·물리 반환·중앙 정산·첫 배포판 수용은 아니다.**

## 연결 경로 검토와 실제 선행 조건

공식 `OriginalInstallerStartup`→원래 native frame은 `runtime_first_driver_probe.probe_execution`을 bootstrap Ready/S1 준비·중앙 예약 전에 실행한다. opt-in V6의 kernel/module/BTF/ops readonly 검사 뒤 기존 고정 NVML ALL3 검사가 계속 필수다. 따라서 V6 hook/128핀의 operator 복구 성공만으로 실제 사용자 실행을 시작할 수 없으며, source binding/epoch만 새 payload로 바꾸는 것은 이 선행 조건을 해결하지 못한다. 구현 필요 없는 source 회전·설치를 반복하지 않았다.

같은 cluster/subject·node UID/boot/helper·제품718/원래 UID·설치 경로22개/source196을 재검사했다. 이미 승인된 원래 helper의 root·고정 ctypes Process32/Detail24·실제 library ELF SHA로 metadata 조회만 수행했다. 각 metadata init/shutdown0·전후 library/boot/current를 확인했다. 사용자 GPU 계산/메모리 작업·새 hook/pin·host 파일/권한/sysctl·driver/OS·source/key/epoch·예약/DB mutation0이다. ELF 원문·kernel 주소·비밀은 내보내지 않았다.

| 실제 노드/driver | compute0 | graphics1 | MPS2 | ALL3 | invalid4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| workstation1 / 610.43.02 | 0 | 0 | 0 | 0 | 2 |
| spark-6bd6 / 580.178.04 | 0 | 0 | 0 | 2 | 2 |

이는 **읽기 API의 상태코드**다. WS1의 성공은 idle·전체 물리 반환·allocation/fence 권위가 아니며 Spark의2를 단순 Kubernetes 권한 부족이나 GPU 고장으로 단정하지 않는다. 고정 ABI에서 다른 mode0/1/2가 성공하고 root의 ALL3이 거절되는 현재 지원/계약 차이를 확인했지만 드라이버 내부 원인을 추측 보정하지 않았다. 부분 모드 합집합·RM USER-only·V6 metadata 균형으로 ALL을 대체하지 않는다.

NVIDIA의 [현재 헤더](https://raw.githubusercontent.com/NVIDIA/go-nvml/main/pkg/nvml/nvml.h)는 ALL=3을 정의하지만 그 최신 문서만으로 고정된 이전 라이브러리의 구현을 보증할 수 없다. [버전13.0 헤더](https://raw.githubusercontent.com/NVIDIA/go-nvml/v0.13.0-0/pkg/nvml/nvml.h)와 보존된580 헤더의 mode 설명은 현재 헤더와 다르다. NVIDIA의 [DGX OS driver 지침](https://docs.nvidia.com/dgx/dgx-os-7-user-guide/additional_software.html)은 Spark에 R580 open module 계열을 명시하므로 최신 헤더/WS1 성공만 보고 Spark를 다른 branch로 강제 교체하지 않았다. 이 문서 비교를 새 actual 지원/반환 증거로 쓰지 않는다.

## 필요한 최소 구현

[공식 probe](../../scripts/runtime_first_driver_probe.py)의 generic 실패만으로는 invalid argument와 no permission을 구분할 수 없었다. 기존 읽기 호출6종의 **고정 API 이름과 숫자 uint32 nonzero 상태**만 `NVMLCallRejected(ValueError)`에 보존한다. 성공0은 기존 경로로 계속 진행한다. 모르는 operation·bool/음수/범위 밖/문자열 status는 기존 generic 오류로 거절하며 외부 error string·library 경로/SHA·자격을 예외에 넣지 않는다.

입력 scope/ELF pin·원래 PID/TID/current·ALL3/구조체/배열·driver version·앞뒤 device count 검사는 그대로다. init 전에 원래 shutdown handle을 잡고 같은 metadata session을 finally 정리한다. 초기화·조회·shutdown 오류 모두 nonzero로 거절하며 원래 query를 재전송하거나 다른 mode/provider로 fallback하지 않는다. 성공 report shape·false authority flags·중앙 API/CAS/원장/Credit·SQL schema는 불변이다.

제품 변경은 이 script1개, TEST는 기존 C ABI fixture의3/4 오류 두 개와 신규13case가 있는2파일뿐이다. source1713 중 나머지1710개·패키지payload756·native 입력은 같다. 따라서 이 오류 보고 보정 때문에 capsule/native/CPU image를 다시 만들거나 source/epoch를 회전하지 않았다. 실제 설치된 API/worker를 최신 operator script까지 배포한 것으로 표시하지 않는다.

## 보정 코드의 실제 실행과 보존

Spark의 원래 설치39모듈/package manifest를 검증한 뒤 같은 공식 probe script를 메모리에서 실행했다. package overlay·새 source 모듈·host 파일 저장은 없다. 실제 V6 readonly 호환 검사는 통과했고 ALL query에서 다음의 안전한 예외를 식별했다.

`FirstDriverALLReadabilityRejected:nvmlDeviceGetRunningProcessDetailList:2`

`probe_accepted=false`, `central_reserve_attempted=false`다. 원문 wrapper의 actual exit0은 **거절 진단을 정상 수집했다는 뜻**이며 ALL 성공/예약 승인으로 세지 않는다. metadata init/shutdown은 있으므로 driver 무효과라고 표시하지 않지만 사용자GPU/S1·새 hook/pin·source/정산0이다.

후속 실제 사용자 TLS GET/설치39 SHA·제품718 원래4Pod/Deployment UID Ready/restart0·node/helper/boot·DB/PVC/non-release·22prefix/196source를 확인했다. ExecutionUnknown/rev6·예약active·Unknown180µC/Credit held180/차단·source0/report없음/releasefalse가 유지된다. 보존35DB·수동SQL/Unknown 해제·새 프로젝트/설치로 예산 우회0이다.

## 실패·경쟁·재시작 회귀와 정확한 집계

최종 관련10파일 **442수집/442 call/442종료/442통과·신규13·실패/오류/skip0·경고2·actual exit0·356.00초**다. collection/raw phase JSONL/report/JUnit ID·source1713 전후SHA를 독립 대조했다. 신규13은 init/query/shutdown의 닫힌 code1/2/3/4/13, untrusted 필드 redaction, 거절 뒤 fresh read/current 재검사를 포함한다. 기존32병렬 driver 조회·권한/원래 FD 상실·부정확 ABI/배열·metadata 재시작·원래 bootstrap/current·독립 physical source 경계도 회귀했다. PostgreSQL 필요 사례는 새 `/tmp` fixture·실제 API/원래 journal/outbox/mTLS를 사용하지만 GPU/privileged 양성은 TEST이며 실제 반환 권위가 아니다. 예비35 통과는 최종442에 더하지 않는다.

정적10명령(ruff check/format·mypy680·OpenAPI/PodResources/NRI/CRI·문서·전체 collection·diff)은 각각 actual exit0이다. 첫 도구는 import 경로 누락으로 명령 전 멈췄고, 후속 도구는10명령 성공 후 기존11개의 UUID4 TEST display ID를 raw 비교해 감사에서 멈췄다. 원문을 보존하고 기존 source-proven11개 display 정규화만 적용해 실제 명령/수집 **재실행 없이** 감사했다. 제품 ID·실행 선택·기대값·결과를 정규화/변경하지 않았다. 초기 ruff format 요구2파일은 formatter로 정리했고 첫 집중 시험 전이었다.

최신 전체681파일 **21525건은 수집만·전수 실행0/통과0**이다. 수정 전 소스의21512 전체 통과를 최신 source에 소급하지 않는다. 실제두노드19052·보정probe18994·최종관련74247·사용자TLS/current35037·독립 감사는 actual exit0이며 종료 handle/O_EXCL writer는 재poll/재실행하지 않는다. SQL001..062/uv.lock·원본11/동결45·역사 서명/native/dump·oldGap/Unknown을 보존했다.

## 미완료 조건·다음 개발과 시험

1. **P1-O3/R2:** 현재 Spark 지원 driver에서 완전 inventory와 독립 allocation/end/fence/host FD-VMA를 실제로 뒷받침하는 경로를 기존 physical fact/source/journal에 적격화한다. 전체 heap/관련 없는 kernel client 부재 같은 새 무관 조건을 만들지도, 현재 필요한 완전성·fence 검사를 빼지도 않는다. 구체적 qualified backend와 실제 실패/경쟁/재시작 증거가 필요하다. 허용되지 않는 대안은 부분 NVML 합성·RM/V6 진단의 권위 승격·timeout/404/Pod 종료 추정이다.
2. 같은 실제 사용자GPU/LWS의 공식 source/key/epoch/S1·raw/archive/headACK/replay/current를 기존 중앙 **비영** usage/release/원장/Credit으로 수용한다. WS1 ALL 읽기 성공만으로 Spark·지원 다중노드 학습/추론·진척/ETA·중지/drain 요구를 제거하지 않는다. native 준비/예약을 반복해 Unknown을 늘리거나 source binding만 갱신하지 않는다.
3. 동일 설치P2 공식 offline/TLS/분리 DB역할/migrate→DB-owner bootstrap→check/API/CLI/worker/제한 자격·재시작 복구와 고정 범위P3 장애/upgrade/backup·restore/외부 source 회수/RPO·RTO/runbook/RC·최종 고정소스 전수를 끝낸다.

UI/선택 기능·지원 범위 확장·OS/설치/4hook/owner-loss 반복을 추가하지 않는다. 첫 팀 배포판은 미완료다.
