# Gateway 복구 준비 CLI와 만료된 실행영역의 경계

2026-11-01 UTC · 기준 `fc8bf1d5` · v0.829 후속 · schema066.
[검증](../evidence/operating-gateway-recovery-preparation-2026-11-01.json) ·
[이전 로컬 CAS 코어](operating-gateway-recovery-core.md).

## 완료한 구현과 실제 수용 수준

`scripts/prepare_pilot_gateway_recovery.py`에 공개 `prepare`와 `verify-plan` CLI를 구현했다.
`prepare`는 원래 gateway와 제품의 두 설치 원장·bundle을 대조하는 **실제 GET 전용 조회 어댑터**다.
기존 로컬 복구 코어의 계획 생성에 연결하며 자원 생성·pause·CAS·Secret 활성화·exec·DB 접속은 하지 않는다.
`verify-plan`은 파일 SHA와 코어의 재구성 계약을 검사하는 오프라인 검증이며 현재 권한이 아니다.
실제 변경 어댑터·소비자 종료 확인·후속 세대 계보·새 설정 활성화까지 구현했다고 보고하지 않는다.

## 원래 이력과 현재 신원의 연결

원래 두 `install-history.sqlite`의 명시된 파일 SHA와 header를 고정하고 기존 private history의
읽기 전용 모드·불변 schema·hash chain·단일 Session을 검증한다.
원래 lock을 shared/nonblocking으로 보유하며 원장 작성 중에는 준비를 거절한다.
원래 원장을 초기화·수정하거나 새 이력으로 재기준화하지 않는다.
원장·lock·디렉터리의 inode/권한과 원장 SHA를 경계마다 다시 확인한다.

기존 `gateway.owned`, `Remote.guard`, `install.load_bundle`, 복구 `build`를 재사용한다.
원래 Created의 UID/body SHA 및 원래 gateway 입력 Secret·TLS·설정 소스가 유지돼야 한다.
현재 node는 같은 UID이고 Ready여야 하며 boot만 현재 값으로 갱신한다.
현재 DB/OIDC Pod는 원래 제품 Created 컨트롤러 UID/body에서 이어져야 한다.
DB는 StatefulSet→Pod·원래 Bound PVC, OIDC는 Deployment→ReplicaSet→Pod를 확인한다.
DB에는 기존 정확한 admission template 검사, OIDC에는 기존 기대 template 대조를 적용한다.
peer namespace·selector·Ready·UID/주소·삭제 여부와 원래 서비스/DNS/TLS 신뢰 설정을 유지한다.
이 대조는 TLS CA/설정 보존이며 **실제 TLS handshake 성공 증거가 아니다**.

종료 예정 gateway Pod 두 개도 같은 Deployment→ReplicaSet 소유 관계와 template로 식별한다.
종료 예정 Pod의 재시작은 새 Pod 기동 권한으로 사용하지 않는다.
기존 코어의 새 Pod binding에는 여전히 restart0·owner/image/template 검사가 필요하다.
두 번의 현재 조회가 달라지면 준비를 거절하며 원래 실행 namespace가 없어져도 거절한다.
이 계획은 원래 최초 설치 기준이며 완료 CAS/후속 세대 parent 연결은 아직 별도 작업이다.

## 비공개 파일과 중단·경쟁

기존 owner0700 `/tmp` staging과 writer lock을 재사용한다.
`recovery-plan.json`, `preparation.json`은 owner0600이며 fsync·exclusive 생성한다.
원래 디렉터리 FD에 상대적으로 읽고 써서 경로 교체로 비밀 입력이 다른 디렉터리에 기록되지 않게 한다.
쓰기 FD와 현재 경로 inode를 직접 대조하고 출력 크기도 기존 private read 한도 안으로 제한한다.
같은 파일의 정확한 replay만 인정하며 기존 내용·symlink·권한이 달라지면 덮어쓰지 않는다.
계획 파일 기록 후 중단된 경우에도 같은 선언/현재 조회가 그대로일 때만 나머지 proof를 쓸 수 있다.
중단된 원래 디렉터리와 파일을 보존하며 임시 경로 삭제 뒤 같은 이름을 새로 만들어 채택하지 않는다.
실제 효과를 붙이기 전에는 별도의 삭제되지 않는 보존본과 원래 이력 연결도 필요하다.

## CLI

아래는 입력 계약 예시다. 실제 비밀 값이나 자격을 명령 인자에 넣지 않는다.
파일 SHA는 원래 수용 기록의 값을 사용하며 임의 현재 파일을 새 기준으로 채택하지 않는다.

```bash
python -m scripts.prepare_pilot_gateway_recovery prepare \
  --bundle /private/gateway-bundle --bundle-sha256 ORIGINAL_BUNDLE_SHA \
  --history /private/gateway-history --history-sha256 ORIGINAL_HISTORY_SHA \
  --target /private/target.json --target-sha256 ORIGINAL_TARGET_SHA \
  --product-bundle /private/product-bundle --product-bundle-sha256 ORIGINAL_PRODUCT_SHA \
  --product-history /private/product-history --product-history-sha256 ORIGINAL_PRODUCT_HISTORY_SHA \
  --kubeconfig /private/kubeconfig --expected-subject EXPECTED_SUBJECT \
  --directory /tmp/PRIVATE_EXISTING_0700_DIRECTORY --generation EXPLICIT_UUID
python -m scripts.prepare_pilot_gateway_recovery verify-plan \
  --plan /tmp/PRIVATE_EXISTING_0700_DIRECTORY/recovery-plan.json \
  --plan-file-sha256 EXACT_PLAN_FILE_SHA
```

실패 출력은 일반 오류이며 입력 원문·자격을 출력하지 않는다.
이 CLI에는 `execute`/`activate` 명령이 없으며 준비 proof를 권한 승인이나 종료 장벽으로 취급하지 않는다.

## 이번 실제 조회

2026-11-01 **07:10:45 UTC**에 현재 인증 주체 `user-25cp2`와 원래 실행 namespace
`gpu-platform-p-13be347a-c8829f0a56fe`의 GET exit0/부재를 확인했다.
최종 공개 CLI와 조회 함수는 `GatewayRecoveryPreservedNamespaceChanged`로 계획 발행 전에 거절했다.
마지막 수용 기록의 scope 만료는 **06:52:24.897611 UTC**다.
이는 정상 만료 수명주기와 부합하지만 이번에는 DB scope 상태나 삭제 원인을 조회하지 않았으므로
현재 DB 상태를 Expired/Deleted로 단정하거나 namespace 삭제 원인을 확정하지 않는다.
더 높은 kubeconfig가 필요하다는 증거가 아니다. GPU 반환·fence·Unknown 해제 증거도 아니다.

첫 실제 CLI는 기존 guard가 부재 객체를 색인해 TypeError로 종료했다.
위치만 비밀 없이 진단한 뒤 부재를 명시적으로 검사하도록 준비 경로를 보완했다.
최종 CLI는 일반 ValueError로 정상 거절하며 원래 두 원장 SHA는 모두 유지됐다.
이번 모든 실제 조회에서 자원 쓰기·Secret GET·exec·DB 접속·새 계획 발행은 0이다.
같은 gateway의 실제 복구나 새 설정 활성화 성공을 주장하지 않는다.

## 실제 시험과 보존

고정 4,707파일 SHA에서 관련 **6전체파일 257수집/257실행/257통과**다.
신규 준비 시험44·JUnit 중복/실패/오류/skip0·원래 실행 exit0·새 `/tmp` PostgreSQL 잔여 PID0이다.
준비/오프라인 검증·원장 shared lock·hash/header/inode/권한·peer/retired 소유 관계·namespace/PVC/현재 권한 부재·
조회 중 교체·부분 기록/정확 replay·디렉터리 FD 교체·출력 한도·기존 파일 변조·쓰기/exec 거절을 포함한다.
양성 Kubernetes graph와 종료 관련 장벽은 TEST이며 실제 클러스터 수용으로 해석하지 않는다.
Ruff check/format2파일·mypy1파일(import 추적 제외)·diff 검사를 통과했다.

초기 잘못된 시험 목록의 수집0/exit4와 첫195실행의193통과/2실패는 보존·최종에 미가산이다.
DB 전용 admission 검사 적용 위치와 DB fixture를 보정했다.
출력 FD 추가 보강 전의255통과도 별도 중간 이력이며 최종257에 더하지 않는다.
전체33,847은 이전6ead 소스의 전수 이력이다. 이번 소스의 전체 수집/전수 실행은 하지 않았다.

제품933/3ab·SQL001..066·uv.lock·원본11/동결45·보존35DB와 기존 회계 경로를 유지했다.
직전 복구 코어 audit19참조도 원래 SHA로 검증했다.
이번 비공개 `operating-gateway-recovery-preparation-20261101/audit.json`은 **26참조**,
SHA `9a65b4f403c7e33d03b716b6e04580b2812033baa7e10e6fe6612f50787f22c3`다.

## 다음 필수 구현·시험

1. **P1-O3/R2**의 원래 scope 현재 DB/owner 수명주기·승인·만료·예산을 정상 경로로 확인한다.
   실행영역 부재를 권한 부족으로 되돌리지 말고 같은 프로젝트의 합법적인 scope 전환과 gateway 실행영역 연결 계약을 구현·시험한다.
   임의 TTL 연장·namespace 수동 복제·새 프로젝트/SQL/Unknown 해제 우회는 하지 않는다.
2. 원래 CREATE/완료 CAS/후속 세대 계보·새 spec의 catalog current를 연결하고 실제 변경 어댑터를 구현한다.
   실제 runtime/DB 소비자 종료 양성·별도 비공개 이력 보존·create-only 새 설정/활성화·부분 적용/유실/replay를 검증한다.
   현재 준비의 양성 TEST나 원래 실행영역 부재를 이 장벽으로 대체하지 않는다.
3. 단일 소비자 전환 후 실제 source/NRI/raw/archive/headACK/current/유실·재전송·재시작/GPU/LWS/TLS·
   독립 심사·기존 중앙 비영 원자 정산/다중노드 → 같은 설치의 P2 공식 여정 → P3 장애/복구/runbook/고정RC전수를 마친다.
   완료된 RBAC 설치/철회·image/native 준비를 반복하거나 선택 기능을 추가하지 않는다. 첫 배포판 미완료다.
