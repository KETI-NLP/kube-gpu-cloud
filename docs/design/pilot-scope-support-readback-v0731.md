# v0.731 — 현재 pilot 신원·공식 지원 범위 재검증

2026-10-18 KST. main f6f698f/source1713/schema062·문서 branch dc07efa 기준. [원문·집계](../evidence/pilot-scope-support-readback-v0731-2026-10-18.json). **구현 변경·새 backend/사용자GPU/정산 수용은 아니다.**

## 실제 현재 환경과 초기 검사기 실패

GET-only 현재성 검사를 수행했다. 처음6회 GET은 완료했지만 검사기가 원래 helper를 제품 system namespace에서 찾는 잘못된 가정 때문에 exit1이었다. 기존 v726의 명시적 `gpu-operator` 범위를 대조해 그 가정과 제품 container-name 필터만 보정했다. 첫 실패는 실제 helper 상실·클러스터 장애가 아니며 원문/exit1을 보존했다. 새 검사기의6회 GET/actual exit0을 포함해 **총12회 GET**이며 새 Pod/권한/host exec·Secret/DB/GPU ioctl·변경0이다.

같은 cluster/제품/system namespace UID·Spark/WS1 node UID/boot가 일치했다. 두 노드는 Ready/uncordoned·각 GPU capacity1이다. 제품718의4개 원래 Pod UID·imageID를 이전 실제 원문과 대조했고 모두 Ready·모든 container restart0이다. 원래 Spark toolkit helper UID·Ready/restart2도 유지됐다. 노드 metadata의 kernel/runtime과 현재 Pod metadata만 읽었고 **현재 loaded driver/ELF·설치39·TLS·DB/PVC·Unknown/Credit row 재검증은 하지 않았다.** 그 내용은 이전 증거를 참조하며 이번 수용으로 확대하지 않는다. GPU capacity/Ready도 실제 GPU 계산·반환 증거가 아니다.

## 지원 경계의 새 확인

[DGX OS8.1 릴리스](https://docs.nvidia.com/dgx/dgx-os-8-user-guide/latest/release-notes.html)는 기술 preview이며 현재 지원 대상은 Vera Rubin NVL72뿐이다. [업그레이드 지침](https://docs.nvidia.com/dgx/dgx-os-8-user-guide/latest/upgrading-the-os.html)은7.x→8.1 경로를 지원하지 않는다. 따라서 일반적인 “595 이상은 OS8 권장” 문장만으로 Spark를 그 릴리스로 변경하지 않는다. 이 판단은 모든 향후 Spark 버전이나 모든 driver 대안의 불가능을 주장하는 것이 아니다. 이번 upgrade/install/새 hook0이다.

[NVML detail API 문서](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html)는 Hopper 이상 완전 지원 및 running-process 범위를 설명한다. WS1 TITAN RTX의 실제 status0·공개610의 정적 ALL mapper만으로 모든 지원 GPU/실행·context-less/공유/지연 자원의 완전 반환 계약까지 수용할 수 없다. vendor 문서와 정적 구현의 범위 차이는 적격화 때 명시적으로 확인해야 한다. ALL/RM 이름을 바꾸거나 기존 diagnostic/원문에 권위를 소급하지 않는다.

## 같은 전수의 확인된 대기

원래57080 coordinator/8worker의 PID·birth·명령 생존과 complete-line phase prefix를 봉인했다. 같은681파일 **21525수집·부분2157 call/2157 teardown/2157 call pass·관측 실패/오류0**이며 **최종 전수 통과는 아직 아니다.** main/source/selection/outcome/timeout 불변·신호/재시작·이전21512/관련442 가산0이다. 별도 문서 branch에서만 검증/검토/커밋하며 source reader 실제 종료 전 main 통합0이다.

이번 생산/TEST 변경·새 pytest0이다. 문서 검증·source1713/SQL001..062/uv.lock·원본11/동결45·봉인 참조를 대조한다. 보존35DB 접근·새 source/key/epoch/예약·Unknown180/oldGap 해제0이다.

## 다음 개발·시험

1. **P1-O3/R2:** 지원580의 query 후보에 대해 API 범위/오류·경쟁/MIG/공유/지연/GSP 완료와 원래 source/S1·독립 allocation/end/fence/전체 host FD-VMA를 적격화한다. 현재 공개 근거만으로 새 physical backend를 켜지 않는다. unrelated kernel client 부재/global heap0을 추가하거나 진단 성공으로 실제 반환을 대체하지 않는다.
2. **CI:** 같은57080 실제 종료 후8worker/collection/phase/report/JUnit/source 전후SHA·모든 실패를 감사한 뒤 보류 문서 커밋들을 정상 통합한다. 종료 전 main 수정·전수 재시작0이다.
3. 적격 실제 사용자GPU/LWS/기존 중앙 비영 usage/release·원장/Credit·지원 다중노드 학습/추론→동일 설치P2 공식 offline/TLS/DB역할/API·CLI·worker·복구→고정P3 장애/upgrade/민감 backup·restore/source 회수/RPO·RTO/runbook/RC·최종 고정 소스 회귀를 수용한다.

첫 팀 배포판은 미완료다. 이번은 새 외부 권한 요청이나 OS 작업이 아니라 현재 환경/지원 경계 확인과 같은 원래 시험의 **verified wait**다.
