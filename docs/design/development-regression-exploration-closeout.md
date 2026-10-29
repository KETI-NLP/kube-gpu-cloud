# 잔여 개발 회귀 종료와 실제 수용 단계의 경계

## 이번에 완료한 검증

기준 HEAD는 `6d706272303d48e5dba3e4a1e61383dcff85c41e`, 개발 v0.829 후속/schema064다. 제품915파일 SHA `8863a200aedca8a7afa67022b4a1bb68ac004d96741045ef4b1575c9e138ecf8`와 기존 공급은 그대로다. 이번 제품/script/TEST 변경은 없으며 [검증 기록](../evidence/development-regression-exploration-closeout-2026-10-30.json)은 현재 소스 결과와 과거 탐색 이력을 분리한다.

명시적 잔여5,133개를 같은4489파일 SHA와 고정 TEST 도구·같은 공개 native 입력·추가 고정한 root 소유 base Python ELF로 실행했다. **115묶음·5,133수집/5,133실행/5,133통과**, 실패·오류·skip0이며 setup/call/teardown 각각5,133통과다. 비정상 묶음/부분 통과 제외0·모든 원래 runner PID 종료·자기 새 `/tmp` PostgreSQL pidfile/프로세스0을 확인했다. JUnit 시간 합1228.054초·실제 supervisor wall1363.267초는 서로 다른 측정값이다. 문서는 모든 실행과 감사 종료 뒤 갱신했다.

종료 감사1,990참조 SHA는 `c4ced685ccdefd14d1394e604c9ef6e38490574e7b1fb140cf85edc3529479f0`다. 새 소스 전수 수용을 뜻하지 않으며, 현재 소스에서 수용된 고유 ID는5,133개뿐이다. 이전27,107개를 현재 소스 통과로 가산하지 않는다. **이번 새 전체 목록 수집/전수 실행은0**이고 기존 전체32,240 ordered ID를 이력 대조에 사용했다.

## 여러 소스에 걸친 개발 탐색 이력

| 기준 HEAD | 종료 감사의 통과 ID | 이번 이력 대조의 신규 고유 ID | 경계 |
| --- | ---: | ---: | --- |
| `907eb8ac` 최초 시도 | 9,692 | 9,692 | 실패한 묶음의 부분 통과 제외 |
| `907eb8ac` 명시 재개 | 누적11,311 | 1,619 | 앞선9,692 중복 제외; TEST native 경로 cohort 차이 유지 |
| `2a8df600` handoff 시험 보정 | 4,437 | 4,437 | 공식 실행파일 없는 TEST 환경 실패 이력 보존 |
| `07eac22e` 공식 실행파일 환경 보정 | 8,028 | 8,028 | archive 참조 목록 실패 이력 보존 |
| `0e177ec7` archive 목록 보정 | 3,331 | 3,331 | 사용자 소유 TEST ELF 실패2건 보존 |
| `6d706272` root 소유 ELF TEST 보정 | 5,133 | 5,133 | 이번 단일4489 SHA 실행 |

6개 종료 감사·plan의 원래 hash와 ID를 대조했다. 누적 중복9,692개와 관련 예비 시험·비정상 부분 통과는 합산하지 않고, **여러 소스에 걸친 개발 탐색 이력의 고유32,240개**가 이전 전체 목록과 정확히 같음을 확인했다. 문서 외 변경은 TEST3파일뿐이며 packages/scripts1,192파일의 SHA와 파일 집합은 모든 cohort에서 현재와 같다. 제품 코드는 같아도 TEST/도구/소스 cohort가 다르므로 단일 최신 소스의 최종 전수 성공으로 승격하지 않는다.

이력 감사13참조 SHA는 `e3d85736ee8cdf46f79d0d82ed1715c0eb280c9e3c817a59ac42f63567b85d0b`다. 이 대조는 새로운 시험 실행이나 GPU/물리 반환 증거가 아니다. 최종 전수는 실제 필수 경로를 안정화하고 RC 소스를 고정한 뒤 수행한다. 지금 같은 공급·목록 탐색·관리 이동을 반복해 실제 수용을 대신하지 않는다.

## 실제 환경 확인과 미해결 범위

회귀 child의 Kubernetes 환경은 계속 격리했다. 그와 **별도 진단**으로 제공된 기존 kubeconfig의 자기 인증 review와 metadata GET5회를 수행했다. 인증 정상·두 노드 Ready이며 제품/system namespace UID, workstation1/Spark UID·boot, Spark helper UID·containerID·재시작3회가 이전과 같았다. 높은 kubeconfig나 꺼진 노드 문제로 판정하지 않는다.

이 별도 실제 API 읽기를 terminal 감사의 pytest-only `actual_cluster_GPU_preserved35_operations=0`에 포함시키지 않는다. resource의 지속 변경·Secret 읽기·privileged exec·host 읽기·GPU 호출은0이다. 범위를 분리한 요약 감사6참조 SHA는 `d6b0ad603e4e0a082d32c8ccca8e490e3563e28c916c7a9a4a85f0c858252d05`다. metadata/Ready는 실제 allocation/end/fence, GPU/LWS 실행·정산 또는 설치/RC 수용이 아니다.

이전 `read_host.py`의 privileged host 사전 조회는 자동 검토가 실행 전에 거절했다. 이번에도 재시도/SSH/다른 Pod 우회는 하지 않았다. 남은 첫 단계는 같은 Spark helper `gpu-operator/nvidia-container-toolkit-daemonset-jg55w`(UID `5a209c69-1b17-49fe-bf2c-6e3d564e8750`)를 통해 기존 `/var/lib/gpu-platform/runtime-pilot-b0b5caecaa752ec92ae9923dfdc2b2f9`의 공개 manifest/inode, host Python ELF hash, 자기 UID/capability/boot만 읽는 범위 해결이다. 원문·키·Secret·DB·GPU를 읽거나 변경하지 않고 설치·서비스/노드 조작도 하지 않는 범위다. 실제 실행 전에는 인증/UID/boot/영향 범위를 다시 확인한다.

## 공간·보존과 다음 필수 작업

이번 종료 묶음의 공개 TEST ELF13개/246,001,102바이트와 파생 Go cache11,576파일/913,806,732바이트는 backup archive에 복구 가능하게 보존·해시 검증한 뒤 해당 원래 임시 사본만 정리했다. 원문/DB/키/정본 native는 이동·삭제하지 않았다. 종료 fixture는1,196,032바이트이며 루트 최소 여유1,602,230,931,456바이트를 유지했다. 루트10GiB·종료 fixture2GiB 제한을 계속 적용한다. 사용자 삭제 전 `/tmp` 원문·자격을 복구했다고 주장하지 않는다.

이번 SQL001..064/uv.lock/원본11/동결 자료 변경0·보존35DB 접근0·Unknown/Credit/slot·host/GPU/Secret/PVC/지속 리소스 변경0이다. 중앙 usage/release·원장·Credit을 그대로 사용하며 API404·Pod 종료·관측 누락·합성 fixture로 물리 반환/재실행 차단·fence를 추정하지 않는다.

**다음 필수:** 위 host 읽기 범위 해결 → 같은915 실제 Root/진행 중 IO·컨테이너/host 복구·적격 allocation/end/fence → 같은 실행 source/S1/raw/archive/headACK/current와 비영GPU/LWS/지원 다중노드 중앙 정산 → 같은 설치 P2 offline/TLS/분리 DB 역할/공식 사용자 여정 → P3 복구·운영·RC·고정 최종 전수다. 과거 Unknown 전체 해제나 선택 기능을 새 종료 조건으로 추가하지 않는다. 첫 배포판은 미완료다.
