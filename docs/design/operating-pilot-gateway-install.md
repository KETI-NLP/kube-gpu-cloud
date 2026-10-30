# 전용 pilot gateway의 실제 설치·인증·제한 접근

2026-10-30 · 기준 `ef064174bc6d296e4fb5dc8da2c000c80eb3cb6e` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-pilot-gateway-install-2026-10-30.json) · [현재 상태](status.md) ·
[기존 TLS 연결](operating-pilot-gateway-tls.md).

## 완료한 범위

개발 클러스터의 기존 v0829 DB/역할/프로젝트/실행영역을 재사용하는 전용 API와 user-serving-worker를 실제 설치했다.
기존 API에 label을 붙여 전용 gateway로 간주하지 않았다. 새 gateway는 단일 container·무init·UID10001·
read-only root·capability ALL drop·GPU0이며, 기존 중앙 API/worker/DB/PVC/관측 archive는 보존했다.
기존 사용량·반환·원장·Credit·CAS 경로 외에 별도 회계기나 SQL migration을 추가하지 않았다.

| 구분 | 실제 대상/결과 |
| --- | --- |
| 새 gateway | `gpu-platform-serving-gateway-v0829`, namespace UID `f41b6d95-d809-4929-9912-4f2db64085f6` |
| API | `gpu-platform-api-5b5548dd5b-xh287`, UID `b0693972-9802-4b73-aa0f-5f8e97e2fee9` |
| worker | UID `37125a8a-699d-4363-8bce-cb94188b4520`, 실제 일반 worker child1 |
| 설치 image | `gpu-platform-pilot-runtime:local-v0829-gateway-fa36542fc75b`, config `sha256:c817ef3139cc12d0e588710cc8e84d1d56668c51ef702710d8214642c6feea47` |
| 제품 bytes | 928파일 / `fa36542fc75b08064963c467f03a76885bc6cdb0e7d4ed8b95ca8221ce0518b6` |
| 기존 중앙/host | 중앙 `41b8353f` 유지·host 마지막 수용본 `18c45577` 재설치/회전0 |
| 현재 실행 | 원래 사용자 실행영역 Pod0/LWS0·TLS Draft revision1/미예약 |

이번 명시 생성은 초기18+봉인 설정2+자기 namespace GET2=22객체, 새 소비자용 canonical route10이다.
자동 생성된 Pod/ReplicaSet/default SA 등은 이 수에 합치지 않는다. API/worker는 마지막 확인 때 같은 UID·Ready·재시작0이다.

## 설치 계약과 실행 순서

`scripts/release_pilot_serving_gateway.py`는 기존 `install_release_pilot_bundle.Installer`의 create-only 불변 journal을 재사용한다.
새 lifecycle/accounting DB를 만들지 않는다. 공개 Python 렌더 API와 실제 CLI 설치기를 구분한다.

1. 원래 pilot bundle의 private input Secret data, 새 wheel manifest와 API/engine TLS material을 비공개 호스트에서 준비한다.
   `prepare_inputs(...)`는 원래 issuer/cursor와 선택 역할 DSN을 재사용한다. API와 worker는 자기 DSN만 받으며
   worker에 API 개인키/cursor를 mount하지 않는다. 새 gateway에는 archive mount가 없고 원래 중앙 archive를 유지한다.
2. `initial(plan, role_inputs, api_tls, engine_tls, startup_source)`로 초기 객체를 렌더한다.
   bundle JSON은 `plan`, `configuration`, base64 `role_inputs`/`api_tls`/`engine_tls`, `startup_source`, `initial`을 담는다.
   `gateway.write()`로 owner-private 디렉터리에 저장하고 **파일 bytes SHA256**을 설치 CLI에 전달한다.
   plan은 실제 cluster/보존 namespace/node UID·boot, DB/OIDC Pod UID/IP와 selector, DNS Service UID/IP/selector,
   image/config ID·frontend IP/NodePort·CA/name/port를 고정한다. wildcard/다른 역할 자격을 대신 넣지 않는다.
3. 동일 bundle SHA/target/subject/history로 `--phase initial`을 실행한다. 현재 권한과 원래 peer/node를 매번 재검사한다.
   중간 CREATE 결과가 불명확하면 원래 intent/UID를 조회한다. 누락을 재생성하거나 외부 객체를 채택하지 않는다.
4. 실제 원래 Deployment→ReplicaSet→Pod UID/spec/image/재시작0을 확인한 뒤 `--phase bind`를 실행한다.
   `binding.json`, `activate.json`, `activation-receipt.json`을 비공개 출력하며 이 단계는 클러스터 읽기 전용이다.
5. `--phase access`는 **자기 gateway namespace 이름 하나 GET**만 주는 ClusterRole/Binding2를 같은 journal로 생성한다.
   namespace list/create/patch나 다른 namespace/Secret 권한이 아니다. 별도 소비자 route10은 기존
   `serving_catalog_scope_access.py prepare→execute`로 원래 Ready scope/owner/TTL/소비자 UID를 검사해 설치한다.
6. `--phase activate --activation-sha256 <원래 receipt 파일 SHA256>`로 현재 원래 UID와 봉인 내용을 재대조한다.
   immutable 설정 Secret2를 만든 뒤에만 일반 API/worker child가 시작된다. 선언된 구성만으로 Ready/authority를 추정하지 않는다.

CLI 공통 인자는 `--bundle`, `--bundle-sha256`, `--history`, `--target`, `--kubeconfig`, `--expected-subject`다.
각 인자의 원래 private 경로/값을 모든 단계에서 유지한다. 비밀을 argv나 출력에 넣지 않는다.
현재 설치 기록은 `.local/regression-evidence/operating-gateway-deploy-20261030/`에 보존돼 있다.
개인 자격/Secret 원문을 공개 문서나 git에 복사하지 않는다.

`pilot_serving_gateway_process.py`는 UID-bound manifest와 역할별 모든 파일 SHA를 확인해 새0700 runtime에만0600으로 복사한다.
설정 대기 timeout/다른 UID/역할/schema/로컬 profile/파일 탈출/변조는 child 시작 전 거절한다.
projected CA를 고정하고 token 파일만30초마다 원자 교체한다. 실패/중지 시 원래 child를 종료하고 불확실한 child를 다시 시작하지 않는다.
Pod/컨테이너 재시작 뒤 남은 runtime을 자동 채택하지 않는다. 복구는 새 incarnation/binding/명시 CAS 재연결이 필요하며
그 실제 운영 복구 수용은 P2/P3에 남는다. 캐시 삭제나 기존 UID의 재시작 횟수 초기화로 대신하지 않는다.

## 실제 결함 보정과 제한 권한

기존 canonical route 이름은 cluster/execution scope/RuntimeClass만 반영해 **같은 scope의 다른 소비자**에서 충돌했다.
실제 `CatalogGrantAlreadyExists`로 새 쓰기 전에 거절된 원래 기록을 보존했다. 기존 role/binding을 덮어쓰지 않았다.
`--consumer-identity-names`는 bounded v2 route에만 opt-in이며 product namespace/UID·SA 이름/UID를 이름 seed에 추가한다.
기존 기본값/bytes/권한 rules/cleanup 재생성 검증은 유지한다. flag 제거·다른 소비자·기존 binding 채택을 거절한다.
원래 route suffix `9d94474fcf14`의 UID/rules10을 보존하고 새 `2f1dc9b0ea42`10개를 설치·정확 replay POST0으로 확인했다.

실제 own-gateway 검사에서 자기 namespace GET 부족도 확인했다. namespaced Role로 namespace GET을 주거나
광역 권한을 부여하지 않고 위 access 단계의 이름 한정 GET2로 보완했다. API/worker 각자의 projected 신원으로
실제 v2 gateway namespace/SA/Pod/spec/TLS Secret UID/RV 검사를 통과했다.
SSR2·SSAR 허용4/거절8: LWS create와 지정 TLS Secret GET은 허용, 중앙 private Secret GET·DB Pod exec·node patch·ClusterRole create는 거절했다.
Kubernetes credential을 개발 호스트나 다른 Pod로 내보내지 않았다.

## 실제 시험과 로컬 시험을 구분

- 원래 승인 TLS `10.1.92.1:18766` 경로로 workstation1에 공개 image를 import했다.
  원래 ref/content·config ID 검증, CPU smoke exit0/재시작0·marker 확인 후 임시 import4+smoke1을 원래 UID 조건부 정리했다.
  host GPU/NRI/서비스 변경·새 image 재빌드는 없었다. image 압축 bytes는124,536,972다.
- 실제 새 gateway의 일반 installed CLI10회: 사용자/운영자·Draft/scope/quota/Credit/placement 조회7성공,
  만료/audience 오류·사용자 운영자 호출3거절이다. CLI는 새 Pod에서 기존 loopback 고정 TLS 옵션을 사용했다.
  **외부 CLI TCP 고정 주소 지원으로 확장하지 않았다.** 그 옵션에 비loopback IP를 준 예비 호출1은 로컬 exit2다.
- 개발 호스트→workstation1 NodePort31443은 별도 실제 DNS/SNI/CA 고정 요청으로200/401/401을 확인했다.
  다른 CA의 TLS handshake 실패(exit35/HTTP000)·다른 이름의 실패(exit60/HTTP000), 정상 readiness200도 확인했다.
  이는 port-forward의 성공으로 외부 CNI를 대체한 결과가 아니다.
- 정책은 frontend `10.1.92.1/32`와 DNS/DB/Kube/OIDC 정확 목적지만 허용한다.
  worker→동일 살아있는 API Pod:8443은 실제 timeout으로 차단됐고 외부 허용 frontend는 같은 API에 성공했다.
  DB5432/OIDC9443은 실제 Pod IP를 고정하되 TLS 원래 Service DNS/CA/issuer를 유지한다.
  **아직 GroupAttempt가 없으므로 이는 bootstrap 정책 수용**이다. 실제 groupID의 완전 runtime client/engine/실행영역 정책 검증은 남는다.
- API/worker의 실제 child 각1·자기 DSN만·worker 개인키/cursor 없음·private0700/0600·원래 CA와 원자 token 파일 교체를 확인했다.
  파일 교체를 실제 JWT 만료/갱신·재시작 복구 수용으로 올리지 않는다. 임시 제품 token8·scope 역할 DSN·복사한 Kube token을 정리했다.

최종 고정4,572 source의 관련8전체파일 **231수집/231실행/231통과(신규37)**, 실패/오류/skip0·경고2·새TMP PG 종료다.
설치7wheel/31의존성·928동일 bytes에서 신규 파일36개를 재검증·제품 source bridge0이다.
37번째 사례는 새 `/tmp` PG에서 기존 owner/회계 snapshot 유지·route10/정확 replay를 시험한다.
전체 **32,700은 수집만**: 이전32,663 ID 유지+신규37, 이번 전수 실행/통과0이다. 중간 결과/재검증/실제 CLI를231에 가산하지 않는다.

SQL001..066/uv.lock·원본11/동결45 hash 보존·보존35DB 미접촉·Ruff/format6·mypy4·diff를 확인했다.
비공개 audit397참조 SHA는 `3787fe7bc694623d24c83bd1184268a0d4a21a585af3a1af837f7639cdcb8c41`다.
로컬 준비 디렉터리/인증서 CN/결과 파일명/검사 환경 의존성/검사 단언의 예비 실패를 보존했다.
성공한 import/smoke/CREATE를 wrapper 오류 때문에 재발행하지 않았고 비밀/SQL/권한 검사 우회는 없었다.

## 다음 필수 P1-O3/R2

1. 같은 TLS Draft `b82a1639-bccb-4102-9bce-333ed9d4e718`에 이번 실제 v2 gateway의 새 placement를 공식 API/CAS로 연결한다.
   옛 HTTP Draft/profile·원래 scope/route/source4는 보존한다. 완료 생성/회전은 반복하지 않는다.
2. 실제 GroupAttempt 전 원래 중앙 API/worker의 v2 호환성과 단일 소비자 소유권을 확인하고 필요한 원래 UID/CAS rollout만 적용한다.
   원래 host bootstrap/live FD custody·grant 전 운영 policy/pin/NRI를 연결한다.
3. 같은 실제 GPU/LWS의 두 S1/raw/archive/headACK/current·유실/재전송/재시작·독립 심사·기존 원자 정산/정산 후 claim·지원 다중노드를 수용한다.
   실제 groupID가 생긴 뒤 원래 bootstrap client 정책을 CAS로 완전 runtime 정책에 연결하고 scope/engine 정책·제한 호출을 함께 검증한다.
4. 동일 설치 P2 사용자/제한 자격·중지/복구→P3 배포/장애/복구/RPO-RTO/RC·최종 고정 전수를 완료한다.

이번 Ready/OIDC/metadata/합성 fixture는 GPU allocation/fence/반환·재실행 차단·정산 증거가 아니다.
API404/Pod 종료/관측 누락으로 Unknown/Credit/slot을 해제하지 않는다. 실제 GPU/사용자 추론·첫 배포판은 아직 미완료다.
