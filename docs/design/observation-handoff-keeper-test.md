# 관측 handoff의 관리 child·keeper 신원별 시험 보정

## 범위와 원인

기준 HEAD는 `907eb8acd1526f36d13eaeaf1fbaf095e3d817ea`, v0.829 후속/schema064다. 제품915파일의 SHA는 `8863a200aedca8a7afa67022b4a1bb68ac004d96741045ef4b1575c9e138ecf8`이며 [고정 offline 공급](settled-recovery-offline-cohort.md)은 그대로다. 이번 제품/script 변경은 없다. [검증 기록](../evidence/observation-handoff-keeper-test-2026-10-30.json)은 두 중단 이력과 보정 뒤 관련 시험을 구분한다.

첫 전수는 `scoped_runc.opened()`가 TEST native ELF 상위의 쓰기 가능/다른 소유자 경로를 거절했다. 원래 공급 bytes의 결함으로 판정하지 않는다. 공유 backup 디렉터리 권한이나 제품의 경로 검사를 완화하지 않고, 같은 공개 manifest/ELF 3개를 새 private `/tmp`에 검증 복사했다. manifest SHA는 `bae7b9588e2ede3ee8b564c12c3ebc5c0ec3ec466911d8208203e90eeea3f6e7`이며 ELF bytes도 모두 원래와 같다. 이후 비계측 관련39개가 통과했다. 진단과 이 39개를 전수 통과 수에 가산하지 않는다.

명시적 잔여 재개에서 `test_real_gated_child_receives_only_owned_duplicate_and_same_TLS_before_native_denial`이 실패했다. Python의 공유 `subprocess.Popen` spy는 manager뿐 아니라 이미 제품에 구현된 독립 keeper 생성도 관측한다. 원래 시험의 전역 생성 횟수1 가정이 실제2와 맞지 않았다. 제품의 독립 keeper를 제거하거나 FD/Root 보안을 완화할 사유가 아니다.

## 변경 계약

`tests/test_runtime_observation_handoff.py`의 위 함수 하나만 바꿨다. 실제 반환 child 객체로 manager와 keeper를 분리해 관측한다.

- 예상 child는 정확히2개이며 둘 다 `close_fds=True`다. 알 수 없는 추가 child는 실패한다.
- 원래 manager의 정확히6FD·같은 TLS listener·custody private file FD 제외 단언을 유지한다.
- 실제 keeper child는 원래 bootstrap과 정확히1개 control FD를 받는다. TLS listener/custody private file FD는 받지 않는다.
- 실제 native preflight 거절 뒤 keeper가 GPU pair를 보존하지 않으며 manager.close 뒤 keeper가 정상 종료하는지 추가 확인한다.
- 원래10개 assertion 표현은 모두 보존했다. 함수 밖의 AST와 다른4480개 소스 SHA는 문서 갱신 전까지 불변이었다. 새 TEST 함수/기능/권위/회계기는 없다.

## 실제 결과와 중단 이력

| 실행 | 수집·선택 | exit0 batch 고유 통과 | 제외/실패 | 판정 |
| --- | ---: | ---: | --- | --- |
| 원래 전수 시도 | 전체32,240 두 번 동일; 실제 선택9,884 | 9,692 | 비정상 batch 부분92통과 제외; setup2 경로 오류+중단 여파16 | 전수 미완료 |
| 같은 소스 명시 재개 | 잔여22,548 계획; 실제 선택1,875 | 1,619 | 비정상 batch 부분112통과 제외; 위 call1실패·중단 여파 | 전수 미완료 |
| 보정 전 단독 재현 | 1 | 0 | 정확히 같은1실패 | 실패 이력 보존 |
| 보정 뒤 관련4전체파일 | 122 | 122 | 실패/오류/skip0; 경고6 | 관련 시험 통과 |
| 보정 뒤 전체 목록 | 32,240 | 0 | collect-only, 실행0 | 수집만 완료 |

원래 전수/재개는 모두 종료했고 자기 새 `/tmp` PostgreSQL pidfile/프로세스는0이다. 전수 종료 감사 SHA는 각각 `fced14688336694680671fd32f38b16fd2cd5c90db7da66c9fc94f3c0bf61782`와 `13dafa857f773ab42a2572e35964d9fda0150ca4819e94926dbb6521ffee2a16`이다. 전수 중단을 성공으로 바꾸지 않는다. 이전 소스의 합11,311은 개발 탐색 이력이고 현재 수정 소스의 전체 수용에 가져오지 않는다. 원래 잔여20,929도 이전 목록의 이력이지 현재 전체 통과 증거가 아니다.

관련122는 handoff/manager/keeper/lifetime 4파일이다. JUnit181.676초·수집/JUnit ID 일치·동일4481 SHA 전후 불변·새PG pidfile0을 확인했다. 실제 자기 CPU 프로세스/pidfd/SCM/부모 소실·경쟁·로컬 TLS와 native 사전 거절을 시험했으며 Root/GPU/중앙 승인 양성은 TEST다. 이 시험에 PostgreSQL이 실제 생성됐다고 주장하지 않는다. 관련 감사28참조 SHA는 `3276755e45d85ce077b25faa3ace508c5c74e4cdfd586b0eb16fbc7fa01fa04a`다.

현재 전체 목록32,240은 원래 ordered ID와 같고, 관련 시험과 같은4481 SHA이며 collect-only exit0/20.438초다. 실행 phase 파일/새PG pidfile0이다. 별도 수집 감사10참조 SHA는 `88b8c2ee4e6690ef91c9db2db5a436488220623ae384c577565729a81ea2f0d4`다. 문서는 모든 실행 종료 뒤 갱신했다.

## 실행·보존 절차

시험에는 pidfd를 제공하는 system Python3.12.3의 고정 TEST 환경을 사용한다. Miniforge Python을 대신 사용하지 않는다. 공개 native pair는 모드0700/current owner의 새 짧은 `/tmp` 아래 manifest0600/ELF0700·일반 파일/nlink1·상위 경로/해시를 확인한다. 원래 공급 bytes는 유지한다. TEST만의 경로 차이를 단일 전체 도구 cohort로 표시하지 않는다.

실행 전 루트 여유10GiB·등록 fixture4GiB 예산을 확인한다. collection·관련·전수의 원래 handle 종료 전 TEST/제품/문서를 수정하거나 중복 실행하지 않는다. 중단 원문·JUnit·source-before/after·원래 exit 결과를 backup에 보존하며 비정상 batch 부분 통과를 제외한다. 재개는 명시적 나머지 ID·입력·소스 차이를 기록한다. 재개0045에서 생긴 중복 공개 TEST ELF15,318,811바이트는 감사 가능한 backup archive에 보존했다. 삭제/권위 원문 소실로 처리하지 않는다.

이번 실제 cluster/GPU/host 설치·Secret/DB/PVC·Unknown/Credit/slot 변경은0이며 보존35DB 접근0이다. SQL001..064/uv.lock/원본11/동결 자료는 수정하지 않았다. 사용자 삭제 전 `/tmp`의 옛 원문·자격을 복구했다고 주장하지 않는다. 이후 임시 공간은 새 실행마다 한정해 사용하고 증거는 backup에 보존한다.

## 미완료와 다음 티켓

첫 배포판은 미완료다. 관련122 통과/전체 수집을 실제 P1/P2/P3·RC 수용으로 올리지 않는다. 이전 privileged host 읽기는 자동 검토가 실행 전에 거절했고 구체 읽기 범위의 응답은 아직 없으며 재시도/SSH/다른 Pod 우회0이다. 높은 kubeconfig가 필요한 것으로 판정하지 않는다. 실제 단계 전 최신 인증·UID/boot·영향 범위를 다시 확인한다.

다음은 남은 회귀 결함 확인과 안정 소스의 최종 전수, 같은915의 실제 Root/진행 중 IO·컨테이너/host 복구 및 적격 allocation/end/fence다. 이어 같은 실제 실행의 source/S1/raw/archive/headACK/current와 기존 중앙 usage/release·원장·Credit 기반 비영GPU/LWS/지원 다중노드 정산을 수용하고, 같은 설치의 P2 offline/TLS/분리 DB 역할/사용자 여정과 P3 복구/운영/RC를 마무리한다. 합성 fixture/관측 누락/Pod 종료는 GPU 반환·fence 근거가 아니며 과거 Unknown 전체 해제를 새 배포 종료 조건으로 삼지 않는다. 완료 공급·관리 이동·선택 기능을 반복하지 않는다.
