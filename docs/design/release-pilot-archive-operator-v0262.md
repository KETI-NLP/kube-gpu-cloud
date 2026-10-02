# v0.262 영속 archive 설치와 공식 운영자

2026-10-02 KST, 기준 `392d76f`, DB schema062다. 승인된 동일 제품 namespace에 전용 Longhorn1GiB PVC를 실제
생성하고 기존 Secret의 archive 설정과 API-only mount를 CAS로 설치했다. 기존 준비 함수를 공식 운영자의
inspect/dry-run/install/verify-runtime에 연결했다. 제품 package 소스·image는 v0.259 그대로다. 이번 증분은 실제
저장소 연결·재개 수용이며 원문 ArchiveVerified·witness·같은 store 재시작·GPU 정산 또는 첫 배포판 수용은 아니다.

[현재 상태](status.md) · [증거](../evidence/release-pilot-archive-operator-v0262-2026-10-02.json) ·
[기존 저장소 계약](release-pilot-archive-storage-v0248.md) · [수정계획](release-simplification-revision-plan.md).

## 실제 승인 범위와 결과

사용자가 전용 archive1GiB와 기존 Secret/API-only 변경을 명시 승인했다. current subject·cluster/제품 namespace/
node UID·boot·17권한·class·기존 DB PVC/제품 Ready를 재확인했다. 완전한 목록에서 PVC 부재를 확인하고 기존 공식
renderer의 exact 요청·내구 intent·server dry-run 뒤 한 번 생성했다. 생성 응답의 known UID로 Bound와 PV/claimRef·
CSI 연결을 확인했다. 알 수 없는 결과의 임의 재생성·입양·PVC 삭제는 없으며 PVC는 계속 보존한다.

PVC UID `0ddfd434-f828-4dc3-b3f1-81c31d698e2f`, PV UID `0e74d692-3ca0-473f-bfed-9aad04d4f310`,
store ID `0e49896a-92e8-48c3-a915-44f2dc30bc48`다. 기존 Longhorn class UID와 Delete reclaim 정책은 유지했다.
1GiB는 논리 PVC 요청이다. 기존 class의 ext4·replica 요청3·dataLocality disabled를 유지했으며 실제 replica 수·
건강·물리 용량·HA·off-host custody는 수용하지 않았다. 기존 CSI의 provisioning/attach/mount는 승인된 저장소
영향이다. 아래 host 변경 없음은 새 observer·runtime 설정·권한 변경 없음이며 노드 저장소 영향0이라는 뜻이 아니다.
DB의 기존5GiB Pod/PVC·credentials, worker3개 전체 spec/Pod UID·image, OIDC·RBAC·host·GPU·source/key/보호 outbox는
변경하지 않았다. archive PVC는 임시 객체 정리에 넣지 않는다.

공식 고정 plan SHA는 `4dbdb9add45630f2bef17e2631b321cfa0dff7c5a0e8535d92f3d1c6dc34db6a`다. Secret config
외의 비밀·release/DB/OIDC 값을 보존하고 Secret→API의 UID/RV/전체 body CAS를 적용했다. 최초 명령은 적용 후 native
body 검사에서 실패했다. 독립 current 조회에서 두 CAS가 이미 적용됐고 API는 writable mount의 `readOnly=false`
생략 한 필드 외에는 plan과 같았다. 이 native 응답을 재현한2개 시험은 보정 전 실패했다. 같은 plan/intent를 보존해
보정 후 재개·추가 patch0·4개 Ready/restart0·현재 Pod/RS template·image를 수용했다. API Pod UID는
`e03db97a-e907-42a1-81fe-3c66007969f6`다. 재개와 verify를 동시에 실행한 최초 verify는 writer lock으로 거절됐으며
재개 프로세스의 실제 종료 뒤 단일 verify를 실행했다. 승인 범위나 보존 조건을 완화하지 않았다.

11:07:06 UTC 기존 non-root API container의 bounded read-only exec에서 root UID10001/mode02700·marker UID10001/
mode0600·같은 store ID·object0을 확인했다. root의 setgid는 fsGroup 상속이며 group/other 접근 권한0이다. 초기 진단의
exact0700 assert가 이를 거절했지만 chmod 없이 기존 adapter의 owner-private 조건으로 대조했다. 같은 native DB
TLS/password·READ ONLY 조회는 schema62·예약/hold Released4/Unknown1·usage/ledger0이다. DB 전수 row 불변 또는
원문 재시작 내구성으로 확대하지 않는다. 진단 실패 후 pin 파일 없이 시작한 tunnel은 listener 생성 전 거절됐다.

11:10:27 UTC 새 API CA/원래 Host·SNI의 source HTTPS에서 protocol enabled=true, 동일 registration digest·head16/hash·
Gap, Hot16/hot_present=true·ArchiveVerified0을 확인했다. execution/accounting 권한은 false다. operator 사본 ACK16·
node 원본 ACK0의 선행 결과를 새 node ACK 측정으로 표시하지 않는다. source read는 유효하지만 운영자 OIDC token은
1시간 TTL이다. 기존 공식 공개 JWKS 회전과 새 bounded token 발급의 추가 승인을 요청했으며 이번 회전/intent/verify
쓰기0이다. 최초 source 진단의 registration 파일 wrapper 혼동은 읽기 요청 전에 거절됐고 원래 등록 요청을 재사용했다.

## 공식 운영 절차와 재개 경계

`scripts.run_release_pilot_archive_operator`의 prepare는 private target/Secret/Deployment4개/PVC/StorageClass/PV
snapshot을 기존 prepare 함수로 검증한다. Deployment 파일은 `{"deployments":[...]}` 형식이다. Bound PVC known UID와
claimRef·CSI·class/full spec을 고정하지만 snapshot/plan 자체는 현재 권한이나 owner·backup custody 수용이 아니다.

```bash
PYTHONPATH=. .venv/bin/python -m scripts.run_release_pilot_archive_operator prepare \
  --directory /tmp/new-private-archive-operator --store-id reviewed-store-uuid \
  --target-file /absolute/private/target.json --secret-file /absolute/private/secret.json \
  --deployments-file /absolute/private/deployments.json --pvc-file /absolute/private/pvc.json \
  --storage-class-file /absolute/private/storage-class.json --pv-file /absolute/private/pv.json
PYTHONPATH=. .venv/bin/python -m scripts.run_release_pilot_archive_operator inspect \
  --directory /tmp/new-private-archive-operator --expected-plan-sha256 reviewed-plan-sha256 \
  --kubeconfig /absolute/private/kubeconfig
```

같은 고정 입력으로 dry-run→install→verify-runtime을 수행한다.
각 effect 전후 current subject·권한·target·storage·worker spec을 재검사한다. owner-private plan/FD·nonblocking flock·
불변 intent·fsync를 사용하며 original/desired 외의 body는 거절한다. 응답 유실은 Unknown이고 같은 plan에서 exact
desired와 기존 intent를 확인한 단계만 skip한다. intent 없는 외부 desired는 입양하지 않는다. 같은 image/Ready여도
old Pod의 mount나 RS template이 다르면 거절하며 CNI metadata가 필수 archive marker를 대체하도록 허용하지 않는다.

정규화는 product의 exact archive mount에서 boolean false 기본값 생략만 허용한다. true/null/숫자0/문자열/subPath·
다른 mount 옵션·foreign body는 거절한다. Secret data는 정규화 없이 encoded bytes를 비교한다. PVC 생성·삭제·복원·
자동 retry·DB SQL 쓰기·새 회계기·host observer는 이 운영자의 기능이 아니다.

## 시험과 다음 필수 작업

신규46건이다. 최종8파일 수집/실행/통과178/178/178·157.57초·exit0·실패/오류/건너뜀0·경고2, 전체5,752는1.64초
수집만이다. 합성 Kubernetes의 CAS 경쟁·부분 적용/철회·응답 유실·writer 잠금·fsync 실패·실제 child exit77 뒤 같은
private plan/intent 재개·stale Pod/RS·PVC/PV/class drift·native default 생략을 검증한다. 중앙 archive/outbox DB 시험은
새 `/tmp` PostgreSQL fixture만 사용했으며 실제 pilot 결과를 pytest 합계에 넣지 않는다.

초기 PYTHONPATH 누락은 수집 오류1/실행0, fixture release marker/JSON 불일치는29통과/7실패, child 시험 Path 누락은
36통과/1실패였다. 최종 코드 검토에서 Ready→template 재조회 사이 Pod owner UID 변경을1실패로 재현한 뒤
owner/RS의 연결·non-deleting 상태를 다시 대조하도록 보정하고 최신 actual runtime도 재검증했다.
native default 보정 전2실패와 선행36/66/72/113/169/177통과는 최종178에 합산하지 않는다.

다음은 승인된 current operator 인증→같은 실제 raw16의 중앙 intent/verify→source bundle readback/내구 witness→
같은 PVC/API 재시작 뒤 동일 marker/object bytes/receipt 검증이다. purge·node 보호 원문 삭제는 없다. 이후 실제
node-side ACK/재개·전체 user LWS source/session/rank/Pod UID·철회/currentness, O3 독립 allocation/fence·동일 실행의
비영 중앙 정산·지원 GPU, 같은 설치 P2·P3/고정 RC 전수 회귀다. 완료한 설치나 회전/rollout을 반복하지 않는다.
