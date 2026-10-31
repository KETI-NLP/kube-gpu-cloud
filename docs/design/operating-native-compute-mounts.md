# 원래 GPU 실행의 기본·계산용 드라이버 마운트 입력

[검증](../evidence/operating-native-compute-mounts-2026-10-31.json) · [현재 상태](status.md) · [이전 TLS 연결](operating-member-program-fields.md).

2026-10-31 · 기준 `6b3cc5f1` · v0.829 후속 / schema066 유지.

## 구현과 사용하는 경로

공개 operator Python API `scripts/prepare_runtime_native_mounts.py`를 추가했다. 제품 package·SQL·회계기는 변경하지 않았다.
`read_libraries(architecture, version, current=...)`는 명시적 계산용 ELF5개만 읽고,
`mounts(policy)`는 아래 독립 mount28개를 작성한다. `prepare_template(document, policy)`는 비어 있는 gpu.mounts에만 넣고 기존 원래 member compiler의 전체 prepare를 호출한다.
이미 입력된 mount·미래 member_selector/Pod name·다른 GPUMap·메모리를 넘는 shm은 덮어쓰지 않는다.

| 입력 | 수 | 내용 |
| --- | ---: | --- |
| 기본 파일시스템 | 8 | proc/dev/pts/shm/mqueue/sys/cgroup/run, sys·cgroup은 RO |
| 기존 BASE 장치 bind | 6 | null/zero/full/random/urandom/tty, 이미 GPUMap에 포함된 장치만 |
| 계산 라이브러리 RO bind | 14 | 버전 파일·소유 SONAME/기본 이름을 같은 root-owned 원본에 연결 |

계산 라이브러리는 libcuda·libnvidia-gpucomp·libnvidia-ml·libnvidia-nvvm·libnvidia-ptxjitcompiler다.
버전과 아키텍처를 독립 입력으로 지정한다. 두 검증 대상의 현재 layout에 맞는 명시적 `/usr/lib/<triplet>/...so.<version>`을 사용하고 다른 경로·버전·이름은 채택하지 않는다.
root-owned/no-follow 원래 FD·ELF64 little-endian DYN/대상 machine·512MiB/file 한도·내용 SHA·동일 FD/현재 경로를 검사한다. 라이브러리를 로드하거나 함수를 호출하지 않는다.
이 입력은 파일별 읽기 시점의 snapshot이며 live native custody나 모든 CUDA 동적 의존성·동작 검증이 아니다. effect 시 현재 원래 입력·권한/lease 검사를 생략할 수 없다.

기존 `GPUMap`/`approved_mounts`, 원래 compiler→현재 중앙 prepared member/Pod graph→`ServingProgram`→`render_original_gpu_oci`→`GPUSpec` 경로를 그대로 사용한다.
일반 containerd mount/CDI를 승인 정책으로 복사하거나, 받은 CRI/OCI를 정책으로 채택하지 않는다.
현재 원래 전용 Go overlay는 원래 GPU spec을 쓰고 platform defaults/CDI 적용을 생략한다. 기존 hook 거절을 없앨 필요가 없었다.
NVIDIA hook·persistence/MPS socket·그래픽/모니터링·RDMA 장치·LD_LIBRARY_PATH/NVIDIA_VISIBLE_DEVICES·새 mknod 권한·image 변경을 추가하지 않았다.

operator의 독립 입력 작성 예시는 아래 API이며, 사용자/CRI 입력으로 호출하는 권한 경로가 아니다.

```python
from scripts.prepare_runtime_native_mounts import prepare_template

prepared = prepare_template(independent_document, independent_compute_policy)
```

공개 helper는 저장소의 operator 코드다. 별도 설치 회귀에서도 이 operator 코드와 제품의 설치 package를 구분했다.
helper를 새 wheel에 넣거나 설치했다고 보고하지 않는다. 제품은 이전932/a1c 그대로이며 재빌드/native 바이너리/capsule/host 설치0이다.

## 실제 읽기 검증

먼저 현재 subject·cluster UID·승인된 workstation1/Spark node UID/boot·toolkit helper UID/containerID/imageID/restart·현재 exec 권한을 재확인했다.
같은 두 helper에서 공개 CDI/runtime 설정 구조를 읽고, 고정5 ELF를 읽기 전용 확인한 뒤 같은 신원을 다시 대조했다.
실제 읽기 결과는 workstation1 amd64/610.43.02, Spark arm64/580.178.04로 각5 ELF·14 RO library bind·총28 독립 mount다.
실제 장치 metadata와 boot도 매 current에서 대조했다. GPU 장치는 열지 않았다.
실제 library byte SHA/아키텍처 읽기 및 순수 정책 통과를 actual GPU/native startup/동적 링크 성공·LWS/TLS 연결·정산 수용으로 확대하지 않는다.
driver·서비스·node/RBAC/source/epoch·기존DB/PVC/worker·Unknown/Credit/slot·기존 FIRST/cache는 변경하지 않았다.

첫 설정 읽기는 설치 Python에 yaml 모듈이 없어 실패했다. 설치 Python의 로컬 재현 stderr에 kubectl 종료문을 붙인 SHA가 실제154바이트와 일치했다.
의존성을 설치하지 않고 root-owned OS Python으로 같은 설정 읽기만 수행해 양쪽 통과했다. 라이브러리 수집은 yaml 없이 기존 설치 Python을 썼다.
첫 ELF 전달은 긴 exec URL이 nginx414로 거절됐다. 원래 SHA 고정 짧은 stdin carrier를 재사용해 같은 공개 코드·입력을 전달한 뒤 양쪽 통과했다.
실패 의도/결과와 v1/v2 코드는 분리 보존했으며 더 높은 kubeconfig·새 권한·hook 실행으로 우회하지 않았다.

## 시험과 보존

새48시험은 두 경로 family·양 rank의 작성→기존 prepare/complete/member→원래 managed OCI renderer/full GPUSpec(TEST mapping) 연결을 검증한다.
또한 잘못된 버전/경로/아키텍처/ELF·수정 경쟁·11개 current 유실 지점·덮어쓰기/미래 신원·32경쟁/JSON 재개방 거절을 포함한다.
처음48중44통과/4실패는 TEST managed DeadlinePlan에 legacy SNAPSHOT target을 넣은 fixture 오류였다. 명시적 TEST INTENT/대상 아키텍처로 보정했고 제품 gate는 바꾸지 않았다. 보정48 예비 통과는 최종에 가산하지 않는다.
관련13전체파일과 별도 기존932/a1c 설치 환경이 각각636수집/실행/통과·합산0·같은4,638 SHA·신규48이다. 전체33,435는 수집만/전수0·기존33,387 ID 유지다. audit107·직전232 전체참조/SQL66/lock/원본11/동결45·보존35DB 유지다.
Ruff/format2파일·scoped mypy1파일·diff 통과·잔여TMP PG0이다. 이번 전체 mypy/standalone Go/새 build0이다.
별도 설치 회귀는 x86 개발 호스트다. 실제 Spark에서 수행한 것은 ELF 읽기/정책 작성뿐이며 ARM GPU 실행 수용은 아니다.
동결된 제품932파일 SHA `a1c031977f8af59107ee905e5c96f6f2b0d49a9d5c33858197bc13e9f1f05607`와 기존 공급물/직전 감사 자료를 보존했다.
private audit107 SHA `951d74755d047f565563ada70e69a31f68060dbfec4fd80e50fbbdd1a01a3269`는 `.local/regression-evidence/operating-native-mounts-20261031/`에 보존한다.

## 남은 실제 연결

이번 mount28개에는 실제 Pod scratch/hosts/종료 로그가 아직 연결되지 않았다. TLS는 직전 구현의 실제-member recipe가 연결한다.
원래 종료 로그 클래스는0666 writable inode를 보유하지만 일반 `source_pin`은 writable 파일을 거절함을 새/tmp 로컬 TEST로 재현했다.
이는 실제 native 실패나 GPU 원복 실패가 아니다. qualified 원래 FD/current Pod 경로를 재사용해 필요한 생성/Owned 정리 조건을 구분해야 하며, 임의 파일의 writable 허용으로 풀지 않는다.
다음 P1-O3/R2는 실제 Pod scratch/hosts/종료 로그의 native 연결이다. 기존 current graph·OriginalTerminationMount의 원래 FD를 재사용하고 일반 writable source 허용으로 우회하지 않는다. 완전 actual template·현재 라이브러리/source/권한·필요한 공급 → 같은 원래 installer/Go child/live FD의 실제 startup/GPU/LWS/TLS·raw/headACK/current·유실/재전송/재시작·기존 원자정산/다중노드 → 동일P2/P3/RC·최종 전수다. 첫 배포판 미완료·physical_backing_verified=false다.
API404·종료·누락·이번 조회/파일 SHA/정책 통과를 물리 반환·fence·재실행 허용·정산 권위로 해석하지 않는다.
