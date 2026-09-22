# v0.160 S1 자격 경계 포함 현재 소스 로컬 전수 회귀

2026-09-22 KST, 기반 `3782beb`, schema057. [실행 명세·샤드별 파일](../evidence/local-full-regression-v0160-2026-09-22.json)을 따른다.
이번 변경은 로컬 회귀 검증 기록이다. 제품 코드·권한·회계나 실제 배포 수용은 바꾸지 않았다.

현재 `tests/`의 214개 파일에서 4,411건을 수집했다. 파일별 건수를 기준으로
비중복 네 묶음(1,103/1,103/1,103/1,102건)을 구성하고 각각 별도 pytest
프로세스와 새 `/tmp` PostgreSQL fixture를 사용했다. 결과는 네 묶음 모두
**수집 건수만큼 통과**, 합계 **4,411/4,411 통과**, 실패·오류·건너뜀 0이다.
실행 시간은 순서대로 2,181.92/2,704.97/2,313.84/2,061.99초였고,
각 프로세스에서 같은 외부 라이브러리 deprecation 경고 두 종류가 나왔다.
이는 네 프로세스의 비중복 전수이지 단일 pytest 호출이나 프로세스 간
통합 시험은 아니다. v0.158의 4,402/4,402는 v0.159 코드 변경 전 결과로
그대로 보존한다.

설계 무결성·JSON·샤드 파일 중복/합계·`git diff --check`를 확인했다.
`/tmp/gputest-*`·`/tmp/gpurestore-*` 잔여 디렉터리는 없었다. 보존35DB
시작·migrate, 실제 cluster/host/managed DB/GPU 접촉과 중앙 원장·Credit
변경은 없다. 이 결과는 P3의 로컬 회귀 준비 근거이며 실제 S1 등록,
독립 allocation/fence, 물리 GPU 반환·중앙 정산, P2 동일 설치 사용자 여정,
P3 운영 배포·복원 수용이 아니다. S1 `NotReadyForApproval`, P1-O3/V1/V2·
P2·P3 미수용을 유지한다.

다음 필수 단계는 대상과 허용 변경 범위가 지정된 격리 pilot host·managed DB·
registry에서 S1 공급망·license/CVE·PSA/RBAC·host 영향을 대조하고 실제
독립 allocation/fence 원문→중앙 usage/release·원장·Credit을 수용하는 것이다.
그 뒤 P2 동일 설치 사용자 여정과 P3 배포·복원을 검증한다. 현재 셸에 있는
다른 H200 context를 임의 대체 대상으로 사용하지 않는다.
