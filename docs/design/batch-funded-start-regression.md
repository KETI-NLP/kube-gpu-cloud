# 배치 실행의 기동 예산 계약 회귀 보정

기준 commit은 `d8fa20f28cf38b15bd849766c045e7232218ffb9`이다. [기동 창 계약](funded-cold-start-window.md)과 [실제 중앙946/schema067 배포](funded-start-deployment.md)는 유지한다. 이번 변경은 TEST 7파일과 문서뿐이며 제품·공개 script·API·SQL·설치물은 변경하지 않는다.

## 발견과 수정

전체 회귀의 첫 실패는 DDP 두 GPU의 Credit 예약 기대값이었다. 제품은 새 grant의 시작 창까지 예약하는데 기존 시험은 실행60초와 정리30초만 계산했다. 같은 계약의 기존 11사례를 선택 재현해 모두 같은 불일치로 실패함을 확인했다. 제품의 예약 가격이나 실제 사용 정산을 낮추지 않고 시험을 현재 계약에 맞췄다.

- 기본30초 시작 창: 2 GPU × (시작30초 + 실행60초 + 정리30초) × 1,000µcredit/GPU초 = 240,000µcredit.
- 명시300초 시작 창: 같은 조건의 예약은 780,000µcredit이며 grant의 실제 실행 잔여는 여전히60초다.
- checkpoint 재시작: 새 grant는 시작30초를 다시 예약한다. 실행 잔여59초의 예약은238,000µcredit이다.

기존 DDP/Volcano의 성공·실패·취소 사례 ID를 모두 보존하고, 각각300초 시작 창의 세 결과를 추가했다(신규6사례). 두 시작 창 모두 예약 만료를 원래 grant의 `start_before + remaining_ms + cleanup_margin_ms`와 대조한다. 기존 최종 사용량 청구는 DDP4,000/Volcano2,000µcredit으로 그대로여서 시작 여유 전체를 실제 사용으로 청구하지 않는다. 전체 rank 해제·재전송/replay·실패·경쟁·재시작·checkpoint·관측기 퇴역/격리·진척 보고 검증을 유지한다. 동시 admission 시험의 지갑은 새 예약 한 건과 정확히 같은240,000으로 고쳐 경쟁 제한을 보존했다.

## 실제 실행한 시험과 증거 수준

[공개 요약](../evidence/batch-funded-start-regression-2026-11-03.json), 비공개 원문은 `.local/regression-evidence/batch-funded-contract-20261103`과 `.local/regression-evidence/full-schema067-20261103`에 보존한다.

1. 수정 전 고정 소스 전체 시도: **35,029수집/547실행/546통과/1실패**. 실제 실패가 공유 fail-fast를 발동해 다른7묶음은 다음 setup에서 종료했다. 원래8프로세스가 정상 종료했고 강제 signal·재전송·잔여 fixture PG는 없다. setup/call/teardown 세 단계 통과를 대조했다. 이는 전체 통과가 아니다.
2. 기존 불일치 재현: **11실행/11실패**, 오류/skip0. 이 결과를 최종 통과 수에 합산하지 않는다. checkpoint 기대값은 별도 코드 검토에서 확인했다.
3. 최종 관련 **14전체파일347수집/347실행/347통과**, 별도collect와 JUnit ID 동일·실패/오류/skip/중복/잔여PG0. 새 `/tmp` PostgreSQL만 사용했고 설치946을 우선 로딩했다. Ruff/format7파일·`git diff --check`를 통과했다. 제품 불변이므로 mypy와 재빌드는 이번에 반복하지 않았다.
4. 현재 전체 **35,035수집/전수실행0/전수통과0**. 기존35,029 ID 전부와 신규6만 포함한다. 다음 전체 실행은 새 고정 commit/독립 증거 디렉터리에서 모든 ID를 다시 실행하며 위546·347·직전426·2,034를 더하거나 재사용하지 않는다.

첫 full launch의 누락된 `/tmp` 공개 TEST helper는 worker 시작 전 실패했다. 보존된 동일 SHA의 공개 바이너리만 복구해 별도 launch 원문을 남겼고 자격·관측 원문·실행 권위는 복원하지 않았다. 전체 실행 중 추적4,872파일의 전후 해시는 동일했다.

## 실제 환경과 남은 필수 작업

실제 중앙은 **946(`195ab52af379`)/schema067**, 노드는944/source8이다. 현재 GET-only 대조로 원래 node/boot/helper/API/가드/GET 대상이 유지됨을 확인했다. 실제 DB 새 조회/쓰기·host/GPU/BPF/reset·서비스·binding/grant·source 변경은0이며 기존 DB 실제 보존은 직전 배포의 독립 READ ONLY 증거와 구분한다. 로컬 TEST의240,000은 과거 R2의 보류180µcredit을 소급 재가격하는 값이 아니다.

SQL001..067·`uv.lock`·원본11/동결 자료를 보존했고 보존35DB를 시작하거나 migrate하지 않았다. 중앙 사용량/해제·원장·Credit·현재 권한/CAS/멱등성/불변 이력·원자 감사는 그대로다. 합성 반환을 실제 GPU 반환/fence나 기존 Unknown 해제로 해석하지 않는다.

다음은 현재35,035 고정 전수 회귀와 **P1-O3/R2 원래 native/독립 제어·적격 운영 반환 실제 수용→현재 사용자 binding/정상 quota·예산의 GPU/LWS·관측/기존 중앙 비영 정산·다중노드**다. 완료한 공급/DB 이행/CPU smoke를 반복 gate로 만들지 않는다. 같은 설치 P2 공식 API/CLI/worker 사용자 여정→P3 복구/운영/RC로 마무리한다. 개발 전용 클러스터의 기존 승인 범위는 재질문하지 않으며 Unknown SQL/timeout/별칭 우회·global backing 연구 필수화·선택 기능 확대는 없다. 첫 배포판은 아직 미완료다.
