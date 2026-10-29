# 공식 실행파일을 갖춘 회귀 환경과 설치된 사용자·복원 여정

## 범위와 원인

기준 `2a8df600887cb4eeb5638f8e2916cf351b39787e` / v0.829 후속/schema064다. 제품915파일/SHA `8863a200aedca8a7afa67022b4a1bb68ac004d96741045ef4b1575c9e138ecf8`·공급 wheel/native/V6는 바꾸지 않았다. [검증 기록](../evidence/installed-journey-regression-cohort-2026-10-30.json)은 환경 보정과 제품 변경을 구분한다.

이전 소스 회귀의 남은20,929개를 현재4483 SHA에 고정해 실행한 개발 탐색에서 `tests/test_release_user_journey.py::test_current_environment_completes_fresh_postgres_api_cli_worker_journey`가 실패했다. 기존 TEST system Python 환경의 `bin`에는 Python만 있고 공식 `gpu-platform-server`·`gpuctl`이 없었다. `scripts.release_user_journey._executable()`의 정상 거절이다. pytest의 제품 `PYTHONPATH` 연결은 실제 설치된 console script를 대체하지 않는다. 여정은 자식 환경에서 `PYTHONPATH`를 제거하므로 가짜 wrapper·외부 symlink나 시험 skip으로 해결하지 않는다.

## 원래 실행 종료·감사

원래 handle11648/supervisor2811506은 exit1로 종료했다. 539묶음 계획 중159묶음이 종료됐고 나머지는 시작하지 않았다. 실제 선택4,693개 중 **exit0 묶음의 고유4,437개 통과**만 확정한다. 원래 call 실패1건과 중지 신호에 따른 다른3개 비정상 종료 묶음을 보존했다. 비정상 묶음의 부분129통과는 제외한다. raw setup/call/teardown 숫자를 확정 통과로 올리지 않는다.

동일4483 SHA 전후 불변·수집/phase/JUnit ID·도구/native pin·자기 새 `/tmp` PostgreSQL pidfile/프로세스0을 대조했다. 종료 감사2,781참조 SHA는 `e1e718d830e3b4ee9c0edd695c7788ebf6242d9318ca733d40d2e6ed1024cc61`이며 backup의 원래 실행 디렉터리에 보존했다. 공개 중복 TEST ELF13개/197,390,481바이트는 원래 runner가 종료한 뒤 검증된 backup archive로 복구 가능하게 보관했다. raw/키/DB/현재 canonical native는 이동하지 않았다.

이전 소스의11,311통과와 이번4,437을 합쳐 현재 전체 통과로 표시하지 않는다. [그 이전 경로·keeper 시험 보정 이력](observation-handoff-keeper-test.md)도 그대로다. 이번 전체 프로젝트 수집은0이며 기존32,240은 수집 이력이다. 남은16,492 ID는 이 개발 탐색의 잔여이지 현재 전체 소스/RC 수용 증거가 아니다.

## 환경 보정과 관련 전체 시험

먼저 이전에 공식 offline 설치된 dependency31/product7 환경의915 payload를 현재 source payload와 대조했다. 별도 TEST 도구2,118파일과 기존 guard를 사용해 제품 모듈이 설치 경로에서만 로드되도록 검증했다. 제품 개발 src bridge는0이다. 사용자 여정·채워진 복원·복원 후 disposition 차단의 **3전체파일49수집/49실행/49통과**·실패/오류/skip0·경고2·JUnit166.883초다.

기존 TEST Python 환경을 수정하지 않고 새 `.local/regression-python-installed.ovRJXu3F`를 만들었다. 같은 system Python3.12.3 bytes와 기존 공식7wheel을 offline/no-index/no-deps로 설치했다. 기존 개발 의존성 연결은 원래와 같으며 독립적인 제3자 dependency 설치 수용으로 주장하지 않는다. 실제 console script는 새 prefix 내부 일반 실행파일이고, 별도 자식의 제품7모듈 설치 위치·자기 pidfd open/close·기존 환경 보존·도구1,004파일을 검증했다. 새 권한/host/GPU 실행기는 없다.

새 도구 환경에서도 같은 **49수집/49실행/49통과**·실패/오류/skip0·경고2·JUnit108.642초다. 두 검증은 같은4483 SHA·같은49 ID이며 설치915파일을 setup/teardown/session 종료마다 검사했다. 제품 src bridge0이지만 두 번째 환경의 개발 의존성 연결은 명시한다. 검증98실행/98통과에서 중복49를 제외한 고유49다. 원래 exit0 4,437과 ID 겹침은0이지만 서로 다른 도구 cohort이므로 전체 회귀 수용으로 합산하지 않는다.

최종 감사37참조 SHA는 `0cf7d81f34b76245791be0b3a3e3c10cbcd7a1b173f447b4a5b6cd2133eed0ef`다. 정상 설치 결과 SHA `2cd9b83b5ecf71ea4e72d6d188a8799fda210c4bfb3c5dad2ebe7264baf68264`, 별도 도구 결과 SHA `c359b20a388eebfad68a713c1f786f6d53f93d36eea442f8895bb51043a76448`, 도구 manifest SHA `b82521e8d842fd89dcf98113dbc254dfd593386ed4ab5779ad1f19837bfa25ef`를 고정했다. 원래 실패를 성공으로 덮어쓰지 않았다.

별도 도구 준비 중 uv의 기본 HOME cache가 sandbox에서 읽기 전용이라 exit2였던 단계는 시험 실행0으로 보존했다. HOME 권한을 바꾸지 않고 backup의 private `UV_CACHE_DIR`로 해결했다. 읽기 전용 import probe의 distribution/import 이름 혼동도 보존하고 실제 `gpu_platform_sdk`로 대조했다. 이 probe 보정은 제품/pytest 실패가 아니며 별도 통과 수에 가산하지 않는다.

## 증거 수준·보존 경계

실제 로컬 Unix-socket PostgreSQL·127.0.0.1 HTTP API·CLI·worker 재시작·API 재시작·멱등 replay·중앙 원장/Credit transaction과 새 격리 DB의 dump/restore를 실행했다. 실행 mode는 TEST `fake`이며 실제 GPU 작업/물리 반환/fence는 아니다. 복원 외부 권위/anchor도 TEST다. 정상 process gate는 복원과 재시작 뒤에도 닫히며 실제 권위 수용·Unknown 해제는 없다. 실제 pilot TLS/동일 설치 P2·P3/RPO/RTO/RC 수용으로 올리지 않는다.

두 검증 모두 새 `/tmp` fixture만 사용하고 마지막 pidfile/프로세스0이다. 제품/script/TEST/SQL001..064/uv.lock/원본11/동결45는 수정하지 않았으며 문서는 모든 시험 종료 뒤 갱신했다. 보존35DB 접근·실제 cluster/GPU·Secret/PVC·Unknown/Credit/slot 변경0이다. 과거 사용자가 삭제한 `/tmp` 원문·자격을 복구했다고 표시하지 않는다.

## 다음 실행 절차와 필수 잔여

남은 개발 회귀는 공식 console script를 가진 별도 TEST prefix를 사용한다. Python 존재나 `PYTHONPATH`만으로 설치 여정 준비 완료를 판단하지 않는다. 새 환경을 고정한 뒤 실제 console 경로·915 bytes·기존 도구 pin·현재 source SHA·모든 이전 runner 종료·루트10GiB/등록 fixture 예산을 대조한다. 임의 wrapper·skip·경로 보안 완화는 금지한다. 증거는 backup·로컬 DB는 새 private `/tmp`만 사용한다. 기존 개별 `gp-rg` registry용 보조 runner를 새 여정 metadata에 무조건 적용하지 말고 실행별 cohort/temporary 기록을 사용한다.

다음은 보정한 도구 환경의 잔여 개발 검증과 종료 감사다. 실제 단계는 이전 자동 검토가 실행 전에 거절한 공개 manifest/host Python hash/자기 UID·capability·boot의 읽기 전용 host 조회 범위 응답이 아직 없고 재시도/SSH/다른 Pod 우회0이다. 더 높은 kubeconfig 부족으로 판정하지 않는다.

그 범위 해결 뒤 동일915의 실제 Root/진행 중 IO·컨테이너/host 복구와 적격 allocation/end/fence, 같은 실제 실행 source/S1/raw/archive/headACK/current·비영GPU/LWS/지원 다중노드 중앙 정산을 수용한다. 이어 같은 설치 P2 공식 사용자 여정과 P3 장애·복구·운영/RC·안정 소스 최종 전수를 수행한다. 과거 Unknown 전체 해제·완료 공급/관리 이동·선택 기능을 새 종료 조건으로 추가하지 않는다. 첫 배포판은 미완료다.
