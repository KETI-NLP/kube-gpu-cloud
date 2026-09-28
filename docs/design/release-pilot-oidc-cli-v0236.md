# v0.236 pinned OIDC pilot and actual API/CLI journey

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-pilot-oidc-cli-v0236-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 구현 범위

pilot renderer에 제공자 독립 시험 issuer를 추가했다. issuer는 서명 private key를 cluster에 넣지 않고 공개 JWKS와
server TLS key/certificate만 제공한다. API는 별도 내부 JWKS URL, 고정 issuer/audience/algorithm과 owner-pinned CA
SHA-256을 사용한다. OIDC verifier는 CA 파일의 절대 경로·regular file·owner·link count·쓰기 권한·크기·해시를 최초와
JWKS refresh마다 다시 확인하며 drift를 503으로 닫는다.

기존 static `route.token`은 제거했다. API와 user-serving/scope worker는 automount가 꺼진 전용 route ServiceAccount의
1시간 projected token을 memory-backed volume에 UID/GID 10001 mode0600으로 복사하고 30초마다 원자 교체한다. 이 단계는
route RBAC을 설치하지 않으며 receipt도 `route_rbac_installed=false`다. 그러므로 실제 LWS 생성 권한으로 해석하지 않는다.

기존 pilot Secret을 다시 만들지 않고 namespace UID, Secret UID, current resourceVersion을 대조해 CAS replace하는
`update_release_pilot_secret.py`도 추가했다. DB CA, 모든 DSN, cursor와 bootstrap/catalog 입력은 byte-for-byte 보존하고
release/OIDC/API TLS 항목만 교체하며 static route token을 제거한다. Secret 값은 kubectl stdin으로만 보내고 출력하지
않는다. runtime NetworkPolicy는 제품 release와 별개인 기존 DB 배포 신원 `pilot-v0235`를 계속 선택한다.

## 실제 pilot 결과

기존 namespace `gpu-platform-pilot-release-v0235`와 schema061 DB를 보존한 채 v0.236 AMD64 image를 network 없이 만들고
TLS/bearer durable ACK로 `workstation1` containerd에 반입했다. 독립 ref/content/config ID 검사와 non-root, tokenless,
hostPath0, GPU0 CPU smoke를 통과했고 import/transfer/smoke 임시 객체는 exact UID로 정리했다. node image content는
의도대로 보존했다.

OIDC Deployment/Service가 Ready가 된 뒤 기존 private Secret UID를 유지한 CAS update와 runtime rollout을 수행했다.
cluster Secret에는 공개 JWKS, issuer TLS material과 API 입력만 있으며 OIDC signing private key나 사용자 토큰은 없다.
projected route token 파일은 mode0600/UID10001이고 30초 뒤 inode와 mtime이 바뀌는 것을 원문 없이 확인했다. 최종 API,
common worker, user-serving worker, scope worker와 issuer Pod는 모두 Ready/restart0이고 동일한 v0.236 image config ID를
사용한다.

실제 CLI Pod에서 operator와 user OIDC `whoami`, 동일 project 조회, project Credit 및 사용자 Credit 조회를 수행했다.
Credit은 grant/available 1,000,000, held/provisional/charged 0으로 기존 중앙 projection을 그대로 읽었다. 잘못된 token은
HTTP401과 CLI exit3으로 거절됐다. 제품 capabilities는 의도대로 Kubernetes/GPU/serving/cluster access를 모두 false로
보고했다. 임시 token Secret, NetworkPolicy와 CLI Pod 세 개는 exact UID precondition으로 삭제 후 부재를 확인했다.

## 보존한 실패와 수정

- 최초 local image smoke는 시험 명령의 잘못된 module 이름 때문에 실패했고 올바른 설치 module로 재실행해 통과했다.
- 첫 artifact listener 호출은 허용 범위를 넘는 timeout 인자라 전송 시작 전에 실패했다. 새 bounded listener와 credential로
  실제 전송/ACK를 완료했다.
- import Pod terminal 상태가 API에 전파되기 직전 독립 verifier가 거절했다. 같은 Pod가 Succeeded가 된 뒤에만 새 검증을
  통과시켰다.
- 최초 v0.236 NetworkPolicy가 product instance를 DB selector에도 사용해 기존 v0.235 DB를 차단했다. API는
  `DatabaseUnavailable`, worker는 각 6회 재시작, CLI Pod 두 개는 인증 전 실패했다. 이 구간의 accounting write는 없었다.
  DB identity selector를 분리하고 StatefulSet/양방향 policy selector 일치 시험을 추가한 뒤 clean rollout restart0과 CLI
  여정을 다시 통과했다.

API404나 Pod terminal만으로 node image, GPU, 회계 반환을 선언하지 않았다. 실제 ref/content와 exact UID cleanup을 별도로
확인했다.

## 경계와 다음 작업

이번 수용은 실제 OIDC 검증과 읽기 전용 API/CLI 사용자 여정까지다. 시험 issuer는 login/refresh endpoint가 없는 bounded
validator fixture이며 서명 key와 1시간 token은 local private 작업공간 정리와 함께 폐기한다. production OIDC 제공자를
선정하거나 장기 token issuer로 승격한 결과가 아니다.

route RBAC은 아직 설치하지 않았고 user LWS, 진행/ETA, 중지/정산, 제한 kubeconfig 발급·철회도 실행하지 않았다. 다음
티켓은 route ServiceAccount에 exact namespace 최소권한을 부여하고 SelfSubjectAccessReview의 positive/negative matrix와
회수 실패를 검증한 뒤, 제품 API를 통한 CPU user LWS 생성→진행/ETA→중지→기존 중앙 usage/release·원장·Credit 정산을
실행하는 것이다. 그 다음 현재 지원 GPU의 P1/P2 수용과 managed backup/RPO/RTO/P3를 진행한다. NRI source session과
물리 allocation/fence 수용은 별도 실제 증거 없이는 승격하지 않는다.

## 시험

OIDC verifier·renderer·Secret updater의 최종 집중 실행은 **45/45** 통과했다. 현재 263개 테스트 파일을 네 비중복
shard(101/64/44/54파일)로 실행해 각각 1,956/1,001/1,051/1,161건, 합계 **5,169/5,169**가 통과했다. 실패·오류·
건너뜀은 0이고 기존 deprecation 경고는 shard마다 2건이다. 각 process는 새 `/tmp/gputest-*` PostgreSQL만 사용했고
종료 뒤 pytest/PostgreSQL process와 fixture directory 잔존은 0이다. 먼저 시작한 단일 process는 587건 통과 시점에
병렬 wall time 단축을 위해 중단했으며 전체 합계에 넣지 않았다.

Ruff format/check 797파일, mypy 제품435 source와 배포 script2개, compileall, design 11hash/268요구행/2,953링크도
통과했다. 제한 sandbox의 실제 TLS loopback 1건은 socket EPERM으로 실행 불가였고 socket 허용 환경에서 통과한 결과와
제품 실패를 구분한다.
