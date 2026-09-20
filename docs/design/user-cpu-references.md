# v0.74 — 계약 계층 분리와 사용자 CPU 저장소·Secret 바인딩

v0.75 추가: [agent route 계약](agent-routing.md)으로 중앙의 pool·아키텍처·참조 권한 선택과 config hash 대조를 연결했다. 아래 v0.74의 프로젝트당 agent1개·중앙 catalog 미구현 표시는 당시 범위다. 현재 구현도 운영자 선언의 선택이며 live readiness/물리 참조 수용 증거는 아니다.

기반 `e6a199c`, 2026-09-20. **ARCH-01과 UW-02b/03b3의 단일 CPU 참조 실행 경로를 구현했다.** 이 문서는 기존 [CPU 실행 계약](user-cpu-execution.md)의 참조 금지를 확장한다. 검증 결과는 [현재 상태](status.md)와 [검증 JSON](../evidence/user-cpu-references-2026-09-20.json)을 따른다. 이번에는 실제 클러스터 설치·변경·GPU 작업을 하지 않았다.

## ARCH-01: 도메인과 검증 계약의 분리

서버 domain의 serving_backends, serving_acceptance, serving_invocations, invocation_recovery, serving_witness, serving_provider, tensor_measurement에 있던 Pydantic 모델31개를 같은 이름의 `gpu_platform_contracts` 모듈로 이동했다. Protocol·도메인 오류·backend 선택·복구 context 계산은 서버에 남는다. 기존 domain 경로는 동일 클래스의 명시적 재수출이므로 기존 호출자는 import를 바꿀 필요가 없다.

공용 계약은 서버·evidence·DB·HTTP 구현에 의존하지 않는다. 새 dependency나 migration은 없다. 기존 module boundary 검사는 완화하지 않는다. 변경 전 JSON Schema31개 SHA-256을 [고정 자료](../../tests/fixtures/serving_contract_schema_v073.json)로 두고 [호환 시험](../../tests/test_serving_contract_compatibility.py)에서 기존 import 클래스 동일성·스키마 불변·독립 import를 검증한다. 기존 서명/검토/catalog/witness/provider/호출/종료 복구 시험도 수행한다. 이동한 클래스의 `__module__`은 새 공용 경로이며 Python 내부 모듈명 자체는 외부 wire 계약이 아니다.

## API·정책·운영자 바인딩

제출/시작/취소/조회 API와 CLI는 그대로다. `container-v1`, 1node, GPU0, ≤60초, SDK/checkpoint 없음의 한도도 유지한다. 이제 `storage_refs` 및 `secret_refs`를 사용할 수 있다. 시작200은 예약·실행 요청이며 참조 검증이나 Pod 실행의 완료 증거가 아니다.

두 권한 조건이 모두 필요하다.

1. 서버의 현재 프로젝트/pool 정책이 논리 storage ID의 읽기/쓰기 및 secret ID의 key를 허용해야 한다. 시작·dispatch·scheduler의 현재 권한/정책 검사는 기존대로 적용된다.
2. 전용 agent의 운영자 설정 `references`가 실제 namespace 안의 PVC/PV·Secret을 고정해야 한다. 사용자 명세는 Kubernetes 객체 이름이나 운영자 설정을 지정할 수 없다.

`references`는 선택 필드이며 생략하면 빈 매핑이다. 기존 참조 없는 설정의 journal digest는 바뀌지 않는다. 전체 설정과 마찬가지로 참조 매핑도 journal에 digest로 고정된다. 재시작하면서 같은 journal의 UID·key 권한을 몰래 바꾸면 거절한다. 다른 참조 구성이 필요하면 기존 실행을 종료·정산하고 새 agent journal/운영 등록 절차로 전환해야 한다.

| 설정 | 필드와 의미 |
|---|---|
| storage[] | storage_id, rank=0, claim{name,uid}, volume{name,uid}, access_mode, writable(기본 false) |
| secrets[] | secret_id, object{name,uid}, resource_version, keys[] |
| 제한 | 각각 최대256개, 논리 ID와 실제 이름/UID 중복·별칭 금지, 실제 사용 참조만 binding에 포함 |

[운영자 설정 예제](../../examples/user-workloads/cpu-references.json)는 기존 agent config의 `references`에 넣는 값이며 실제 클러스터 신원이 아니다. writable=false는 RO 사용만 허용한다. writable=true라도 프로젝트 정책의 쓰기 허용이 추가로 필요하다. Secret은 허용 key만 env의 secretKeyRef로 전달하며 optional=false다. Secret 값은 설정·사용자 명세·binding·journal·중앙 관측에 복사하지 않는다. 실제 작업이 자신의 허용 Secret 값을 출력하는 것까지 방지하는 기능은 아니다.

중앙 DB에는 운영자 참조 catalog를 추가하지 않았다. 따라서 시작 시 중앙 정책은 통과했지만 agent에 매핑이 없으면 생성 의도 기록 전에 거절될 수 있다. 그때 API200을 실행 성공으로 해석하지 않는다. hold는 명시적 취소/Stop 또는 만료한 grant의 미실행 증거가 관측될 때까지 유지한다. 중앙의 다중 agent capability/catalog 선택은 다음 티켓이다.

## 인증된 의존성 조회와 실행

기존 인증된 Kubernetes TLS transport로 필요한 객체만 GET한다. suspended Job 생성 전, 그리고 activation intent를 저장하기 전에 다시 검사한다.

- PVC/PV UID와 삭제 중 여부, 양쪽 Bound, Filesystem 모드, 승인 accessMode, PVC.volumeName 및 PV.claimRef의 namespace/name/UID를 대조한다.
- Secret UID·resourceVersion·immutable=true와 필요한 key 존재를 대조한다. 값은 검증 함수의 메모리 안에서만 읽으며 반환 결과나 오류에 포함하지 않는다.
- namespace/scope/node/ServiceAccount의 기존 UID·권한·건강 검사를 함께 유지한다.
- 참조 오류·404·403·불명확 전송 실패 시 unsuspend하지 않는다. 오류 뒤 자동으로 다른 이름/UID를 찾거나 PVC/PV/Secret을 생성하지 않는다.
- CPU 실행 manifest에는 승인 PVC mount와 Secret key만 넣는다. RO→RW 변조·다른 claim/Secret·추가 volume/envFrom은 허용하지 않는다. Kubernetes가 생략한 writable PVC/mount의 readOnly=false만 같은 의미로 정규화한다.

운영자가 부여할 추가 RBAC는 namespace Role의 `persistentvolumeclaims`, `secrets`에 각각 **get + 승인된 resourceNames**, ClusterRole의 `persistentvolumes`에 **get + 승인된 resourceNames**다. 참조 객체에는 list/watch/create/patch/update/delete를 부여할 필요가 없다. workload SA에는 API 권한과 token mount를 주지 않는다. 기존 실행 Role에 Secret 전체 조회 권한을 추가하는 방식은 사용하지 않는다. 이번 세션은 RBAC를 설치하지 않았다.

## 보장 범위와 운영 전제

**UID GET 검사는 Kubernetes의 이름 기반 PVC/Secret 소비를 원자적으로 UID에 묶는 장치가 아니다.** 마지막 조회 이후 activation/Pod 생성 사이에 운영자가 객체를 삭제·재생성하거나 PV 저장소 설정을 바꾸는 경합은 남는다. 일반 사용자에게 PVC/PV/Secret 변경 권한을 부여하지 않고, 승인 객체와 backing storage를 실행 종료까지 운영자가 유지하는 신뢰 전제가 필요하다. 적대적 controller나 cluster-admin까지 방어하는 admission/fence는 미구현이다. Secret resourceVersion을 고정하므로 내용이 immutable이더라도 metadata 변경은 보수적으로 거절된다.

실행 중 참조 변경 감시나 즉시 독립 fencing을 추가한 것은 아니다. node-local/CSI/NFS 실제 mount·non-root 쓰기 권한·fsGroup 처리·CNI 차단·동시 쓰기 정합성은 별도 실측해야 한다. accessMode는 사용자 간 파일 소유권이나 동시 writer 배타성을 보장하는 quota가 아니다. 저장소 용량 quota/용량별 Credit 가격도 이번 구현에 포함하지 않는다. CPU/RAM allocation 기반 사용량·내부 Credit만 기존 계약으로 정산한다.

## 장애 복구·회계·정리

기존 생성/활성화 intent·UID journal·start window·절대 deadline·불명확 응답 복구 규칙을 유지한다. 참조가 Job 생성 전 바뀌면 Job을 만들지 않는다. 생성 후 활성화 전에 바뀌면 Job은 suspended에 남는다. 사용자가 취소했을 때 활성화 시도 없음·Pod 없음이 확인되면 미실행 반환이 가능하다. 참조를 정상화해야만 Stop을 처리하도록 만들지 않는다.

실행된 작업은 기존 Pod/Job terminal 관측과 닫힌 allocation이 있어야 quota/Credit을 반환한다. 참조 404나 거절만으로 반환하지 않는다. cleanup은 attempt의 Job/Pod/NetworkPolicy만 대상으로 하고 **PVC/PV/Secret과 사용자 출력 데이터는 삭제하지 않는다.** 과거 미확정 원장이나 DB를 이 기능을 위해 수정하지 않는다.

## 검증과 요구사항 연결

[참조 실행 시험](../../tests/test_user_cpu_references.py)은 실제 임시 PostgreSQL·API·worker·SQLite journal과 주입한 Kubernetes API를 사용한다. 성공·취소·시간 초과·정산, RO/RW/Secret 전달, 두 단계의 PVC/PV/Secret 교체/누락/삭제/모드/소유 관계, 매핑/쓰기/key 거절, 복구 시 설정 변경 거절 및 비파괴 cleanup을 확인한다. 이 시험은 실제 PVC mount나 Secret 주입 성공의 수용 증거가 아니다.

| 요구사항/티켓 | 구현 증거 | 남은 검증 |
|---|---|---|
| ARCH-01 / NFR-01·03 | 공용 계약 추출, 기존 import/Schema/경계 및 서명·복구 회귀 | 독립 배포 환경의 장기 업그레이드 수용 |
| UW-02b/03b3 / FR-02·03·07·14·15·16·20·21·24 | 현재 정책 + 운영자 UID/key 매핑, 두 번의 인증 GET, suspended activation | 실제 storage/Secret·권한/CSI·경합 수용 |
| FR-29·49·50·87 / UR-02 | 기존 회계·멱등·취소·기한·Unknown 보존·비파괴 정리 | 다중 사용자·장애/격리 실제 수용 |

원본 요구사항268행의 제품 전체 완료 판정은 바꾸지 않는다.

## 다음 구현 묶음과 수용 기준

1. **UW-02b/03b3-storage-live**: 별도 시험 storage backend와 승인된 PVC/PV/Secret, 최소 RBAC, mount UID/RO 거절/RW 출력·Secret 값 비노출·cleanup 보존을 검증한다. workstation1의 과거 디스크 오류 해결은 미확인이므로 기존 데이터를 지우거나 hostPath를 임의 생성하지 않는다. 전용 임시/비파괴 시험 경로를 먼저 구체화한다.
2. **UW-02b/03b3-routing**: 현재 프로젝트당 agent1개 제약을 풀어 pool/adapter/cluster/scope/capability 및 참조 준비 상태로 선택하고, 선택 결과를 admission 트랜잭션에 고정한다. 비활성/중복 후보·권한 철회·구 agent 재전송을 시험한다. 일반 Volcano 실행 전에 이 선택 계약을 정한다.
3. **UW-02b/03b3-training**: 사용자 torchrun image/argv와 기존 Volcano 학습 runtime의 gang·Queue/PodGroup·rank UID·서비스·기한·전체 rank Stop/정산을 연결한다. 부분 생성/활성화 응답 유실/worker 소실·1rank terminal만으로 환급 금지·SDK/checkpoint 계보가 수용 기준이다. Volcano는 멀티노드 학습과 추론 모두의 scheduling에 사용한다.
4. **UW-04b/R-04**: 일반 사용자 멀티노드 GPU 학습과 LWS 추론, 독립 측정/fence·운영 OIDC/HA/ETA·보존 수용을 진행한다.
