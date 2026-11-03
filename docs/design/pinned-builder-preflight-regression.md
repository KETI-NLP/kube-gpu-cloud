# Pinned builder의 사전 검사 시험 경계 보정

기준은 `3b7b9dbe78ef18d862fa4953571b088218923f9e`다. [직전 배치 회귀 보정](batch-funded-start-regression.md) 이후 전체 회귀에서 발견한 TEST 구성 누락을 수정했다. 제품·공개 script·API·SQL·설치물 변경은 없다. [검증 요약](../evidence/pinned-builder-preflight-regression-2026-11-03.json).

## 실패와 수정

`test_same_runtime_forwards_native_link_pin_to_original_installer_before_effect`는 원래 pin 경로와 installer 전달을 시험하는 합성 구성이다. 가짜 lease·host·policy를 쓰는데, 이후 추가된 실제 `preflight_host_fds`를 대체하지 않아 그 타입/신원 검사에서 정상 거절됐다. 설치946을 우선 로딩한 해당 파일 전체에서도 **9개 실행·8개 통과·같은 1개 실패**로 재현했다. GPU 사전 검사 결함이나 추가 클러스터 권한 필요로 판단하지 않는다.

TEST 한 파일만 보정했다. 기존 성공 시험 ID와 pin/경로·kernel/installer 전달 단언을 보존하면서, 합성 사전 검사 포트가 **원래 lease·init·root·parent·policy 다섯 객체**를 정확히 받아 installer보다 먼저 호출되는지 검증한다. 신규 거절 시험은 같은 거절 객체가 전달되고 pin 파일시스템 검사·installer에 도달하지 않으며 boundary 슬롯이 비어 있음을 확인한다. 가짜 객체를 실제 사전 검사에 통과시키거나 제품의 FD/VMA·현재 권한·검사 순서를 완화하지 않았다.

## 실제 실행 결과

- 직전 고정 전체 시도: **35,035개 수집·17,024개 실행·17,023개 통과·1개 실패**. 공유 fail-fast로 다른 7묶음이 다음 setup에서 종료했다. 원래 8프로세스가 종료했고 강제 signal/재전송·잔여 fixture PG는 0이다. 미실행은 18,011개다. 별도 수집·JUnit·세 단계 실행 기록과 전후 4,874개 소스 해시를 대조했다. 전체 통과가 아니다.
- 앞선 sandbox 시도는 35,035개 수집 후 10개 통과·PostgreSQL setup 오류 1개로 끝났다. 로컬 소켓 제한을 실제 확인하고 모든 원래 프로세스 종료 뒤 별도 증거 루트에서 재실행했다. 그 10개를 이후 통과 수에 더하지 않는다.
- 최종 관련 **8개 전체 파일·285개 수집·285개 실행·285개 통과**. 별도 collect/JUnit ID 동일·실패/오류/skip/중복/잔여 PG 0이다. 원래 pidfd/자식/서명 이력과 실패·경쟁·재시작·현재 권한 철회·초기 실패 공동 정리를 검증했으며 host 배치/BPF/GPU 양성은 명시적 TEST 포트다.
- 현재 전체는 **35,036개 수집만·전수 실행 0·전수 통과 0**이다. 기존 35,035개 ID 전부와 신규 거절 시험 1개만 포함한다. 앞선 17,023개·347개·재현의 8개를 합산하지 않는다.
- Ruff/format 1파일과 `git diff --check`를 통과했다. 제품 불변인 TEST 증분이므로 mypy·제품 빌드·재공급을 반복하지 않았다. 초기 Ruff의 `zip(strict=...)` 누락은 최종 실행 전에 수정했다.

관련 시험의 첫 실행 요청은 자동 권한 검토 시간 초과로 프로세스 생성 전 중단됐다. UNIX 소켓 생성과 bind를 구분해 bind 제한을 확인했고, 허용된 동일 로컬 범위 재시도에서 실제 285개를 실행했다. 이를 제품 실패나 클러스터 권한 거절로 기록하지 않는다.

비공개 원문은 `.local/regression-evidence/pinned-preflight-contract-20261103`, 전체 원문은 `.local/regression-evidence/full-funded-batch-local-20261103`와 앞선 `.local/regression-evidence/full-funded-batch-20261103`에 보존한다.

## 보존과 다음 작업

제품은 여전히 **946파일/`195ab52af379`/schema067**이다. 직전 실제 배포 기준은 중앙946/067·노드944/source8이며 이번 새 실제 조회·배포·GPU/host/BPF·DB/Unknown/Credit/source 변경은 0이다. 실제 GPU/LWS/독립 운영 반환·비영 정산의 새 수용 증거도 없다. SQL001..067·lock·원본11/동결 자료와 보존35DB를 보존했다. 로컬 시험은 새 `/tmp`만 사용했고 보존35DB를 시작하거나 migrate하지 않았다.

다음 전수는 새 고정 commit에서 모든 35,036개를 다시 실행한다. 같은 8개 동시 실행 범위에서 ID를 균형 분할하고 각 분할 안의 원래 파일/사례 순서를 유지한다. 다른 분할에 위임한 ID는 전체 제외나 skip이 아니며, 전체 합집합·중복·실행/JUnit ID를 대조한다. 실패를 모아 진단하되 어느 실패도 성공으로 바꾸거나 이전 소스의 통과를 재사용하지 않는다. 기존 기록의 시간은 분할 균형에만 사용하고 수용 결과·완료 날짜로 사용하지 않는다.

이후 **P1-O3/R2 원래 native/독립 제어·적격 운영 반환→현재 사용자 binding/정상 quota·예산의 실제 GPU/LWS·관측/기존 중앙 비영 정산·다중노드→동일 설치 P2 공식 사용자 여정→P3 복구/운영/RC**를 수용한다. 완료 공급/DB 이행 반복·과거 Unknown 소급/별칭 우회·새 회계기·선택 기능 확대·routine 재승인은 없다. 첫 배포판은 아직 미완료다.
