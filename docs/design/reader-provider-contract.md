# v0.30 제한 조회 provider의 TLS·검증·활성화

후속 상태: [v0.31 사용자 세션·전용 인증·제한 조회](cluster-session-contract.md)에서 N3와 첫 snapshot API/CLI, 실제 SA와 중앙 DB 활성화 결합을 구현·검증했다. 아래 본문은 v0.30 당시 계약이다.

2026-09-18. R-07b2-N1/N2의 전송과 운영 검증을 구현한다. [객체 신원 계약](execution-objects-contract.md)의 UID·owner/project 조회와 결합한다. 실제 gateway 공개와 사용자 cluster credential은 별도 N3/b3이다. 기존 probe audience와 cluster_access=false를 유지한다.

## 고정 전송과 신원

`KubernetesObjectProvider`는 명시한 HTTPS origin, CA bytes의 SHA256, source/cluster/namespace UID, agent ID, 전용 `access-reader` ServiceAccount UID에 묶인다. 현재 개발 profile은 숫자 IPv4/IPv6 origin과 `gpu-platform-dev-p-` namespace만 허용한다. hostname/DNS·URL prefix·userinfo·query·fragment·port0은 거절한다. 이 제한은 운영 hostname 지원이 완료되었다는 뜻이 아니다.

CA는 소유자 소유의 일반 파일에서 최대64KiB, token은 mode0600 등 소유자 전용 일반 파일에서 최대16KiB만 읽는다. symlink/FIFO·잘못된 CA hash·token 헤더 삽입은 거절한다. CA는 공개 자료이므로 group/world read를 허용한다. 로드한 token의 hash를 config fingerprint에 결합하며 DB에는 원문이나 비밀 파일 경로를 넣지 않는다. API만 provider 파일을 읽고 worker/openapi는 읽지 않는다. 원문은 메모리의 전용 transport에서만 사용한다.

네트워크는 고정 네 경로의 GET만 허용한다: kube-system/작업 namespace 단건, namespace의 Pod/Job 목록(limit=1000). 두 POST는 고정 SelfSubjectReview와19개 SelfSubjectAccessReview 본문만 허용하며 일반 POST/임의 review body를 거절한다. 사용자 헤더·URL·selector는 전달하지 않는다. proxy/환경 CA/ambient kubeconfig를 사용하지 않고 인증서 chain과 IP SAN을 검증한다. redirect·압축·비 JSON·비200/201·과대 응답을 거절한다.

요청의 네트워크 구간 전체에 asyncio deadline5초를 적용하고, 헤더 지연과 body를 조금씩 보내는 경우에도 취소한다. raw body는2MiB 상한이며 content-length 유무 모두 검사한다. 전체 검증은30초다. 파일 접근·JSON 처리·DB 트랜잭션까지 포함한 운영 응답 SLO는 아니다. HTTPX는 기존 lock의0.28.1을 server 의존성으로 명시했으며 다른 패키지 버전을 바꾸지 않았다. 작업 전체의 동시성·부하/HA 수용은 후속이다.

## 검증 증거와 한계

SelfSubjectReview의 username이 `system:serviceaccount:NAMESPACE:access-reader`, UID가 구성된 SA UID, groups가 표준 ServiceAccount 그룹 집합과 정확히 일치해야 한다. 이어 실제 Namespace GET으로 cluster/namespace UID와 삭제 중 여부를 확인한다. 신원 응답을 해석하는 기준은 [공식 SelfSubjectReview 계약](https://kubernetes.io/docs/reference/kubernetes-api/definitions/self-subject-review-v1-authentication/)이다.

권한 검사는 namespace2개의 이름별 get과 Pod/Job get/list를 합한6개 양성과 Secret/ConfigMap 읽기, Pod/Job 쓰기·exec, RBAC/token 생성, namespace/node 전체 list·다른 namespace Pod list 등13개 음성으로 총19개다. 정확한 bool allowed와 evaluationError 없음을 요구한다. [SelfSubjectAccessReview 계약](https://kubernetes.io/docs/reference/kubernetes-api/definitions/self-subject-access-review-v1-authorization/)에 따라 scope 없는 namespace는 전체 범위이므로 namespace가 필요한 검사는 명시한다. 검사는 대표 권한 조합이며 모든 가능한 RBAC/admission 조건에 대한 완전한 증명이 아니다. 허용된 전송 경로와 UID 필터를 별도로 강제한다.

DB proof에는 identity/scope Matched, 검사 수/계약 버전, actual_negative_requests=false만 담는다. 원시 userInfo·권한 reason/evaluationError·token은 저장하지 않는다. 실제 API의 음성 GET 시험 결과는 별도 실행 증거로 남긴다. `Verified`가 사용자 접근 권한이나 kubeconfig 발급 완료를 의미하지 않는다.

## 상태·원자성·현재 권한

schema025는 reader_providers 현재 행, append-only epoch registry, append-only revision event다. 구성은 opt-in `reader_provider` JSON에 id/epoch/agent_id/source_id/cluster_uid/namespace/namespace_uid/server/ca_file/ca_sha256/token_file/service_account_uid를 모두 지정한다. DB에는 비밀 경로 대신 binding·config hash와 현재 중앙 agent/project/namespace/관리자 revision을 저장한다.

```mermaid
stateDiagram-v2
    [*] --> Checking: 새 검증을 먼저 commit
    Checking --> Verified: 신원·권한·현재 구성 일치
    Checking --> Failed: 검증 실패
    Verified --> Active: 별도 관리자 승인
    Verified --> Checking: 다시 검증
    Active --> Checking: 갱신 검증 / 기존 접근 차단
    Failed --> Checking: 새 key로 재시도
    Checking --> Revoked: 회수
    Verified --> Revoked: 회수
    Active --> Revoked: 회수
    Failed --> Revoked: 회수
    Revoked --> Checking: 새 epoch와 새 key
```

저장 상태와 유효성은 별개다. 기한/권한/구성이 바뀌면 저장된 Active도 접근을 허용하지 않는다. Checking의 crash는 상태를 자동 변경하지 않으며 새 key로 재검증해야 한다.

검증 요청은 현재 관리자 인증과 tenant 배타 guard, If-Match, Idempotency-Key로 **Checking을 먼저 commit**한다. 이때 기존 Active를 닫는다. 네트워크 I/O 동안 DB lock을 보유하지 않는다. 완료 시 다시 현재 관리자·agent/namespace·config·revision·기한을 확인하고 Verified 또는 Failed를 원자 기록한다. 중간 회수나 새 검증은 이전 완료를 supersede한다. 감사 실패는 해당 트랜잭션을 rollback한다.

Checking commit 이후 프로세스 crash·완료 감사 실패는 Checking으로 남고 활성화할 수 없다. 동일 key 재전송은 현재 상태만 읽으며 네트워크를 재실행하지 않는다. 현재 revision을 읽어 새 key로 검증을 시작한다. 이 경로는 별도 worker 재시도/자동 Active 전환이 없다.

Verified→Active는 별도 현재 관리자 승인이다. 증거는 최초 Checking 시작 DB 시각부터 최대300초만 유효하고, 검증 시간만큼 남은 기한이 줄어든다. 만료 후 저장 state가 Active여도 active/eligible=false, 실제 gate는 차단한다. activate UPDATE에서도 DB clock 기한을 확인한다. principal/agent revision·namespace UID/config가 바뀌면 무효다. 관리자 회수는 Revoked이며 token 파일이 없어져도 회수 명령을 사용할 수 있다.

회전은 같은 provider id와 새 epoch로 수행한다. 같은 epoch에서 다른 token/config hash를 사용할 수 없고, 과거 epoch 또는 Revoked epoch를 다시 열 수 없다. Active 갱신도 새 검증의 Checking부터 시작하므로 잠시 읽기 불가 구간이 있다. 다른 id 생성은 기존 provider 폐기가 아니다. DB+외부 설정 동시 rollback을 자동 탐지하는 운영 anchor는 아직 없다.

## API·CLI와 내부 결합

| API | 권한·동작 |
|---|---|
| GET /api/v1/reader-provider | 현재 관리자, 구성/저장 상태/active·eligible/기한/proof·오류 코드; token hash는 DTO에서 제외 |
| POST /api/v1/reader-provider:verify | If-Match0 허용·reason/key; Checking→Verified/Failed. Failed도 저장된 결과200이며 state/active를 확인 |
| POST /api/v1/reader-provider:activate | 현재 Verified·일치하는 구성·증거 기한·현재 권한 필요 |
| POST /api/v1/reader-provider:revoke | 현재 관리자·CAS/key, 원문 token 파일을 읽지 않고 회수 |

미구성503, 일반 사용자403, CAS 불일치412, If-Match 누락428, 불가한 활성화/epoch 재사용409다. 처리된 오류 포함 no-store이며 감사/cache에는 token 원문이 없다. CLI `gpuctl cluster access provider-show`, `provider-verify|activate|revoke --revision N --reason TEXT --key KEY`와 Python client를 제공한다. verify client 대기 상한은60초다. API는 기존처럼 개발용 loopback만 bind한다.

`read_with_provider` 내부 조합은 현재 lease owner 승인과 Active provider 대상 pin을 확인하고 각 upstream 호출 전후 provider revision/config/기한을 재검사한다. 마지막 사용자 권한·객체 UID 재검사도 유지한다. 회수·재검증 도중 응답은 버린다. quota/Credit·실행 상태·inventory를 수정하지 않는다. 이 함수는 아직 public route로 연결하지 않았다. 제품 로그인이나 기존 probe token만으로 raw Kubernetes 조회를 공개하지 않는다.

## 실제 test cluster 검증

검증 도구는 [validate_reader_provider_live.py](../../scripts/validate_reader_provider_live.py)다. 새 디렉토리를 요구하며 기존 DB/journal을 사용하지 않는다. 운영자 kubeconfig는 bootstrap 메모리에서만 사용하고, provider에는 새 namespace의 전용 SA token만 전달한다. 첨부 파일은 Rancher 경유 주소이고 provider는 지정 cluster의 직접 API로 연결하므로 CA를 구분한다.

- cluster UID: `6ed4093c-ef08-4bab-947c-d60283ac91d1`
- 직접 API: `https://10.1.92.12:6443`, CA SHA256 `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`
- bootstrap Rancher CA SHA256: `72bdf0d8d933bd9e07df69b3399ff589b0c133c47a23df21c58a1045e86b23e3`

각 실행은 새 namespace·SA·Role/Binding·이름별 Namespace get만 허용하는 ClusterRole/Binding의6개 자원을 만들고 기록한 UID를 precondition으로 삭제한다. 직접 TLS·SA UID·19개 권한 검사·빈 Pod/Job list, 실제 Secret/ConfigMap list403, 정리 후 token401과 모든 생성 객체404를 검사한다. 실제 CPU/GPU Job, 이미지 설치, 새 플랫폼 영속 DB는 없다. 실제 gateway/사용자 kubeconfig나 실제 cluster와 중앙 provider activation을 결합한 수용 시험은 아니다. 상세 결과·두 실행 scope와 테스트 수는 [검증 증거](development-evidence.md)에 기록한다.

## 재현 명령과 운영 연결 경계

로컬 관련 검사와 전체 회귀는 저장소의 고정 의존성 환경에서 실행한다. pytest는 임시 DB·loopback TLS를 사용하며 실제 클러스터를 호출하지 않는다.

```bash
.venv/bin/pytest -q tests/test_reader_provider_https.py tests/test_reader_providers.py tests/test_boundaries_protocol.py
.venv/bin/pytest -q
```

실제 여정은 별도 명령이다. 아래 도구는 이 문서의 테스트 cluster UID/직접 CA를 고정하며 새 namespace/RBAC6개를 만들고 정리한다. 다른 클러스터용 범용 설치 도구가 아니다. 매번 존재하지 않는 결과 디렉토리를 지정하고 `result.json`의 verification/cleanup/remaining_objects를 확인한다.

```bash
.venv/bin/python scripts/validate_reader_provider_live.py \
  --kubeconfig /path/to/test_cluster.yaml \
  --directory .local/reader-provider-recheck
```

제품 API의 `reader_provider` 설정은 이미 중앙에 등록된 agent와 inventory scope의 source/cluster/namespace UID에 일치해야 한다. API가 SA/RBAC를 자동 생성하거나 관리자의 kubeconfig를 가져오지 않는다. 검증 도구의 SA는 시험 후 삭제되므로 그 설정을 영속 활성 구성으로 재사용할 수 없다. 현재 제품 명령 순서는 provider-show → 최신 revision/key로 provider-verify → state=Verified 확인 → 반환 revision과 새 key로 provider-activate다. revoke 또는 재검증 시 기존 활성 접근을 닫는다.

## 요구 추적·다음 묶음

UR-01 / AC-01·02·03·04·05·07의 upstream 신원/제한/장애 경계를 보강했다. 로컬 TLS·DB·API/CLI 재시작과 실제 전용 SA의 수용을 구분한다. schema024의 실제 실행 UID·command/observation·회계는025 전환에서 보존하며 기존24 migrations·SDK·고정 학습 코드를 바꾸지 않는다. 보존11DB는 열지 않는다.

다음 N3는 provider proof/epoch·현재 lease에 묶인 **별도 cluster audience**와 lease Provisioning/Active gate다. 기본 꺼짐·회수/만료·검증 갱신·key/epoch/DB 장애·재시작 부정 조합을 완료한 뒤 제한 gateway route와 b3 credential 없는 kubeconfig/CLI exec를 연결한다. 그 후 실제 두 사용자 격리/회수, b4 watch/log·회수 SLO를 검증한다. OIDC·gateway endpoint/TLS·운영 키/restore/HA·일반 학습/멀티노드 추론은 별도 미완료 gate다.


| 후속 티켓 | 구현 범위 | 통과 기준 |
|---|---|---|
| R-07b2-N3 | 별도 cluster audience·발급 세대, lease Provisioning/Active와 provider epoch 결합 | Approved만으로 발급 불가, 검증/회수/만료/crash/DB 장애에서 접근 차단, probe·agent·SDK token 거절, 재시작/회전 시 이전 세대 차단 |
| R-07b3 | 제한 gateway·credential 없는 kubeconfig·CLI exec | 고정 API/CA·user/cluster identity, 파일에 bearer 없음, exec credential 만료·현재 권한 확인, 허용 Job/Pod snapshot만 투영 |
| R-07b4 | 실제 두 사용자 격리·회수/장애·watch/log | 본인/명시 project 범위 구분, 사용자 간 객체·Secret·exec 거절, live UID 교체·회수 후 buffer 폐기, 수치로 정의한 회수 SLO 및 stream 종료 검증 |

자동 검증은 [TLS 검사](../../tests/test_reader_provider_https.py)와 [DB/API/CLI·업그레이드 검사](../../tests/test_reader_providers.py)에 있다. 후속 티켓은 source/cluster/namespace UID와 provider 검증 세대를 같은 판단에 묶고, 환경에서 확인하지 않은 endpoint/CA/OIDC 입력을 추측하지 않는다.
