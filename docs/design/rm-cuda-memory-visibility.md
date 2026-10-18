# R580 자기 CUDA 메모리의 실제 관측·context 수명 대조

2026-10-19 KST·v0.747·schema062·기준 `c814e19`. **P1-O3/R2의 실제 GPU component 검증**이다. [봉인 증거](../evidence/rm-cuda-memory-visibility-2026-10-19.json)와 [이전 context-less 대조](rm-contextless-client-visibility.md)를 함께 읽는다. 사용자 LWS·원래 source/S1·전체 allocation/end/fence·중앙 정산 수용은 아니다. 기존 diagnostic을 physical로 승격하거나 NVML ALL gate를 삭제하지 않았다.

## 승인·환경·실제 영향

사용자의 기존 격리 pilot GPU 검증 승인 범위에서 자기 CUDA context 1개와 명시적 16KiB 버퍼만 생성했다. 앞선 metadata-only 승인을 GPU 실행 승인으로 확대하지 않았다. CUDA context의 내부 VA/channel·관리 메모리 효과는 있으며, **전체 GPU 영향이 16KiB로 제한됐다는 뜻은 아니다.** kernel launch·IPC/shared export·다른 사용자 실행/조회 결과 반출은 없었다. CPU helper를 사용자 GPU/LWS로 표시하지 않는다.

실제 직전/직후 cluster/제품 namespace·Spark node/helper UID·boot·Ready/restart2를 대조했다. 기존 privileged helper에서 root capability·aarch64/kernel7.0.0-1019·loaded module580.178.04/CPU0..19를 확인했다. namespace `gpu-platform-pilot-release-v0580`, helper `gpu-operator/nvidia-container-toolkit-daemonset-jg55w`, 기존 불변 V6 prefix와 manifest SHA `10119a167f574eaca5585a9827dc9ad0c403de1963ed2d20c1794ef4553c2a00`를 사용했다. 설치 RM 모듈과 현재 source SHA는 `aee04ef1291ea8cc1064508bca542d4d19c3f003370618b2214534d97d84587a`로 같았다. 이전 capsule을 최신 전체 source 배포물로 재명명하지 않는다.

root 소유 CUDA library SHA `b11359b073ae9e49df81dc4f5c156378bd97fb9f6197ef64edc46e22c670bed4`·ELF64LE/AARCH64·13개 실제 symbol을 먼저 확인했다. host MemAvailable 4GiB guard는 이 component 시험의 안전 상한 확인이며 새 제품 설치 최소 사양이 아니다. Pod GPU limit 부재를 idle/반환으로 해석하지 않았다. 새 hook/pin·host 파일 설치·권한/RBAC·OS/driver·DB 변경은 없다.

승인된 V6 전달/새 설치/추가4hook은 [v724](arm-v6-export-private-acceptance-v0724.md), 전체42hook/128pin·owner-loss 복구는 [v726](installed-v6-owner-loss-acceptance-v0726.md)에서 완료됐다. 이번 사용자 승인 재표현 때문에 반복하지 않는다. 별도로 제시한 os_mem_copy 2hook/328byte map/최대8FD/112byte/control RUN 요청의 답변을 가정하지 않았다.

## 실제 같은 PID/birth의 단계 비교

부모 pipe로 명시적 단계 진행을 제어하고 자기 child의 같은 PID/birth를 유지했다. 고정 패턴16KiB를 HtoD→동기화→DtoH→동기화해 byte 일치를 확인했다. 패턴 SHA는 `a1f259d4365ed4320c377ce26f5c8c56dcdc9a89e7b641bfd8eabfbbeac86654`다. CUDA API 15회 모두 status0·최종 actual exit0이다. 이는 pytest 15건이라는 뜻이 아니다.

| 자기 fixture 단계 | RM USER child 가시성 | memory6필드 비영 mask |
| --- | --- | --- |
| context 생성 전, child 생존 | 없음 | 해당 없음 |
| context 생성 후 | 있음·birth 일치 | true,true,false,false,false,false |
| 16KiB 할당·왕복 복사 후 | 있음·birth 일치 | true,true,false,false,false,false |
| 명시적 Free status0, context 생존 | 있음·birth 일치 | true,true,false,false,false,false |
| context destroy status0, 같은 child 생존 | 있음·birth 일치 | 모두 false |
| 이후 child 정상 exit0 | 없음 | 해당 없음 |

할당 단계와 context 단계의 차이 중 16KiB 이상 증가한 필드는 index1뿐이었다. 보존한 exact580 공개 header의 순서는 `memPrivate, memSharedOwned, memSharedDuped, protectedMemPrivate, protectedMemSharedOwned, protectedMemSharedDuped`다. 따라서 index1은 **memSharedOwned 통계**이며 system memory라고 부르거나 실제 프로세스 간 공유·위임을 시험했다고 주장하지 않는다. 실제 raw memory 숫자·다른 PID/birth row·RM handle·device pointer·kernel 주소·host ELF는 출력/커밋하지 않았다.

이 양성에서 Free0만으로 context 자원이 사라지지 않았고, 반대로 PID가 남아 있어도 context 종료 뒤 memory 통계는0이 됐다. **어느 결과도 전체 물리 반환·재실행 차단/fence·FD/VMA 부재를 입증하지 않는다.** CUDA 메모리 API와 context API의 개별 책임은 [NVIDIA CUDA 13 메모리 지침](https://docs.nvidia.com/cuda/archive/13.0.0/cuda-driver-api/group__CUDA__MEM.html)·[context 지침](https://docs.nvidia.com/cuda/archive/13.0.0/cuda-driver-api/group__CUDA__CTX.html)을 참조한다. API 문서·성공 코드로 플랫폼의 독립 전체 증거를 대체하지 않는다.

할당 중 부분 NVML compute/graphics/MPS 세 호출은 모두 status0이며 compute만 자기 child를 포착했다. 이전 context-less 사례에서는 세 mode 모두 누락했다. 부분 합집합을 완전 inventory/ALL 대안으로 자동 채택할 수 없다. NVML은 전용 임시 child에 격리했다. CUDA child와 NVML child 모두 exit0·부모 FD집합 복원·각 RM metadata session close를 확인했으며 종료로 사용자 GPU 반환을 추정하지 않는다. 실패 시 임시 fixture 자기 child만 정리하도록 한 사전 제한도 제품 Unknown 해제 권한이 아니다.

## 로컬 계약 회귀·실패·실제 통과 수

새 `tests/test_runtime_rm_cuda_lifecycle_contract.py`는 **합성 재생20건**이다. observer/infrastructure 두 신원×context/할당/Free0/context-closed 4단계8건, 두 신원×memory6필드 비영12건을 기존 RM codec에 넣는다. 비영은 diagnostic clear 거절, 정확 참여자의 모두0은 diagnostic digest만 허용하며 모든 경우 legacy physical 선언/권위 승격을 거절한다. 숫자65536/81920 등은 TEST 값이고 실제 원문 수치가 아니다. pytest가 실제 CUDA를 호출하거나 원래 source를 인증하지 않는다. 기존 생산 계약이 이미 맞았으므로 제품 red/fix를 발명하지 않았고 생산 코드 변경0이다.

최종 **관련6파일202수집/실행/통과·신규20 포함·실패/오류/skip0·warning12**, 전체 **703파일22391수집만·최신 전수 실행0**이다. 처음에는 TEST 의존 fixture import 누락으로 setup error20·실행 성공0, 이를 보정한 stage20통과 뒤 Ruff의 noqa 주석 위치2진단이 실패했다. comment-only 이동을 원래 source hash의 역변환으로 확인하고 새 TEST20/Ruff/format을 재검증했다. 변경 없는 나머지5파일182건과 수집 결과는 입력 hash 불변을 확인해 재사용했다. 초기/중간/이전 통과를 더하지 않는다.

첫 coordinator의 외부 terminal 응답은 복구하지 못했으므로 그 exit를 성공으로 발명하지 않았다. 모든 개별 terminal JSON/JUnit·고유 ID·최종 result와 보정3명령 actual exit0을 대조해 최종 선택11명령을 수용했다. 실제 GPU53407/883683 exit0·보정64384/6ec832 exit0·감사40a9ca exit0이다. Kubernetes command는 실제12시도/12성공이며 API 내부 호출 수와 다르다. 관련 S1/API 회귀의 DB는 새 `/tmp` fixture이며 kernel/driver는 TEST 대체다.

감사 SHA `a69ddaa44062fef8f55162d9742e9fc7e8bb1236bdd90594242966b0daa39a3c`는 raw102참조·전체 수집/JUnit/source1750·이전1749불변/TEST1신규·보존45/원본11/SQL001..062/uv.lock과 공개580 archive/header bytes를 대조했다. private 실행물은 `/tmp/gp758-cuda-memory.MMK35Tz3`에 보존했다. 제품718·Unknown180/source196/oldGap 본체·DB35·중앙 정산의 새 조회/변경/해제0이다. 새 source/key/epoch/table/회계기는 없다.

## 다음 구현·시험과 종료 조건

1. **P1-O3/R2:** 실제 context-less 양성·CUDA 양성을 입력으로 exact580 CLASS/Subdevice의 새 명시적 적격 계약 가능성을 정리한다. 포화/MIG/개별 오류/PID churn, 원래 공유·위임·지연/GSP 완료·실패/종료 및 독립 전체 allocation/end/fence/host FD-VMA를 여전히 입증해야 한다. legacy diagnostic 승격·NVML 실패 후 자동 fallback·ALL 삭제·관계없는 global heap0 조건은 없다. 공식 preflight의 NVML metadata process/FD 수명도 남는다.
2. 원래 source/S1/module custody에서 실제 제한 capture·full registers/CPU/worker/link/miss/철회/FD와 기존 raw/headACK/archive를 수용한다. 완료 V6 4hook을 다른 OS-copy 2hook 승인으로 바꾸지 않는다. 과거 누락·Unknown은 보존한다.
3. 같은 사용자GPU/LWS·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드→동일 설치P2 offline/TLS/분리DB/API·CLI·worker/복구→고정P3/RC·안정 source 전수/달라진 payload와 같은 설치 수용이다. 이번 component/합성 통과를 이 단계의 완료로 세지 않는다. 선택 UI/기능·OS/V6/과거 전수 반복0·첫 배포판 미완료다.
