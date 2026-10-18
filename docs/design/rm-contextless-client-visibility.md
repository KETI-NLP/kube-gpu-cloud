# R580 context 없는 client의 실제 조회 범위 대조

2026-10-19 KST·v0.746·schema062·기준 `ae018bc`. **P1-O3/R2**의 지원 driver ALL 대안 적격화에 필요한 실제 범위 증거다. [봉인 기록](../evidence/rm-contextless-client-visibility-2026-10-19.json)을 따른다. 기존 진단 profile을 physical로 승격하거나 ALL gate를 삭제하지 않았다. 새 제품 source/authority·정산 수용은 아니다.

## 가설과 기존 승인 범위

[이전 정적 대조](nvml-rm-scope-comparison-v0730.md)는 공개610의 NVML ALL mode3가 CLASS/Subdevice 조회를 선택하는 경로를 보였지만, Spark580의 실제 범위를 입증하지 않았다. 이번에는 기존 승인 root/hostPID·읽기 전용 `/host` helper와 **이미 설치된** RM 진단 모듈을 사용했다. root/device/subdevice 자기 metadata handle만 만들고 explicit-only VA mode2·닫힌 GET whitelist를 재사용했다. application VASpace·memory·channel/compute·새 hook/pin/setter/reset/host 파일·권한/OS/driver·DB/source/Unknown 변경은 없다. metadata 내부 관리 효과까지 없다고 주장하지 않는다.

cluster/제품 namespace UID와 Spark node/helper UID·boot·Ready/restart2가 이전 대상과 같은지 실제 직전/직후 대조했다. 실제 root capability·ARM64 kernel7.0.0-1019·loaded module580.178.04/CPU0..19를 확인했다. GPU limit 목록에 명시적 요청이 없다는 사실을 idle/반환으로 쓰지 않았다. 기존 V6 prefix/manifest SHA `10119a167f574eaca5585a9827dc9ad0c403de1963ed2d20c1794ef4553c2a00`와 설치 RM 모듈 SHA `aee04ef1291ea8cc1064508bca542d4d19c3f003370618b2214534d97d84587a`가 현재 모듈과 같은지 검사했다. 오래된 capsule을 최신 전체 source 설치물로 재명명하지 않는다.

## 같은 자기 child의 전후 양성 대조

하나의 child를 같은 PID/birth로 유지하면서 부모 pipe의 명시적 start/stop/exit에만 반응하게 했다. 부모의 RM query는 각 단계마다 **새** metadata session을 열고 닫았으며 기존 관측의 복구/재전송으로 표시하지 않았다. stdout에는 자기 fixture의 visibility/zero-memory 여부만 내보내고 다른 PID·birth·memory rows·RM handle·자격/host ELF/주소는 반출하지 않았다.

| 자기 fixture 단계 | CLASS/Subdevice RM 조회 | NVML compute/graphics/MPS |
| --- | --- | --- |
| child 존재, metadata 생성 전 | 없음 | 미조회 |
| 자기 root/device/subdevice 유지 | 있음·birth 일치·memory6필드0 | 세 호출 모두 status0, fixture는 모두 없음 |
| 자기 root/FD 정리 후, child는 같은 PID/birth로 생존 | 없음 | 미조회 |

child가 단순히 종료돼 목록에서 사라진 것이 아니다. root/FD를 닫은 뒤에도 같은 child가 살아 있는 구간을 대조했다. child own-root close·동일 FD집합 복원·최종 exit0, 부모의 세 RM session close·동일 FD집합 복원을 확인했다. 이것은 **자기 metadata 자원의 가시성/정리**이며 전체 GPU 반환·실행 차단/fence·다른 자원 정리의 근거가 아니다.

새 근거는 다음 행동을 제한한다. 부분 compute/graphics/MPS가 모두 성공하고 fixture PID가 없어도 context 없는 USER client가 RM에 남을 수 있으므로 **부분 목록 합집합은 완전 inventory가 아니다.** 반대로 CLASS/Subdevice 후보는 이 실제 context-less 사례를 포착했다. 전체 적용 범위/소유권/지연/GSP 완료와 NVML ALL580 동등성이 증명된 것은 아니다.

## 실패 보존과 NVML metadata 프로세스 격리

첫 시도는 긴 `-c` argv가 nginx HTTP414로 거절돼 remote exec 전에 끝났다. 기존 짧은 공식 LAUNCHER/stdin으로 운반한 두 번째 시도는 실제 비교 뒤 마지막 부모 FD집합 검사에서 실패했다. 원문을 남겼고, 출력하지 못한 비교 결과를 성공 증거로 복원/재해석하지 않았다.

세 번째 관측은 NVML partial query를 전용 임시 child에 격리했다. 고정 NVML library SHA는 `7370807084c21b4a71a8a3b8a4877547975800c1ef1a933b31b3e0ed9e01c53b`다. **이 구간에서는** nvmlShutdown status0 뒤에도 FD6개(anonymous2/기타4)가 남았고 FD집합이 복원되지 않았다. 실제 경로/내용은 출력하지 않았다. 임의 숫자 FD를 닫거나 다른 프로세스에 신호를 보내지 않고, 자기 NVML child의 정상 exit0을 확인했다. 부모 FD집합은 복원됐다. 이 metadata 프로세스 정리를 사용자 GPU 반환으로 확대하지 않는다. shutdown0을 모든 관측 FD 정리와 동일시하지 않고 향후 공식 preflight의 프로세스/FD 수명 시험에 반영해야 한다.

controlled-v3 actual exit0만 최종 실제 결과다. Kubernetes command15개 중13성공·실패2개를 보존했으며 HTTP/exec 내부 API 요청 개수와 혼동하지 않는다. actual wrapper exit0은 진단 수용이지 physical profile 승인이나 중앙 reserve가 아니다. 새 pytest/전체 재수집/전수 실행은0이고 이전 v745 관련570/전체22371수집을 이번 새 통과에 가산하지 않는다.

## 독립 대조

audit8c4bcc actual exit0은 raw54참조·최종 phase/상태코드/child birth 일치·own cleanup·실패2보존·source1749/보존45/원본11/SQL001..062/uv.lock·공개 archive/header/구현 bytes를 대조했다. audit SHA는 `e0dee0adf3d16ad1a1578536f51653679b1948ef2483b9f3999a3745a8447d13`다. 새 pytest/전체 재수집0·과거570/22371 가산0이며 설계 링크/원본 hash·최종 diff를 별도로 검토한다.

## 공개 근거·보존과 다음 구현/시험

보존한 NVIDIA580 공개 archive SHA `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`와 그 안의 [header](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/common/sdk/nvidia/inc/ctrl/ctrl2080/ctrl2080gpu.h)·[구현](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/gpu/gpu_rmapi.c)의 bytes를 다시 대조했다. CLASS/Subdevice의 context 유무와 무관한 USER PID 범위·950포화/partition 경계·kernel/internal 제외는 그대로다. 제외만으로 NVML ALL보다 열등하다고 추정하지도, 이 양성1종만으로 모든 자원을 포괄한다고 추정하지도 않는다. [현재 NVIDIA DGX OS 지침](https://docs.nvidia.com/dgx/dgx-os-7-user-guide/additional_software.html)은 Spark의 R580 open family를 명시하므로 이 문제 때문에610 강제 교체를 제안하지 않는다.

1. **P1-O3/R2:** 이 실제 양성을 포함해 exact580 CLASS/Subdevice 후보의 **새 명시적 적격 계약**이 가능한지 확인한다. 포화/MIG/개별 오류/PID birth 경쟁·실제 원래 대상 memory·공유/위임/지연/GSP·실패/종료 및 독립 allocation/end/fence/전체 FD-VMA를 입증해야 한다. 기존 RM diagnostic의 자동 승격·NVML 실패 후 fallback·ALL 삭제·unrelated global heap0 조건 추가는 하지 않는다. 공식 preflight에는 위 NVML 프로세스/FD 수명도 검증한다.
2. 앞서 제시한 os_mem_copy2hook/328byte/최대8FD/112byte/control RUN 영향 답변은 가정하지 않는다. 원래 source/S1/module custody의 실제 full registers/CPU/worker/link/miss/철회·FD·기존 raw/headACK/archive 적격화가 남는다. 새 source로 과거 Gap을 복구하거나 Unknown180을 해제하지 않는다.
3. 같은 사용자GPU/LWS·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드→동일 설치P2 공식 offline/TLS/분리DB/API·CLI·worker/복구→고정P3/RC·안정 source 전수/달라진 payload·같은 설치 수용이다. 생산/TEST source1749와 SQL001..062/uv.lock·보존45/원본11은 불변이고 DB35/제품718/Unknown180/source196/oldGap 본체/정산은 이번 새 조회·변경·해제0이다. 첫 배포판 미완료·완료 V6/OS/전수 반복·선택 기능0이다.
