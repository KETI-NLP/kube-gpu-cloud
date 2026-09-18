# v0.31 사용자 클러스터 세션·전용 인증·제한 snapshot

2026-09-18. R-07b2-N3와 첫 제한 조회 경로를 구현한다. [provider](reader-provider-contract.md)와 [lease](access-lease-contract.md)의 독립 상태를 유지하며, 승인만으로 cluster credential을 발급하지 않는다. kubeconfig/Kubernetes 호환 discovery·watch/log와 운영 TLS/OIDC는 후속이다.

## 구현 계약

별도 `cluster_issuer` 설정은 issuer_id/epoch/key_file을 받는다. 32byte 소유자 전용 키·새 issuer ID를 사용하며 probe issuer와 ID/키/epoch를 공유하지 않는다. audience는 `gpu-platform:cluster-reader:v1`, token prefix는 `gpc1`이며 probe의 gpa1/MAC domain과 다르다. 현재 key 파일이 바뀌거나 사라지면 기존 process도 차단한다. DB에는 hash·발급 시각·세대만 남긴다.

schema026의 cluster_sessions는 lease별 Provisioning/Active/Failed와 독립 revision을 기록한다. 승인 lease revision/회수 generation, provider id/epoch/revision/config hash, issuer binding 및 기한을 고정한다. provision은 소유자만 요청하며 session If-Match(최초0), lease_revision, reason/key가 필요하다. Provisioning을 먼저 commit해 이전 세션을 닫고 DB lock 밖에서 전용 upstream 신원/권한을 다시 확인한다. 완료 시 현재 승인/권한/구성/기한을 재검사해 Active 또는 Failed로 기록한다. 중간 crash/감사 실패는 접근을 허용하지 않는다. 같은 key는 현재 상태만 반환하며 새 key·현재 revision으로 재시도한다. 한 사용자당60초에5회만 provision을 시작한다.

유효 기한은 승인 lease와 provider 검증 증거 중 먼저 끝나는 시각이다. provider를 재검증/회전하면 이전 세션은 자동 재활성화되지 않는다. issuer 회전·권한 revision 변경·lease 갱신/회수도 이전 세션/token을 무효화한다. 상태의 Invalidated/Expired는 현재 판단이고 과거 이력을 수정하지 않는다. 회수는 기존 lease revoke를 사용한다.

cluster credential은 소유자·현재 Active 세션에서만 발급한다. 유효기간은 최대60초이며 session/lease/provider 기한 이하다. 발급 응답은 멱등 cache에 저장하지 않고 Idempotency-Key를 거절한다. lease당60초에10회 제한을 적용한다. 서명만 유효한 미등록 token은 사용할 수 없고 매 요청에 현재 DB 권한·발급 기록·세대·기한을 확인한다.

첫 reader API는 승인 lease/attempt의 Job·Pod 요약만 제공한다. 사용자 token은 upstream에 전달하지 않는다. immutable execution UID/owner/project·controller와 scope를 검사하고 민감 필드를 제거한다. 각 upstream I/O 전후 및 마지막 응답 전에 권한/세대/기한을 확인하며 회수 중 buffer를 버린다. arbitrary query/Impersonate·다른 resource는 허용하지 않는다. DB lock을 네트워크 I/O 동안 잡지 않는다.

## API·검증 기준

- 관리: GET /api/v1/cluster-issuer, POST :activate (현재 관리자·CAS/key).
- 세션: GET /api/v1/cluster-access-leases/{id}/session, POST /session:provision (소유자·session CAS/key/lease revision).
- 발급: POST /api/v1/cluster-access-leases/{id}:cluster-credential (제품 로그인·고정 audience).
- 조회: GET /api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/{jobs|pods} (cluster token만).
- 기존 lease DTO는 provisioning_state/credentials_available를 현재 구성 및 세션으로 투영한다. 관리자의 metadata 열람은 사용자 대리 발급/조회 권한이 아니다.
- CLI는 issuer/세션 관리와 내부 발급→제한 조회를 제공하며 token을 출력·파일 저장하지 않는다.

검증은 실패/crash/감사 rollback·재전송/CAS·회전/복구·권한 변경·DB 단절·만료·조회 도중 회수·다른 사용자/tenant/profile·실제 loopback HTTP/client/CLI 재시작을 포함한다. 기존25 migrations/SDK/고정 학습 프로그램과 과거11DB를 보존한다. 실제 cluster·GPU 실행 결과와 로컬 fixture를 구분해 기록한다.

다음 R-07b3은 credential 없는 kubeconfig/CLI exec와 고정 gateway TLS/주소·Kubernetes 호환 경로다. b4 실제 두 사용자 격리·회수 SLO·watch/log, 외부 restore anchor·HA/부하·OIDC는 남아 있다.

provision의 HTTP200/CLI exit0은 결과를 저장했다는 뜻이다. 검증 실패도 state=Failed 또는 effective_state=Invalidated로 반환할 수 있으므로 후속 발급 전 active=true를 확인한다. 미구성503, 타인 lease404/관리자 대리 발급403, 미활성 세션403, 잘못된 token401, CAS412·If-Match 누락428, rate limit429를 구분한다. 조회 중 회수/검증 변경은 buffer를 폐기하며 upstream 경계에서503으로 마스킹될 수도 있다. session 조회와 처리된 오류는 no-store다.

provider 증거의300초 상한을 세션에 그대로 적용한다. provider 재검증 후에는 소유자가 새 session revision/key로 다시 provision해야 하며 기존 사용자 token의 수명을 몰래 늘리지 않는다. 이 개발용 갱신 절차와 장기 stream/운영 자동 갱신의 수용은 별개다.

## 저장·이력·호환성

| 저장소 | 역할·보존 규칙 |
|---|---|
| cluster_sessions | tenant/lease별 현재 revision·state, 승인 revision/generation, provider ID/epoch/revision/hash, issuer binding, 시작/종료 기한·오류 코드 |
| cluster_session_events | revision별 append-only 상태·사유·당시 승인/provider/issuer/만료 snapshot. 세션 갱신 뒤에도 원래 발급 근거를 보존 |
| cluster_credentials | token_hash, tenant/lease/session_revision, issued_at/expires_at. 당시 불변 event에 FK를 두며 원문 token은 저장하지 않음 |
| access_issuers/epochs | 기존 issuer 저장소를 재사용하되 ID의 audience 변경과 다른 audience의 과거 key/epoch 재사용을 거절 |

승인 metadata의 state는 Requested/Approved/Denied/Revoked를 유지한다. `provisioning_state`는 독립 세션의 현재 판단이며 `credentials_available`은 현재 소유자에게 발급 가능한지다. 관리자 열람에서는 active 세션이 보여도 credentials_available=false다. 현재 구성 없는 process는 발급 가능을 광고하지 않는다. 따라서 기존 AccessLeaseView의 Literal[false]/Unavailable만 가정한 client는 갱신해야 한다. 기존 paths/input contract와 다른 DTO는 유지한다.

```mermaid
sequenceDiagram
    participant U as 사용자 API/CLI
    participant P as 플랫폼
    participant D as 중앙 DB
    participant K as 고정 Kubernetes API
    U->>P: 승인 revision + session CAS/key로 provision
    P->>D: 현재 승인/provider/issuer 확인, Provisioning commit
    P->>K: 전용 SA로 신원·19개 권한 재검증
    P->>D: 현재 세대·권한·기한 확인, Active/event/audit commit
    U->>P: cluster credential 요청
    P->>D: 현재 Active + 발급 hash/event 참조 저장
    P-->>U: 최대60초 전용 token
    U->>P: token + lease/attempt + Job/Pod snapshot
    P->>D: 현재 권한·UID 증거 확인
    P->>K: 고정 목록 조회 (사용자 token 전달 안 함)
    P->>D: 현재 권한·세대·기한 재검사
    P-->>U: 허용 UID의 최소 metadata/status
```

서버의 network 호출 중 tenant authority lock을 유지하지 않는다. 마지막 권한 검사가 끝난 직후 이미 완료되는 일반 응답의 전달까지 취소하는 물리적 보장은 없고 stream/회수 SLO는 별도다. DB 장애·pool 고갈·기한 경과는 응답을 허용하지 않으며 cache로 우회하지 않는다. 관리 status 조회는 권한/설정 불일치 때 Invalidated를 투영할 수 있으나 DB 장애 자체를 성공으로 감추지 않는다.

## 사용·재현과 실제 검증 범위

CLI는 `gpuctl cluster access` 아래 `cluster-issuer-show`, `cluster-issuer-activate --revision N --reason TEXT --key KEY`, `session-show LEASE`, `session-provision LEASE --revision N --lease-revision N --reason TEXT --key KEY`, `read LEASE ATTEMPT pods` 또는 jobs를 제공한다. issuer/provider를 관리자로 검증·활성화하고 사용자 lease를 승인한 후 소유자가 세션을 활성화한다. `read`는 매번 내부 발급한 token을 메모리에서 사용한다.

```bash
.venv/bin/pytest -q tests/test_cluster_sessions.py
.venv/bin/pytest -q
.venv/bin/python scripts/validate_cluster_sessions_live.py \
  --kubeconfig /path/to/test_cluster.yaml \
  --directory .local/cluster-session-recheck
```

[로컬 검사](../../tests/test_cluster_sessions.py)는 임시 PostgreSQL, TLS upstream과 실제 loopback API/client/CLI로 신원·현재 권한·두 사용자와 project 위임·민감 필드 투영·재시작·회수를 검증한다. [실제 시험 도구](../../scripts/validate_cluster_sessions_live.py)는 기존 reader bootstrap의 생성/UID 정리 경계를 재사용하고 callback에서 중앙 agent/scope 등록·provider 활성화·lease/세션·발급·DB 재연결·회수를 연결한다. 실제 cluster에서 workload/agent 실행은 없으며 미등록 attempt는404다. 실제 Job/Pod snapshot·kubectl·두 사용자 실제 workload 격리를 통과했다고 계산하지 않는다.

두 실제 여정의 새 namespace/SA/RBAC 각6개는 모두 정리하고 임시 DB를 삭제했다. 최초 여정 뒤 감사 이력의 binding/FK를 보강했으며 최종 소스로 다시 검증했다. 상세 수치·scope UID·이력은 [개발 증거](development-evidence.md)와 [검증 JSON](../evidence/cluster-sessions-2026-09-18.json)에 기록한다. 원본11hash/268요구와 과거25 migrations·고정 코드39개를 보존한다.

| 후속 티켓 | 구현/검증 기준 |
|---|---|
| R-07b3-a | 고정 gateway TLS/주소·제한 Kubernetes discovery/조회. 사용자 입력으로 upstream/CA를 바꾸지 않고 지원하지 않는 resource/format/query를 명시 거절 |
| R-07b3-b | token 없는 kubeconfig·CLI exec. 소유자만 생성하고 파일0600/명시 덮어쓰기, stdout ExecCredential만 token 허용, 현재 세션/기한 확인·key 회전 후 재발급 |
| R-07b4 | 실제 두 사용자/workload의 허용/거절·명시 project 위임·UID 교체·회수/만료·DB/API 단절/재시작. 회수 SLO를 수치로 정해 측정하고 watch/log는 별도 stream 재인가 |

UR-01/AC-01~07의 일부를 보강했으며 전체 수용 완료는 아니다. quota/Credit·Unknown 회계와 실제 GPU/멀티노드 학습/추론 목표를 그대로 유지한다.
