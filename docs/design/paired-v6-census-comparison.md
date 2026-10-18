# 동일 실행의 V6·RM census 참조 유지/종료 대조

2026-10-18 KST·v731 추가 실제 검증. main f6f698f/schema062 고정·제품718/설치724 유지. [봉인 원문·감사](../evidence/paired-v6-census-comparison-2026-10-18.json). 새 physical backend나 사용자GPU/S1/중앙 비영 정산 수용은 아니다.

## 범위와 실제 결과

기존 승인 Spark helper UID/boot·driver580.178.04·설치39 SHA·V6 ABI/ops/BTF·현재 권한을 재검사했다. readonly 사전검사는 hook/메모리 할당0이다. 이어 같은 기존 V6의 **42hook 인스턴스/170trace FD**를 단회 부착했다. 새 hook 함수/권한/pin·owner-loss/재부착·host 파일/설치/OS/driver/Pod/Secret/source/key/epoch/예약/회계 변경0이다. CPU19는 자기 실행 affinity만 고정했고 자기16KiB NO_MAP sysmem/metadata root4개만 생성·정리했다.

같은 original actor를 계속 유지하며 각 RM 조회 직전/직후 native snapshot을 읽었다. **순서가 있는 대조이며 원자적 동시 snapshot은 아니다.** 다른4단계에는 census를 수행하지 않았고 실제 조회는 사전 선언한 아래2시점뿐이다.

| 동일 실행 단계 | RM 자기 메모리6필드 | V6 조회 전/후 |
| --- | --- | --- |
| exporter root·export FD 종료, import root 유지 | 모두0 | private pending1/free0; page1/DMA2/import1/SGT1 pending 유지; 완료 chain0 |
| import root 종료 | 모두0 | private pending0/free1; 위 resource pending 모두0; import–SGT–DMA 해제 chain1 |

generic RM generations는 순서대로144→224→237→317, 자기 GPU/control FD까지 닫은 terminal319/pending0이다. 조회 자체의 metadata가 관측량을 증가시킨다. whole kernel/global heap0 조건을 추가하거나 이 수치로 전체 반환을 판정하지 않는다. 42개 원래 link/program 신원·miss/recursion/error0을 확인했고 actor/thread 정상 종료·자기 FD 집합 복귀·전후22prefix/196source/parent/Python/route·제품718 원래4Pod current guard를 대조했다. actual55724 exit0·preflight64912 exit0·4exec 원문 exit0/stderr0이다. 관측7.331초는 성능/SLA 수용이 아니다.

이번에는 **같은 실행**에서 census0에 보이지 않는 참조 유지와 native 해제 연결을 함께 확인했다. 이전 v733의 root 유지 관측이나 v726의 역사적 capture를 합쳐 새 증거를 만든 것이 아니다. 다만 선택한 자기 자원의 typed 경로이며 exporter/peer/pool/GSP/전체 대상·독립 allocation/end/fence/host FD-VMA·원래 사용자 source/S1 증명은 아니다. 기존 diagnostic·ALL gate·중앙 회계와 모든 physical/실행/정산 false를 유지한다. Unknown180/oldGap은 변경하지 않았고 새 DB/TLS/PVC/Unknown row 조회는 하지 않았다.

## 시험·회귀 실패와 다음 구현

로컬 순서/실패/cleanup MODEL **6선택/6실행/6통과**(정상·start·양 snapshot/current·query·close 실패)·기존 choreography MODEL17은 원문 참조만 한다. production/TEST/new pytest0·실제 사용자 GPU 계산0이며 MODEL6/실제 조회2/native chain1을 pytest 통과에 가산하지 않는다.

원래 전체57080은 **681파일21525수집·부분14184 call 실행/14184 teardown·call 통과14183/실패1** snapshot을 보존했다. full4/5/8은 당시 terminal exit0이고 최종 전체 수용은 없다. 실패는 `test_nri_s1_pilot_rollback.py::test_same_head_competitors_issue_only_one_delete[0]`의 `sqlite3.OperationalError: no such table: scope`다. 원래 exception/complete-line phase prefix를 봉인했으며 재실행/통과 가산0이다.

소스상 writer가 O_EXCL 파일 생성/parent fsync 후 schema를 만들기 전에 `_existing_count`가 파일을 발견하고 read-only `_open_existing_chain`→`_validate`가 scope를 읽을 수 있다. 해당 stack과 부합하는 **초기 publication 경쟁 경로**이며 실제 클러스터 삭제/중앙 PostgreSQL 오류라는 뜻은 아니다. 독립 결정적 interleaving 재현·수정은 아직 하지 않았다. 다음 구현은 schema/scope의 durable publication을 경쟁 reader와 직렬화하고 crash/restart·같은 head 두 writer의 DELETE 최대1회·현재 권한/CAS/불변 이력/Unknown 비재시도 경계를 시험하는 것이다. 단순 sleep/retry·OperationalError 삼키기·fixture catch 확대는 수정이 아니다.

main/source1713은 원래 reader 종료까지 고정하고 문서 branch만 검토/커밋한다. 같은 전수 실제 종료 뒤8worker/raw/report/JUnit/source 감사·실패 보존→결정적 재현/최소 구현/관련 회귀가 CI 우선순위다. P1-O3/R2의 같은 사용자GPU/LWS·독립 적격 증거·기존 중앙 비영 정산/지원 다중노드→동일 설치P2 공식 여정/복구→고정P3/RC가 남는다. 첫 배포판은 미완료다.
