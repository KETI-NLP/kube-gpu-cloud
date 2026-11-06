# 공식 사고 종결 이후 실행 범위 활동 분류

2026-11-06 · 기반 `41aab32b` · schema068 유지.
[검증 기록](../evidence/incident-scope-activity-2026-11-06.json).

후속 실제 수용: `f6f4b9d8`의 [같은 설치 공급과 scope 재승인](../evidence/scope-readmission-supply-2026-11-06.json)을 완료했다.
아래 worker 중지/두 worker0 공급/명시 재승인/새 worker만 복귀 순서로 scope CAS3→4와 원래11 UID를 보존했다.
중앙3 Ready/사용자 worker0이며 새 설치본의 분류 조회도 원래 종결 group 비활성을 확인했다. 이는 GPU 정상 정산 수용이 아니다.

공식적으로 종결된 옛 실행이 같은 namespace의 다음 정상 실행 준비를 계속 막던 조회를 보정한다.
기존 group의 `ApiAbsent`와 과거 Unknown은 바꾸지 않는다. 이 분류는 중앙 실행 범위의 사용 여부이며,
GPU 물리 반환·native fence 또는 새 실행 허가가 아니다.

## 종결된 실행을 제외하는 조건

gateway의 현재 scope 조회, 명시적 삭제, worker의 단계별 삭제 검사와 자동 TTL 정리가 같은 SQL 판단식을 사용한다.
기존 Stopped/Settled 이외의 group은 다음 조건을 모두 충족해야 활동 중인 실행에서 제외한다.

- 같은 원래 group/attempt를 대상으로 하는 불변 사고 접수와 그 incident를 참조하는 공식 종결 event가 있다.
- 기존 운영 부담 처리 profile과 policy, 원래 attempt의 영구 retirement가 일치한다.
- 종결 대상의 정확한 예약과 Credit hold가 현재 모두 Released다.
- 해당 group의 미해결 호출 slot이 없다. slot은 Stopped/Settled 표기에서도 정리를 막는다.

schema068의 기존 지연 constraint는 종결 event·예약/hold/slot·비청구 posting·감사가 원자적으로 완성되도록 유지한다.
새 marker, 별도 회계기, migration 또는 SQL을 통한 사고 상태 보정은 추가하지 않는다.
사고 심사 트랜잭션이 commit하기 전에는 다른 조회가 미종결 상태를 보며, rollback하면 계속 보호한다.
같은 scope에 새 group이 생기면 그 새 실행이 다시 활동 중으로 집계된다.

현재 scope 판정의 tenant·project·cluster UID·namespace 이름 경계는 유지한다.
다른 실행의 사고를 근거로 제외하지 않으며, 다른 tenant의 원문이나 사고 정보를 응답에 추가하지 않는다.
옛 group의 실행 거절, node별 launch quarantine, 현재 사용자 권한과 admission 검사는 별도 경로로 유지한다.

## 실제 조회와 공급 순서

기존 개발 API Pod에서 `gp_api` 역할의 verify-full TLS·REPEATABLE READ·READ ONLY 트랜잭션으로 조회했다.
현재 설치의 기존 조회는 원래 scope를 활동 중으로 판정했고, 후보 SQL은 공식 종결된 원래 group을 제외했다.
같은 트랜잭션에서 관련 10개 테이블의 count/hash가 같았으며 원래 retirement는 유지됐다.
이는 후보 조회의 실제 데이터 검증이며, 설치된 코드 교체나 GPU 재실행 성공이 아니다.

이번 공급 전 scope 승인은 만료돼 있었다. 재승인 전에 이 보정을 담은 worker를 그대로 시작하면 정리가 먼저 진행될 수 있으므로,
공급은 아래 순서를 따른다.

1. 현재 UID·template·replica·명령 상태를 고정하고 기존 scope-worker만 CAS로 일시 중지한다.
   사용자 실행 worker의 중지와 유지보수 guard는 유지한다.
2. 동일한 고정 후보의 API·worker 이미지와 owner 도구를 공급한다. scope-worker는 새 이미지의 replicas=0으로 보존한다.
   기존 offline 공급 도구의 `preserve-paused-deployment` 경로를 재사용한다.
3. 새 API에서 같은 원래 plan/객체 UID와 현재 revision을 확인하고 [명시 재승인](serving-scope-approval.md)을 발급한다.
   이전 worker는 새 승인 이력을 해석하지 못하므로 이때 다시 시작하지 않는다.
4. 새 scope-worker만 원래 replica로 CAS 복귀시키고 현재 승인 TTL·원래 UID 보존을 확인한다.
   이후 현재 owner·placement·gateway와 유지보수 인계를 연결하고 reserve 전 준비를 완료한다.

도중 실패하면 중지된 scope-worker와 원래 원문을 보존하고 단계별 기록으로 재개한다.
재승인 이후 승인 event를 모르는 옛 worker로 downgrade하지 않는다.
DB/PVC·source 회전·host 권한·driver·reset·reboot·새 namespace는 이 전환에 필요하지 않다.

다음 필수 수용은 같은 GPU의 새 정상 수명에서 계산·관측/head/ACK·종료·비영 중앙 정산을 완결하는 것이다.
지원 다중노드 P1, 같은 설치의 P2 사용자 여정, P3 복구·배포·고정 후보 전수 회귀는 계속 남아 있다.

## 로컬 회귀와 보존 검증

새 /tmp PostgreSQL의13전체파일에서 고유316사례가 통과했고 신규21사례를 포함한다.
공식 심사 전후·감사 rollback/commit과의 경쟁·새 service/worker의 정리·같은 scope의 새 실행·현재 재무 상태 불일치·
tenant/project/cluster/namespace 경계와 미해결 호출 slot을 검증했다. Kubernetes/host/CUDA는 TEST다.

제품 소스를 고정해 나머지6전체파일139와 gateway5전체파일150을 수용했다. TEST 보정2파일의 이전 결과는 전부 제외하고
전체27사례를 다시 실행해 통과했다. 한 보정은 로컬 Unknown hold의 released_at 불일치였고,
다른 보정은 정상 정산 없이 Settled를 만드는 TEST를 기존 SQL031이 거절해야 한다는 기대값이다.
제품 보호 조건은 완화하지 않았으며 수정 전4실패와 예비 fixture 오류·중간 통과는 최종에 더하지 않는다.

전체35,652는 수집만이며 이전35,631 ID를 유지했다. 직전 제품의295통과와 offline 설치본78도 이번 수에 더하지 않는다.
이번 분류 보정을 포함한 후속 설치본105통과와 실제 공급은 위 후속 기록에 있다. 이전 소스316과 합산하지 않는다.
2,457 source SHA·Ruff/format3·mypy1과 SQL001..068/uv.lock·원본11·동결45·원래 내구92를 대조했고 보존35DB는 비기동이다.
