# v0.29 실행 객체 신원과 제한 조회 구성요소

후속 상태: [v0.30 provider 계약](reader-provider-contract.md)에서 아래 N1/N2를 구현·검증했다. N3와 사용자 gateway/발급은 남아 있다. 아래 본문은 v0.29 당시 계약이다.

2026-09-18. R-07b2의 증거 저장·인가·API/client/CLI·제한 응답 변환을 구현한다. 실제 gateway HTTP transport와 provider 활성화는 후속이다. [접근 설계](cluster-access.md)·[lease](access-lease-contract.md)·[발급자](access-issuer-contract.md)를 따른다. probe audience는 그대로 전용 진단용이며 새 API는 제품 로그인만 받는다. cluster_access=false다.

## 소유권 증거

CPU/단일 GPU journal은 새로운 optional `result.execution={namespace_uid,job_uid,pod_uids}`를 보낸다. DDP는 기존 group/rank 참조를 사용한다. Job UID는 agent가 고정 manifest와 생성/관측 결과를 확인한 기록이고, Pod UID는 controller ownerReference로 Job에 연결한 기록이다. 이름이나 label로 소유자를 정하지 않는다. 중앙은 인증된 agent의 명령에서 attempt를 얻고, attempt의 workload.submitter_id와 project를 사용한다. 클라이언트가 owner/attempt를 관측 body에 임의 지정할 수 없다.

schema024 `execution_objects`는 attempt/agent/source/cluster/namespace UID/rank/resource/object UID/Job UID/최초 observation seq를 append-only로 저장한다. observation·객체 기록·ACK는 한 트랜잭션이다. 같은 rank의 Job UID 교체, 같은 cluster/namespace 안 UID 재사용·rank/attempt 충돌, Job 없는 Pod, 관리 namespace UID 불일치는409로 전체 rollback한다. 불변 command/observation FK와 고유 제약을 적용한다. Pod가 재생성되어도 이전 UID에 대한 권한이 새 UID로 자동 이전되지 않는다. 새 Pod는 별도 agent 증거가 필요하다.

조회는 최초 증거 seq가 현재 연속 ACK 이하일 때만 허용한다. 순서가 누락된 관측의 객체를 먼저 노출하지 않는다. 명령의 source/cluster/namespace/attempt를 현재 lease와 다시 대조한다. 이 기록은 **신뢰된 agent의 실행 식별 증거**이며 독립 물리 attestation이나 현재 실행 중이라는 증명이 아니다. 손상된 agent/DB에 대한 독립 검증은 별도 신뢰 경계다. `received_at`은 서버 수신 시각이다.

과거 데이터의 이름/label/operator context link를 이용한 backfill은 없다. 업그레이드 후 agent가 전송하거나 재전송한 UID 증거부터 기록한다. 오래된 CPU agent가 execution 필드를 보내지 않으면 조회는 Unavailable다. 해당 상태를 추측으로 메우지 않는다. [조사 참고 연결](inventory-links-contract.md)은 객체 권한을 부여하지 않는다.

## API와 권한

`GET /api/v1/cluster-access-leases/{lease_id}/attempts/{attempt_id}/objects`는 제품 로그인으로 호출한다. CLI는 `gpuctl cluster access objects LEASE_ID ATTEMPT_ID`, Python client는 `access_objects(lease_id, attempt_id)`다.

현재 lease owner만 사용한다. metadata 조회 권한이 있는 관리자도 타인 lease를 대리 사용하지 못한다. 현재 Approved·DB 시각 expiry·principal/membership/agent/승인자 revision·source/namespace pin을 기존 SQL gate로 검사한다. workload-observer는 본인이 제출한 attempt, 명시 승인된 project-observer는 해당 project의 attempt만 허용한다. 다른 project/owner/attempt는404, 권한 상실은403이다. tenant authority 공유 guard 안에서 조회하고 완료 직전 DB 시간으로 재검사한다.

응답은 lease/attempt/workload/project 식별자·source/namespace pin, resource/UID/Job UID/rank, 최초 observation seq/received_at/command ID/hash다. `evidence_state=Recorded|Unavailable`, `live_observation=false`를 명시한다. 빈 목록은 실제 객체 부재/자원 반환 증명이 아니다. 환경·명령 payload·image·credential·raw spec은 반환하지 않는다. 한 attempt 최대258개 증거이며 초과하면409이고 조용히 잘라 반환하지 않는다. query/Impersonate 헤더는400, 응답과 처리된 오류는no-store다.

## 제한 조회 구성요소

`RestrictedObjectReader`는 아직 외부 HTTP에 등록하지 않은 내부 구성요소다. 고정 source/cluster/namespace/namespace UID binding과 `ObjectUpstream.get(path)` port를 주입한다. 현재 제품 로그인 인가→kube-system/namespace UID 검증→고정 Job 또는 Pod 목록 조회→투영→scope/현재 권한 재검사를 한다. upstream 호출 중에는 DB authority guard를 붙잡지 않는다. 조회 도중 회수/만료/증거 변경이 발생하면 대기 응답을 버린다.

사용자가 URL·헤더·selector·continue·watch·resourceVersion을 전달하는 경로가 없다. 자원은 jobs/pods, 동작은 bounded 목록과 증명된 UID 단건 선택뿐이다. 단건도 이름을 소유권으로 사용하지 않는다. 전용 transport는 아직 없으며 테스트는 port의 모의 응답을 사용한다. 따라서 이 구성요소만으로 TLS·전용 SA·최소 RBAC가 검증되었다고 주장하지 않는다.

모의 snapshot 최대1000객체를 처리하며 continue가 있으면 부분 결과 대신502를 반환한다. 실제 transport에는 응답 byte/deadline/redirect/content-type 제한이 추가로 필요하다. 허용 UID만 반환하고 Pod의 유일한 controller가 증거의 batch/v1 Job UID인지 확인한다. UID 재사용·중복·scope 변경·잘못된 응답 형태는 거절한다. 응답은 kind/apiVersion, name/namespace/uid/resourceVersion, Pod phase 또는 Job active/succeeded/failed/ready 정수만 허용한다. annotations/labels/spec/env/ownerReferences/hostIP/조건 message·upstream cursor는 노출하지 않는다. upstream 예외 원문도 반환하지 않는다.

Secret/ConfigMap·쓰기·exec·logs/watch·discovery·raw proxy·kubectl 호환 route는 없다. 기존 probe credential로 이 reader를 호출하는 경로도 없다. 목록 조회 결과가 비어도 accounting/release/Unknown을 수정하지 않는다.

## 장애·호환·운영 전환

DB/권한 조회 실패는 허용으로 바꾸지 않는다. ingest 충돌은 기존 증거와 ACK를 보존한다. read/reader는 reservation·usage interval·ledger·Credit hold·inventory scope를 변경하지 않는다. 실행 중 GPU2·180,000μC hold를 가진 DDP fixture와 기존 GPU/CPU 여정으로 회귀 검증한다.

전환은 API/worker 중지→schema024→새 server→새 agent 순서다. 새 CPU/GPU agent의 optional execution 필드를 구 server가 extra-forbid로 거절하므로 역순 rolling upgrade는 지원하지 않는다. 구 agent→새 server는 지원한다. migration은 기존 관측·issuer·lease·회계 이력을 수정하지 않으며 보존11DB는 열거나 migrate하지 않는다. 실행 객체 보관/GC·일반 template의 더 많은 rank 지원은 후속이다.

## 요구 추적과 후속 티켓

| 연결 | 이번 증거 | 남은 수용 |
|---|---|---|
| UR-01, FR-01~03·70, NFR-03·13·14 | lease owner/project ACL·UID 증거·회수 gate·민감 필드 제거 | 전용 cluster audience, 실제 gateway/kubeconfig 발급 |
| AC-01·02 | 타인/project 거절·UID 교체·ownerReference·허용 resource·query 거절 | 실제 kubectl/user 별 격리 |
| AC-03·04 | 원자 관측/ACK, 부정 snapshot·DB 현재 권한, 조회 중 회수 후 buffer 폐기 | network/DB partition·stream 회수 SLO |
| AC-05·07 | credential 없는 UID API/CLI·실제 loopback 재시작·회계 불변 | exec auth·TLS·전용 신원·실제 cluster 여정 |

다음 구현 묶음은 R-07b2의 network/provider 부분이다. 고정 endpoint+CA와 전용 최소권한 신원을 바인딩한 bounded transport, provider 검증 증거/활성 상태, 별도 cluster audience 및 Provisioning/Active gate를 추가한다. 기본 꺼짐과 실패 시 차단, redirect/timeout/응답 제한, 다른 scope/신원 거절, 재시작/회수 중 응답 폐기를 검증한다. 이후 R-07b3 제한 kubeconfig/CLI exec, b4 실제 두 사용자·회수/장애 수용과 watch/log를 연결한다.

test cluster는 이미 지정되었다. 실제 작업 전에 기존 UID/CA·현재 자원 상태를 다시 확인하며 관리자 kubeconfig를 서비스나 사용자에게 복제하지 않는다. gateway endpoint/TLS CA·OIDC·운영 issuer/key/restore anchor·전용 upstream 신원은 아직 미확인이다.

## 다음 구현의 구체적 경계

아래 수치는 아직 실측한 운영 SLO가 아니라 다음 개발 계약의 초기 상한 제안이다. 실제 클러스터 수용에서 검증하고 조정 이력을 남긴다.

| 티켓 | 구현 단위 | 통과 기준 |
|---|---|---|
| R-07b2-N1 | 고정 HTTPS origin·CA·namespace binding, redirect 금지, 전용 자격증명 참조, get(path) transport | 임의 scheme/host/userinfo/path-prefix·redirect·TLS 오류 거절; 전체 응답2MiB·I/O5초 상한, JSON만 허용; timeout/과대/HTML 응답에서 raw body·token 비노출 |
| R-07b2-N2 | provider 검증·활성화 증거, config fingerprint와 epoch, 현재 상태 gate | 예상 cluster/namespace UID 및 전용 ServiceAccount 신원이 다르면 활성화 불가; evidence/config 불일치·만료·회수·DB 장애 시 read 전 차단; 과거 활성화 replay로 새 구성 활성화 금지 |
| R-07b2-N3 | 별도 cluster audience 발급과 Provisioning/Active 전환 | Approved만으로 cluster token 발급 불가; provider 검증 실패/중간 crash 시 Active 표시 금지; probe·agent·SDK token 거절; 재시작/회전/회수 후 구 발급 세대 차단 |
| R-07b3 | credential 없는 kubeconfig와 CLI exec | gateway endpoint+CA+exec만 포함, 파일0600·명시 overwrite·context 자동 변경 금지; 발급/로그에 관리자 credential 없음; UI 없이 승인→exec→제한 조회→회수 |

provider용 RBAC 초안은 고정 namespace의 Job/Pod get/list와 이름이 고정된 kube-system/작업 namespace의 Namespace get뿐이다. 신원/권한 검증용 review API는 별도 preflight 경로에만 허용하고 `ObjectUpstream.get`에 일반 POST를 추가하지 않는다. Node/Secret/ConfigMap·Pod write/exec·RBAC/tokenrequest 권한은 주지 않는다. 양성 권한뿐 아니라 Secret 읽기, Pod 생성, RBAC 변경 등의 음성 검사를 포함한다. 서버 측 권한 검사 결과와 실제 거절을 수용 증거에 구분해서 남긴다.

고정 대상의 endpoint/CA/자격증명 파일과 lease의 대상 pin은 서로 다른 신뢰 자료다. provider 검증은 둘을 결합해야 하며, 목록에 표시된 namespace 이름만 일치한다고 활성화하지 않는다. 자격증명 원문은 proof/DB/감사/오류 body에 저장하지 않는다. 네트워크 호출이 필요한 활성화는 사용자 지정 test cluster의 현재 UID/CA 확인과 전용 신원 준비를 거친다.

일반 namespace 전체 list 권한은 gateway 내부 신원에만 필요하다. 최종 사용자에게 그 신원이나 직접 API server credential을 발급하지 않는다. 현재 내부 reader가 namespace snapshot을 처리하므로 transport byte 상한과1000객체 제한을 넘어서는 namespace는 명시 오류로 거절한다. 다음 규모 확장 시에는 principal/lease revision과 결합한 페이지·cursor 계약부터 추가하며 raw continue를 외부로 전달하지 않는다.
