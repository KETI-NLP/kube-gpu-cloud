# 실제 공식 GSP/V6 읽기 전용 사전검사와 남은 수용 경계

2026-10-19 KST·v0.752·schema062·기준 `5115ea5`. [봉인 증거](../evidence/gsp-v6-readonly-actual-preflight-2026-10-19.json). **P1-O3/R2 실제 component 검증**이며 첫 배포판 완료가 아니다. [v749 실제 entry](current-arm-offline-preflight-install.md)는 `dict(driver=declared)`만 전달했으므로 GSP/V6 opt-in 경로를 실제 통과한 증거는 아니었다. 이번에는 그 차이를 확인하고 공식 opt-in 경로를 한 번 실행했다.

## 같은 승인 범위의 실제 읽기

기존 `gpu-operator/nvidia-container-toolkit-daemonset-jg55w`/ctr `nvidia-container-toolkit-ctr` UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`·Running/restart2에서 수행했다. 전후 cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 제품 namespace `gpu-platform-pilot-release-v0580` UID `e34a1ccf-4afa-4200-ab54-66fa58582259`, Spark UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`·boot `740756ad-e5bb-4547-8f43-85c3dba85604`·세 노드 Ready/boot가 같았다. 실제 root capability·aarch64/kernel7.0.0-1019/loaded module580.178.04/CPU0..19를 확인했다. GPU limit 목록의 부재는 idle/반환 증명이 아니다.

기존 승인 metadata exec 범위에서 공개 module/build·kallsyms·traceable 목록을 **읽기만** 했다. 임의 kernel 주소/host ELF·사용자 payload·자격은 반출하지 않았다. 새 hook/BPF map/load/RUN·GPU application·S1/키/source·중앙 예약·host 설치·권한/RBAC/OS/driver/DB 변경0이다. NVML은 기존 mandatory metadata child를 사용했으며 root/helper의 읽기 전용 권한을 새 OS-copy 수집 권한으로 확대하지 않았다.

v749 prefix `runtime-pilot-5da5377f604ec26a70ca865e10177600`/manifest SHA `1e62b1e32f1d9f0a53fba3d5f3006b5f34eb0e018478e40ac6053d91a6916021`를 재설치 없이 사용했다. 현재 payload770과 그 manifest의 차이는 v751 actor1파일뿐이다. 실제 사용한 GSP/V6 모듈8개의 SHA와 현재 source는 같았고, 이전 actor의 SHA 차이는 명시적으로 보존했다. actor 생성자는 호출0으로 감시·차단했으며 **v751의 whole payload가 실제 배포됐다고 표시하지 않는다.**

## 실제 공식 순서와 결과

현재와 동일한 `runtime_first_driver_probe.py` SHA `c0be1372de569507228a38307310dc4a23feac946b50eac70cd7951c55aa913f`를 기존 공식 launcher/동일 isolated probe 경로에 전달했다. `target_driver_observation=.../v6`·`gsp_origin_observation=.../v1`를 함께 설정했다. production 함수를 바꾸거나 TEST 결과를 주입하지 않고, parent thread의 Python profiler에서 **정확한 두 preflight 함수의 call/return과 안전한 report만** 관찰했다. private resolver 주소나 다른 함수의 return은 보존하지 않았다. 관측용 profiler는 원상 복원했다.

| 실제 순서 | 결과 | 뜻하지 않는 것 |
| --- | --- | --- |
| GSP preflight enter→return | readonly true, compiled module/build·traceable OS-copy 호환 확인 | attach·full registers·Raw/S1·원래 source 인증 |
| V6 preflight enter→return | readonly true, 같은 compiled profile·UVM580.178.04 | live hook/FD·capture Ready·allocation/fence 권위 |
| 기존 mandatory ALL | `nvmlDeviceGetRunningProcessDetailList:2` 거절 | ALL 읽기 성공·예약 승인·physical/정산 수용 |

compiled profile은 module SHA `b6ec4003f5cebfde5d45c21d94c0929a98bca89a28dd4ca326de32447da47719`, build ID `5a0ca94ed7552d0098a416f0e07bab6246e70155`, srcversion `B9F87D2C66AEAE721A6DFF6`다. object_bytes624는 기존 정적 root-class profile의 값이지 이번 GPU allocation/할당 source 증거가 아니다. 두 report의 capture_ready/ALL_readability_verified와 모든 physical/회계·실행 권위는 false다.

원래 parent PID/TID current36회·FD집합 복원·profiler 복원·generic 오류0·actor 생성0을 확인했다. wrapper actual exit0은 **사전 호환성 및 이후 거절을 정상 수집했다는 뜻**이며 `probe_accepted=false`다. ALL을 제거하거나 부분 NVML/RM fallback으로 바꾸지 않았다. root에서도 status2인 사실을 Kubernetes 권한 부족·GPU 고장으로 단정하지 않는다.

## 검증 수와 보존

Kubernetes11명령/11actual exit0·actual30749/7f7216 exit0·audit2d11fd exit0이다. private `/tmp/gp763-gsp-preflight.lXTrpZBY`의 raw40·현재 source1751/생산·TEST 변경0·모듈8SHA·script/manifest/current/전후 UID·SQL001..062/uv.lock·보존45/원본11을 감사 SHA `e3c8233a3714880a6060d9b25198c88a8aad89694cdfa99bd8decd22dad26bbf`/결과 SHA `6911e0c50718ae151dc1f53de524452dd1ac9383e47d090d327d8cbb0e59e4e4`로 봉인했다. 초기 read 명령의 없는 glob/검색 결과 없음 exit1은 원격시험 실패가 아니며11명령에 포함하지 않는다. 완료 writer/같은 opt-in 시험을 반복하지 않는다.

이번 새 pytest/전체 재수집/전수 실행0이다. 이전 고정 소스 관련274통과/전체22438수집은 참조만·가산0이며 원래 source/S1·실제 사용자LWS/비영 정산 수용으로 바꾸지 않는다. 제품718·Unknown180/source196/oldGap 본체/중앙 정산·보존35DB의 새 조회·변경·해제0이다. 이번 metadata 읽기는 DB/Pod/worker 준비 상태의 새 수용도 아니다.

## 다음 실제 수용과 승인 대기

이제 GSP/V6 readonly 호환을 다시 검사하거나 완료 V6/OS를 반복할 이유는 없다. 다음 필요한 **실제 OS-copy 수집**은 기존 추가4hook과 다른 영향이다. 대상은 같은 격리 Spark/기존 helper이며, global `os_mem_copy` entry/return2개·private328byte map·최대8관측FD·단회 arm control RUN, 원래 검증 범위 안의 선택 요청 앞112byte를 진입/반환 각1회(최대224byte) 관찰하는 범위다. params[]/다른 사용자 원문을 수집하지 않고 자기 관측FD만 정리하며 Unknown/예약/Credit/호출 slot은 건드리지 않는다. 새 notrace/sysctl/권한/driver 변경도 없다. **이 추가 범위의 명시적 답변이 없는 상태에서 부착하지 않았다.**

v750/`d2ea520`, v751/`5115ea5`, 이번 v752의 연속 세 작업에서 같은 추가 capture 승인 범위가 미확정임을 대조했다. 그동안 독립적으로 가능한 실제 IPC 양성·local S1/actor 경쟁 보정과 이번 실제 readonly 호환을 완료했다. 다음 source/capture의 실제 권한을 임의로 가정하거나 합성 fixture를 더해 실제 수용으로 대신할 수 없으므로, 같은 조건을 승인 대기 blocker로 보고한다. 필요한 것은 새 Kubernetes admin config나 OS 교체 승인이 아니라 **이 추가 관측 영향 범위의 확인**이다.

승인만으로 첫 배포판이 완료되는 것은 아니다. **P1-O3/R2**의 원래 source/S1/module capture·현재성/CPU/worker/link/miss/철회·raw/headACK/archive와 exact580의 적격 전체 inventory/독립 allocation/end/fence/FD-VMA를 실제 검증해야 한다. 이어 같은 사용자GPU/LWS·기존 중앙 **비영** 정산/지원 다중노드→동일 설치P2 공식 offline/TLS/분리DB/API·CLI·worker·제한 자격/복구→고정P3/RC·안정 source 전수/달라진 payload/같은 설치 수용이 남는다. UI/선택 기능·새 회계기·과거 Gap/Unknown 소급 해제·ALL 삭제/fallback으로 목표를 줄이지 않는다.
