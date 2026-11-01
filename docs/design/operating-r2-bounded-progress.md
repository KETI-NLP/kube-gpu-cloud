# 원래 driver의 제한된 연속 진행과 실제 회수 근거 확인

2026-11-01 · 기반 `cb92b667` · v0.829 후속 / schema066.
[검증](../evidence/operating-r2-bounded-progress-2026-11-01.json).

## 이전 결과에서 이어진 작업

직전 실제 bootstrap2·LWS 배치·기한 만료·원래 exit0/정리·관련368 수용은 진행이었다.
완료된 설치/member4/source4를 반복하거나 과거의 다음 작업으로 되돌리지 않았다.
이번은 같은 Unknown 회수 근거의 실제 읽기 전용 확인과, 독립적으로 가능한 기존 driver 연결이다.

## 실제 동일 attempt의 회수 근거

현재 같은 node/boot/helper/API·중앙 replica0를 대조하고 기존 API 역할 `gp_api`로
verify-full TLS·`SET TRANSACTION READ ONLY` 안에서 group과 증거 개수만 조회했다.
group `a910529b-8f6e-45d2-9236-fde6222006e5`는 ApiAbsent이며 LWS UID를 유지하고
Create/Delete 명령은 모두 Done이었다. 해당 group의 다음 이력은 각각0건이었다.

- `runtime_operating_pins`, `runtime_operating_returns`
- `allocation_authority_snapshots`, `release_authority_facts`

이는 GPU 할당/사용0의 증명이 아니라 필요한 원래 근거가 없다는 결과다.
기존 `runtime_operating_review`는 prospective pin과 그 원래 allocation/return 원문을 요구한다.
현재 종료 기록을 새 pin이나 원문으로 소급 생성하지 않았고 운영 정산·회수 요청도 하지 않았다.
기존 unissued 해제도 Pending·LWS UID 없음·명령 미발행 조건을 요구하므로 이번 상태와 다르다.
API 부재나 명령 Done을 물리 반환/fence/회계 권위로 해석하지 않는다.

공식 최종 GET4/4는 ExecutionUnknown/revision6·예약 활성·ApiAbsent·Credit 보류180 microcredits/
청구0·각 quota GPU2 보존을 확인했다. 이번 실제 cluster/host/DB/RBAC/PVC 변경은0이다.
readonly 진단의 처음 `ORDER BY position`은 실제 schema에 없는 열이라 rollback·실패했고
`created_at`으로 보정한 같은 조회만 수행했다. 자격/DSN/키/원문은 출력·커밋하지 않았다.

## 기존 driver를 한 연속 호출로 연결

`FirstPilotDriver.progress_prepared(owner, read_pods, *, max_rounds)`를 추가했다.
새 실행기나 회계기가 아니라 다음 기존 메서드의 같은 caller 순서 연결이다.

1. 이미 한 번 admission한 같은 sequence에서 실제 member를 관찰한다.
2. 한 round마다 원래 노드별 `advance_observer_once`를 한 번씩 호출한다.
3. 양쪽이 PublisherObjectsCurrent를 반환한 경우에만 기존 `launch_once`를 요청한다.
4. 기존 launch가 fresh observer/원래 포트/current/deadline 검사를 모두 통과해야 frontend를 요청한다.

PublisherObjectsCurrent는 확인을 시작할 시점의 힌트이지 권한이나 Ready 대체물이 아니다.
준비 도중 원래 native pipe를 불필요하게 직렬 poll하지 않는 기존 경계도 유지한다.
launch 안의 각 bind/activate/start 전 fresh 검사는 제거하거나 결과를 cache하지 않았다.

`max_rounds`는 엄격한 정수1..64다. 권한/기한 lease가 아니라 한 호출의 작업량 제한이다.
한도가 소진되면 observation_pending을 반환하며 같은 실제 객체만 유지한다.
예외는 즉시 전파하고 부분 journal을 보존한다. 자동 재예약/재시도/rollback/close/환불이나
background worker는 없다. source/생성 응답 유실은 기존 journal의 명시 reconcile 절차를 따른다.
매 round intent/결과를 원래 owner 전용 불변 기록으로 남기고 elapsed_ms는 진단에만 쓴다.
알 수 없는 provider 상태 문자열이나 원격 예외 상세는 진행 기록에 보관하지 않는다.

같은 원래 sequence 신원을 콜백 전후에 검사하고 owner/PID/thread/boot/포트·재진입을 거절한다.
중간 sequence 교체나 native 결과 유실에서 다음 노드/launch를 계속하지 않는다.
frontend_requested는 기존 frontend 요청 반환일 뿐 GPU Ready/실행 성공/정산 권위가 아니다.

기존 FIRST의 실제 원래 caller가 두 startup 준비를 확인하고 현재 입력을 가진 경우에만 다음처럼
연결한다. 저장된 영수증에서 driver나 닫힌 수명을 새로 만들라는 사용법이 아니다.

```python
driver.request_admission(
    owner, operator, deployment_id, profile_id, revision,
    keys, draft, policy, route_pins,
    network=network, policy_hashes=policy_hashes,
)
progress = driver.progress_prepared(owner, read_pods, max_rounds=32)
# Pending이면 같은 살아 있는 caller/driver를 유지한다.
# 종료/rollback/물리 반환·정산은 각각 원래 명시 경로에서 별도 검증한다.
```

개별 단계마다 사람/도구 왕복이 필요했던 부분을 연결했으나 실제90초 창 내 수용을 입증한 것은
아니다. 초기 설치/자격/원래 수명 확보나 P2의 전체 공식 CLI 여정 완료를 대신하지 않는다.

## 검증 수준과 보존

최종 같은4,739파일 SHA에서 관련7전체파일 **290수집/290실행/290통과**·새33·실패/오류/skip/
중복/잔여 임시PG0다. Ruff check/format2·mypy1 통과다.
실제 로컬 CPU Popen/pipe와 원래 sequence의 member graph/Ready 반복 결합,
예산/Pending 재개·owner/fork/재진입·부분/유실/알 수 없는 상태·native 실패·기한 검사를 포함한다.
기존 두 프로세스→로컬 HTTP/새 `/tmp` PostgreSQL 중앙 정산/claim 결합도 통과했다.
GPU/노드/native/kernel/관측 양성은 TEST이며 실제 GPU 정산 수용으로 확대하지 않는다.

초기 새26 선택 통과는 최종33의 일부로 합산하지 않는다. 기존368/옛33,847도 이월하지 않는다.
현재 프로젝트 전체 수집/전수·새 실제 GPU/NRI/원문/정산은0이다.
초기 closure 타입 오류1·format/스타일 보정은 최종 전에 해결했다. 마지막 상태 진단이
pytest 정상 종료와 겹쳐 PID 부재로 실패했지만 원래 실행 handle의 exit0를 확인했으며
그로 인한 재시작이나 시험 통과 수 변경은 없다.

audit23참조 SHA `292cd14abfa51723398b8de50906d9abd1864ecf6e455184d77b61f75900f386`,
직전152참조를 유지한다. 중앙933/3ab·host933/ceaac·SQL001..066·uv.lock·원본11/동결45·
보존35DB·원래 source/키/epoch/원문을 보존했다. 제품 image나 노드 설치본은 교체하지 않았다.

## 다음 필수 작업

P1-O3/R2의 원래 이력이 없는 동일 Unknown을 기존 복구 계약 안에서 안전하게 다룰 수 있는지
검토하고 준비/원격 검사 비용을 분리 계측한다. 새로운 source/pin으로 과거를 소급하거나
임의 SQL/기한·새 프로젝트/예약으로 우회하지 않는다.
그 뒤 새 연속 경로의 실제 기한 수용·GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송/
재시작·독립 allocation/운영 반환·기존 비영 원자 정산/claim·다중노드→동일P2 공식 여정→
P3 장애/복구/RPO·RTO/runbook/고정RC전수다. 첫 팀 사용 배포판은 아직 미완료다.
