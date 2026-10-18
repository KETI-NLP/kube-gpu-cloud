# R580 실제 CUDA IPC 공유와 원본/복제 메모리 관측

2026-10-19 KST·v0.750·schema062·기준 `c62bf94`. **P1-O3/R2 실제 GPU component 검증**이다. [봉인 증거](../evidence/rm-cuda-ipc-sharing-2026-10-19.json)·[앞선 단일 context 검증](rm-cuda-memory-visibility.md)과 함께 읽는다. 실제 IPC가 성공했지만 원래 source/S1·전체 allocation/end/fence·사용자 LWS·중앙 비영 정산 수용은 아니다. 기존 RM diagnostic이나 성공 코드를 새 권위로 승격하지 않았다.

## 현재 환경과 승인된 영향

사용자의 기존 격리 pilot GPU 검증 범위에서 자기 임시 프로세스 2개의 context와 자기 2MiB allocation만 사용했다. context 내부 VA/channel/관리 메모리 영향은 2MiB로 제한된다는 뜻이 아니다. 기존 metadata-only 승인을 확대하지 않았다. 추가 kernel launch·새 hook/pin·host 파일·권한/RBAC·설치·OS/driver·제품 rollout·DB 변경0이다. 완료 V6 전달/새 설치/추가4hook은 v724/v726의 수용을 재사용했고 반복하지 않았다. 별도 os_mem_copy2hook 요청의 답변을 가정하지 않는다.

직전/직후 cluster `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 제품 namespace `gpu-platform-pilot-release-v0580` UID `e34a1ccf-4afa-4200-ab54-66fa58582259`, Spark node UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`·boot `740756ad-e5bb-4547-8f43-85c3dba85604`·helper UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`/restart2·Ready3를 대조했다. 실제 aarch64/kernel7.0.0-1019/loaded module580.178.04·root capability와 CPU0..19를 확인했다. Pod GPU limit 부재는 idle/반환 증거가 아니다.

v749의 새 prefix `runtime-pilot-5da5377f604ec26a70ca865e10177600`/manifest SHA `1e62b1e32f1d9f0a53fba3d5f3006b5f34eb0e018478e40ac6053d91a6916021` 안의 원래 RM probe를 사용했다. 실제 모듈 SHA `aee04ef1291ea8cc1064508bca542d4d19c3f003370618b2214534d97d84587a`는 현재 생산 source와 같다. 이번 변경은 TEST뿐이므로 같은 제품 payload를 다시 빌드/설치하지 않았다.

root 소유·비쓰기 CUDA library의 SHA `b11359b073ae9e49df81dc4f5c156378bd97fb9f6197ef64edc46e22c670bed4`, ELF64LE/AARCH64·실제 symbol16개를 CUDA API 호출 전에 확인했다. 공개 CUDA13 header SHA `64025f81a9d6d2b10e9e11654f3523e5b046d01b883f0b9ca474e463274b80d4`에서 opaque64byte, OpenMemHandle_v2와 lazy flag1 ABI를 대조했다. host ELF/opaque handle/device pointer/kernel 주소·다른 사용자 row·실제 PID/birth/메모리 숫자는 반출하지 않았다.

## 실제 공유·정리 순서와 관측

[NVIDIA IPC 안내](https://docs.nvidia.com/cuda/archive/13.0.3/cuda-c-programming-guide/index.html#interprocess-communication)의 2MiB 배수 크기 권고에 맞춰 자기 버퍼 전부를 고정 패턴으로 초기화한 뒤 export했다. opaque handle은 두 자기 프로세스의 private SOCK_SEQPACKET 안에만 전달했다. [CUDA Driver API](https://docs.nvidia.com/cuda/archive/13.0.0/cuda-driver-api/group__CUDA__MEM.html)의 수명 조건에 따라 importer CloseMemHandle 성공을 확인하기 전에는 exporter Free를 호출하지 않도록 했다. 이는 제품 fence/Unknown 해제 권한이 아니다.

실제 importer가 full2MiB DtoH·동기화·byte 일치를 확인했다. importer close0/context destroy0/exit0 뒤에도 exporter의 DtoH byte 일치를 확인하고, exporter free0→context destroy0→exit0을 수행했다. API는 exporter15+importer11=**총26회 모두 status0**이다. phase 안에 중복 복사된 peer report를 추가 호출로 세지 않으며 pytest26건도 아니다. 실패 시 자기 Popen만 정리하고 importer mapping이 불확실하면 명시적 exporter free/context destroy를 성공 처리하지 않도록 했다. 이 실패 정리 분기 자체를 실제 GPU 장애시험 완료로 표시하지 않는다.

| 실제 단계 | 원본 프로세스 memory6 비영 mask | 수신 프로세스 memory6 비영 mask |
| --- | --- | --- |
| 양쪽 context, import 전 | true,true,false,false,false,false | true,true,false,false,false,false |
| IPC import·byte 일치 | true,true,false,false,false,false | true,true,true,false,false,false |
| importer close·context 종료·exit 뒤 | true,true,false,false,false,false | 미검출 |
| exporter Free0, 같은 PID/context 생존 | true,true,false,false,false,false | 미검출 |
| exporter context 종료, 같은 PID 생존 | 모두 false | 미검출 |
| exporter exit 뒤 | 미검출 | 미검출 |

memory6 순서는 exact580의 `memPrivate, memSharedOwned, memSharedDuped, protectedMemPrivate, protectedMemSharedOwned, protectedMemSharedDuped`다. 자기 exporter의 context 대비 할당 증분은 index1, importer의 자기 context 대비 import 증분은 index2에서 각각2MiB 이상이었다. 이전 단일 context의 index1 증가만을 공유 증거로 불렀던 것이 아니라, **이번에는 실제 별도 프로세스 IPC·byte 양성으로 index2 관측을 대조했다.** SharedOwned와 SharedDuped를 더해 두 배 사용량을 만들지 않는다. 기존 중앙 usage/release·원장/Credit 경로는 변경/호출하지 않았다.

같은 원래 PID/TID의 current 재검사218회,9개 RM metadata session close, parent FD집합 복원, 자기 두 child exit0을 확인했다. SDK free0·PID 미검출·memory0·FD 복원 어느 것도 독립 전체 allocation/end/fence나 내부 kernel/GSP 전체 관측으로 확대하지 않는다. NVML ALL gate·legacy diagnostic/physical 거절은 그대로이며 이번 ALL 재호출/부분 fallback0이다.

## 로컬 회귀·초기 실패·감사

`tests/test_runtime_rm_cuda_lifecycle_contract.py`에 합성8건을 추가했다. observer/infrastructure 두 역할 교환×4단계(원본0/복제잔여, import정리/원본잔여, Free0/context잔여, 양쪽 USER0)다. 실제 공유 행을 원래 observer로 채택하지 않으며 숫자/역할은 TEST다. 복제 메모리만 남아도 diagnostic clear 거절, 양쪽 USER0의 digest는 diagnostic에만 한정, 모든 단계 physical inventory/선언 승격 거절·입력/기존 ioctl 이력 불변을 검사한다. 기존 생산 코드가 이미 이 경계를 지켜 생산변경0/TEST1파일 보강이다.

최종 **관련6파일210수집/실행/통과·신규8 포함·실패/오류/skip0·warning12**, 전체 **704파일22422수집만·최신 전수 실행0**이다. 최초 sandbox에서는198통과/12setup오류였고, 같은 입력/source를 보존한 정상 UID의 새 `/tmp` fixture에서 그12개 동일 ID만 재검증해12통과/exit0으로 대체했다. 최초 `RuntimeHandlerCompositionRejected`의 더 안쪽 원인은 이 기록에서 특정하지 않으며 제품/권한 검사를 완화하지 않았다. 중간/과거 통과·초기 오류를 가산하지 않는다. 서명/S1/SQLite·경쟁/응답유실은 실제 로컬이고 RM/kernel/root/API 입력은 TEST다. 이번 새 PostgreSQL/보존35DB 접근0이다.

첫 원격 runner는 `main` wrapper 안의 카운터를 global로 선언해 첫 current()에서 NameError로 종료했다. CUDA worker 생성 전 실패/출력0을 보존했고 nonlocal만 보정한 실제시험이 성공했다. 실패한 apply_patch 문맥 일치 검사는 파일 변경 없이 거절됐다. 최초 감사의 `uv.lock`이 source-code vector에 포함된다는 잘못된 가정도 보존하고, HEAD의 lock/SQL001..062 bytes와 직접 비교하도록 보정했다. 생산 보호를 낮춘 것이 아니다.

Kubernetes **14명령 중13exit0/1exit1**, 로컬 최종 선택11명령 exit0·actual c75e72 exit0/retest1bcdf3 exit0/auditf1886a exit0이다. private `/tmp/gp761-cuda-ipc.tsmSK0oB`의 raw102참조·고유 JUnit ID·source1751/이전1751중TEST1만 변경·보존45/원본11/SQL001..062/uv.lock을 감사 SHA `0d6d3f94447fd072f6a0833dd7ce5b137132f01d69b78e4640b22c348400cce5`/결과 SHA `3106163ce276ad165f8370f510e7263f9323f883678c19147f67af00033c38dd`로 봉인했다. DB35/제품718·Unknown180/source196/oldGap 본체·중앙 정산 새 조회/변경/해제0·새 source/key/epoch/table/회계기0이다.

## 다음 필수 구현·시험

1. **P1-O3/R2:** 확인한 context-less·자기 CUDA·실제 IPC 양성을 입력으로 exact580의 명시적 적격 범위를 심사한다. 공유 한 사례로 위임/지연/GSP·전체 allocation/end/fence/FD-VMA 포괄성을 발명하지 않는다. 원래 source/S1/module의 제한 capture·현재성·CPU/worker/link/miss/철회/FD 정리와 기존 raw/headACK/archive 수용이 남는다. 완료 V6/OS/같은 설치 반복·ALL 삭제·자동 fallback·diagnostic 승격은 없다.
2. 같은 사용자GPU/LWS·독립 전체 증거·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드를 수용한다. 새 프로젝트/source로 Unknown/oldGap을 우회하지 않는다.
3. 동일 설치P2 offline/TLS/분리DB/API·CLI·worker/복구→고정P3/RC·안정 source 전수 회귀와 배포 수용으로 닫는다. 이번 component 통과를 첫 배포판 완료로 세지 않으며 선택 UI/부가 기능을 추가하지 않는다.
