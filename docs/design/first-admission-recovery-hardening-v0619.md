# v0.619 — 최초 실행 실패의 원인·admission 경합 보정·위험 격리 재개 계획

기준 `82b4709` / schema062. 기존 제품 source `b401f05`/image616과 기존 Unknown180을 보존한다. [이번 검증](../evidence/first-admission-recovery-hardening-v0619-2026-10-13.json), [이전 적용성 감사](terminal-unknown-recovery-applicability-v0618.md), [원래 실행 이력](actual-lws-health-policy-v0615.md), [수정계획](release-simplification-revision-plan.md)을 따른다. 사용자는 원인 조사·제대로 된 복구와 독립 위험 격리 수용 계획 진행을 승인했다. 이 승인을 모든 노드의 drain/reboot·관리 서비스 중단 승인으로 확대하지 않는다.

## 1. 확인된 원인과 확정하지 못한 부분

원래 Create는 한국 시각 **2026-10-13 03:01:41.625**, LWS UID receipt는03:01:42.043, health stop은03:01:43.429였다. 기존 Delete가 응답 미확정 후 같은 명령으로 API 부재 receipt를03:02:13.799에 기록했다. Create가 이미 발행돼 외부 효과가 가능하므로 기존 중앙 Unknown 전환은 정상 안전 동작이다. 삭제/Pod 부재만으로 반환·Credit 해제를 허용하지 않는다.

당시 health 실패는 `CurrentDependenciesOrRanksUnverified`만 남았고 정확한 내부 예외는 기록되지 않았다. 정상 quota status/RV 경합과 mutable snapshot은 별도 LOCAL 결함으로 재현·image616에 보정됐지만, 이를 당시 원인의 확정으로 표시하지 않는다. scoped runtime 미설정 sandbox 오류도 당시 기록된 운영 실패이며 물리 NeverAllocated 증거는 아니다.

native 활성화 전에 health stop이 발생했다. 원래 startup은 의도적으로 `no_S1_or_runtime_attempt=true`를 보고하고, S1 journal은 후속 bind/activation에서 만든다. 따라서 이번 지정 경로의 원문은 **삭제된 것으로 확인된 것이 아니라 생성 단계에 도달하지 않은 것**이다. 중앙 외부 발행과 독립 복구 입력 확보 사이에 실패 구간이 존재한다.

한국 시각04:00:30/04:00:34에 원래 두 holder가 `activeDeadlineSeconds=3600`에 따른 **DeadlineExceeded**로 끝났다. 실제 holder container exit143과 부모가 관측한 native exec exit137은 서로 다른 대상이다. 그 전에 기존 journal 입력 없는 Unknown을 진단하며 원래 수명에 의존하는 상황이 길어졌고, TTL 종료 전 적격 복구 입력을 확보하지 못했다. 노드 전원 꺼짐이나 단순 Rancher RBAC 부족으로 설명하지 않는다.

## 2. 이번 구현: 원래 수명 재검사는 첫 admission 한 번이 아니다

`OriginalServingSequence`는 이전에 admission 앞에서만 두 port.current를 검사했다. 이후 placement/webhook/central/network 조회 동안 원래 프로세스가 사라져도 다음 mutation을 보낼 수 있었다. 이는 코드에서 확인한 독립 경합 결함이며, 원래 health stop 시점에 native가 이미 종료됐다고 주장하지 않는다.

기존 `admit`/`prepare_network`에 trusted read-only `before_effect` callback을 연결하고 같은 sequence의 `_current`를 넘긴다. reserve·prepare·각 NetworkPolicy PATCH·route·start 직전에 같은 parent/thread/ports/기존 native current를 다시 검사한다. callable 검증은 HTTP/output 생성 전에, 실패 검사는 해당 mutation intent 전에 수행한다. 성공 반환은None뿐이며 cached Ready bool/dict를 grant로 받지 않는다. 느린 start/PATCH 검사 뒤 원래 clock/deadline도 재검사한다.

callback은 새로운 권위나 원자 lease가 아니다. 검사 직후 효과 전 원래 프로세스가 종료되는 check-to-use 경쟁까지 제거했다고 주장하지 않는다. 중앙 현재 권한/CAS/멱등성·기존 최초 launch/full quota race·native 실제 효과 검사는 그대로다. 실패하면 durable 성공 prefix·Held와 prepare의 기존 Released→새Held transfer 이력을 보존하고 자동 retry/restart/close/refund하지 않는다. standalone CLI의 기존 호출 계약은 유지하며 통합 original driver에만 이 current 연결이 필수다.

## 3. 기존 중앙 경로로 가능한 복구와 불가능한 복구를 분리

start 전에 중단된 새 실행은 공식 stop API/CLI가 현재 권한·revision·원래 command의 `unissued` 여부를 원자적으로 확인할 수 있다. **중앙 Create가 발행되지 않은 경우만** 기존 `stop_group`의 logical cancellation/release가 적용된다. 로컬 callback 결과·Pod404·journal 부재를 반환 근거로 제출하지 않는다. 이미 CreateIssued라면 동일 stop 경로가 Unknown을 유지한다. 이번 과거 ApiAbsent/known UID 실행은 후자이므로 이 보정으로 해제되지 않는다.

다음 R2 필수 구현/시험은 중앙 발행 전에 갖춰야 할 original bootstrap/guardian·내구 복구 입력과, 발행 직후/관측 준비 중 원래 owner loss의 처리 구간을 기존 S1/authority 경로에 연결하는 것이다. 새 권위·NeverAllocated 소급 fact·별도 회계기를 만들지 않는다. missing input을 단순 통과시키거나 원래 Gap을 채우지 않는다. 이 조건이 해결되기 전 새 installation/admission을 반복해 Unknown을 늘리지 않는다.

## 4. 실제 현재 환경과 독립 수용 계획

현재 cluster에는 node3개, GPU node2개가 있다. workstation1은 TITAN RTX/amd64, spark-6bd6은 GB10/arm64, workstation2는 GPU0이다. 기존 두 GPU node에는 총86개의 scheduling된 Pod가 관찰됐고 기존 pilot3개·Rancher/Fleet·Longhorn·GPU operator·LWS·Volcano 등 관리 서비스가 함께 있다. 당시 GPU resource 요청 Pod0은 실제 GPU FD 부재·반환·격리를 증명하지 않는다.

`managed_parent(NodeScope)`는 cluster/node UID/boot로 이름을 정한다. 같은 GPU node/boot에서 namespace/tenant/DB 이름만 바꿔도 host 제어 영역이 독립이 되는 것은 아니다. 따라서 신규 namespace·DB로 Credit만 비우고 같은 GPU를 재시험하는 것은 승인된 위험 격리 계획의 실행이 아니다.

| 경계 | 독립 수용에서 필요한 조건 |
| --- | --- |
| 기존 데이터·재무 | old namespace/PVC/DB/원문/Unknown 보존. 신규 DB/PVC·tenant·상위 예산·issuer/자격 분리, old hold를 복사·환불하지 않음. |
| 물리 실행 | 기존 Unknown과 공유하지 않는 전용 GPU node/유효 제어 영역 또는 명시 maintenance fence. 현재성·boot·driver ALL/FD·기존 source/설치 권한을 실제 확인. |
| host/source | 기존 signed 원문과 key/epoch 보존. 새 source는 새 실행의 전향적 관측만 하며 과거 누락을 증명하지 않음. 원래 scope를 자동 채택하지 않음. |
| 새 발행 | 이번 current guard와 R2 durable failure 경로를 관련/실제 시험으로 확인한 뒤에만 새 admission. same new installation에서 P1→P2→P3 수용. |

**기본안은 사용자 지정대로 동일 workstation1/spark-6bd6 재사용이다.** 다른 노드/클러스터/H200은 필수가 아니다. 새 node pair는 관리 서비스 영향 없이 분리할 수 있을 때의 선택 대안일 뿐이다. 동일 노드의 전용 parent unit은 실제 `loaded/inactive/dead`, ControlGroup 빈 값으로 조회됐다. 이는 상태 진단이며 기존 소유권이나 GPU 반환/fence 증거가 아니다.

동일 노드 경로는 (1) old pilot/Unknown/원문·DB/PVC 보존과 기존 실행/제어 권한·unit/원래 signed ownership 대조, (2) 별도 수용 DB/PVC·예산·issuer/자격/source의 분리 계획, (3) R2 원래 guardian/내구 실패 경로와 실제 prospective physical/native gate 검증, (4) 신규 최초 발행 순서로 진행한다. 같은 NodeScope의 기존 unit/원문을 새 owner로 채택하거나 metadata만으로 공유 위험 격리를 승인하지 않는다. 다른 namespace에 old hold를 숨겨 재시험하는 것도 금지한다.

우선 비파괴 current/소유권/driver·FD/동시 실행 gate를 검토하며, reboot를 기본값으로 두지 않는다. 실제 scheduling 격리·runtime/node restart 또는 cold-boundary가 불가피해지면 기존86 Pod·DB/PVC/관리 서비스 가용성에 대한 영향과 구체적인 변경 대상/권한을 기존 승인과 대조해야 한다. 단순 taint/재부팅 하나를 과거 반환 증거로 쓰지 않으며 이번에 수행하지 않았다.

이번은 구현·로컬 시험과 실제 GET-only 원인/영향 조사다. 신규 설치/PVC/DB/tenant/RBAC/taint/drain/reboot/GPU mutation0, 기존 Unknown180 유지다. 실제 과거 데이터 복구나 독립 환경 수용 완료로 보고하지 않는다.

## 5. 실제 시험·보존·다음 증분

최종 동일 source1584의 admission/sequence/driver/port4파일 **170 수집/실행/통과**·JUnit307.021초와 기존 Unissued cancellation/Issued Unknown 대조5 nodeid **6 수집/실행/통과**·JUnit22.006초다. literal collection/JUnit exact·두 cohort의 전체 source hash 동일·사례 겹침0을 확인해 최종 관련 합계 **176/176/176**으로 기록한다. 신규11·failure/error/skip0·경고 각각2다. 예비167 실행164pass/3fail은 TEST가 prepare의 정상 Released→새Held 이력을 한 행으로 예상한 오류였고 제품 회계를 바꾸지 않고 TEST를 수정했다. 예비 결과는 최종과 합산하지 않는다.

새 /tmp PostgreSQL fixture만 사용·모두 정리·35DB 접촉0이다. 이번 전체 수집/실행0·기존 SQL/lock63·원본11/frozen45/native70·서명·과거87증거를 보존했다. package/native/제품 모듈은 변경하지 않았고 installer2/TEST2만 변경했다. 현재 product image616을 새source619의 실제 GPU 시험 통과로 표시하지 않는다. 원래 tool74303은 현재 handle missing으로 확인·새 PID/프로세스/FD로 대체하지 않았다.

다음은 **동일 두 노드**에서 기존 제어 정의의 provenance/current ownership·새 original guardian/내구 실패·R2 early owner-loss 복구 경로를 먼저 구현/검증하고, 독립 예산·자격·전향적 physical gate가 실제로 검증된 뒤 새 수용 환경을 설치하는 것이다. metadata/ControlGroup 빈 값으로 반환 승인·old Unknown 소급 정산·같은 준비/공급 반복0이다. 이후 같은 새 수용 설치의 실제 P1 GPU/NRI/raw/headACK/반환/기존 비영 정산→P2 사용자 여정→P3/RC·고정 source 전수가 필요하며 첫 배포판은 미완료다.
