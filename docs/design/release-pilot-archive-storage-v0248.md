# v0.248 영속 관측 archive 설치 준비와 실패 검증

2026-10-02 KST, 기준 commit `705c2fa`, DB schema062다. P1-O2의 다음 필수 조건인 영속 archive를 기존 filesystem
store와 중앙 intent/verify/receipt 경로에 연결할 설치 계약을 구현했다. 새로운 회계기·권한 출처·archive protocol은
만들지 않았다. 실제 pilot에서는 현재 대상·권한과 신규 PVC의 server dry-run만 확인했다. PVC 생성·Secret/API 변경·
실제 archive 수신과 재시작 readback은 승인 대기이며, 로컬 성공을 실제 수용으로 승격하지 않는다.

[현재 상태](status.md) · [증거](../evidence/release-pilot-archive-storage-v0248-2026-10-02.json) ·
[선행 중앙 ACK](release-observation-central-relay-v0247.md) · [기존 archive 계약](observation-archive-contract.md).
실제 제품4개 image는 v0.244, capture image는 v0.245다. 새 source의 config/store 보정을 포함한 wheel과 실제 image를
구분한다. 이번 증분은 새 runtime image build/import/rollout을 수행하지 않았다.

## 단일 API와 전용 PVC 계약

현재 실제 API는 workstation1·UID/GID/fsGroup10001·replicas1·Recreate다. 기존 DB의 `postgres-data` Longhorn5GiB
PVC를 공유하지 않는다. archive는 별도 `observation-archive` Longhorn1GiB·ReadWriteOnce·Filesystem을 요청하며,
API product container만 쓰기 mount를 갖는다. worker3개·init/route sidecar에는 이 mount를 주지 않는다.
hostPath·root initContainer·host-level observer·새 RBAC·GPU 요청·DB 소유권 변경은 추가하지 않는다.

mount는 `/var/lib/gpu-platform/observation-archive`, store root는 그 아래 `objects`다. API가 빈 전용 경로에 기존
adapter로 owner-private0700 directory와0600 marker/object를 만든다. 설정 자체는 실제 owner·파일 모드·PVC/PV 신원·
원문 보존 또는 backup 책임을 증명하지 않는다. filesystem 검사와 동일 PVC 재시작/readback을 따로 수행해야 한다.
단일 노드/API의 파일 보존 계약이며 다중 API host·HA·독립 disk 장애·off-host custody/RPO/RTO 수용이 아니다.

기존 bundle renderer에 `--observation-archive-store-id`를 추가했다. 사용할 경우 migrate→bootstrap→check 뒤
`45-observation-archive.json`이 PVC를 준비하고 `50-runtime.json`의 API만 mount한다. UUID가 없으면 기존 legacy
비활성 구성을 유지한다. 첫 배포판 수용에는 활성 archive와 실제 검증이 필요하며 disabled 설치의 check 성공으로
P1-O2를 완료하지 않는다. renderer receipt의 ownership/restart/custody는 계속 false다.

기존 systemd isolated installer의 shared archive ownership 거절은 그대로다. Kubernetes의 UID10001 계약을 OS의
서로 다른 service account로 그대로 대입하거나 거절 guard만 삭제하지 않는다. 선택한 첫 배포 대상에 실제로 필요한
설치 경로를 수용하고 다른 배포 방식의 추가 지원을 필수 기능으로 확대하지 않는다.

## 기존 설치의 exact CAS 요청 준비

`scripts/prepare_release_pilot_archive.py`는 새 PVC 요청과 기존 설치의 private JSON Patch를 생성한다. 적용·삭제·
자동 retry·Unknown 입양은 수행하지 않는다. snapshot이나 출력 descriptor는 현재 권한이나 실제 수용 증거가 아니다.

```bash
.venv/bin/python scripts/prepare_release_pilot_archive.py pvc \
  --namespace reviewed-pilot-namespace --store-id reviewed-canonical-uuid \
  --output-directory /tmp/new-private-archive-pvc

.venv/bin/python scripts/prepare_release_pilot_archive.py install \
  --namespace reviewed-pilot-namespace --store-id reviewed-canonical-uuid \
  --secret-file /absolute/private/current-secret.json \
  --deployment-file /absolute/private/current-api.json \
  --pvc-file /absolute/private/current-bound-pvc.json \
  --secret-uid known-secret-uuid --api-uid known-api-uuid --pvc-uid known-pvc-uuid \
  --expected-image reviewed-current-runtime-image \
  --output-directory /tmp/new-private-archive-install
```

install은 지정한 같은 namespace·UID·non-deleting 객체와 Bound1GiB·Longhorn·store ID·PV name을 확인한다.
PVC clone/dataSource·다른 class/size·replacement는 거절한다. API의 단일 Recreate·UID10001·현재 image·API 명령·
정확한 private Secret 참조와 mount 충돌을 검사한다. Secret의 config.json만 변경하고 다른 credentials와 DB 설정,
이미지·RBAC·네트워크 정책은 보존한다. API에는 전용 volume/mount와 store/PVC UID·config SHA annotation만 추가한다.

요청은 UID·resourceVersion·전체 기존 data/spec의 test 뒤 replace를 수행한다. 가변 snapshot을 요청과 공유하지
않도록 깊게 복사한다. stdout은 descriptor만 출력하고 credentials를 담은 Secret patch는0700/0600 private에 저장한다.
같은 desired snapshot의 재준비는 desired 상태이며, 기존 output directory를 덮어쓰지 않는다.

실제 적용 전후 각 단계에서 현재 owner/권한·cluster/namespace/node UID/boot·StorageClass·PVC/PV UID와 private
요청 SHA를 재검사한다. snapshot만으로 권한을 대신하지 않는다. 생성 응답이 불명이면 같은 이름의 PVC를 재생성하거나
임의 입양하지 않는다. known UID와 정확한 동일 요청의 결과부터 조사한다. CAS409에서는 새 snapshot을 확인하고
승인된 변경분만 다시 준비한다. 적용 완료와 보고 실패를 구분하며 Secret/API patch를 무조건 재실행하지 않는다.
API 재기동은 저장소 장착 뒤 기존 중앙 protocol→intent/verify→source bundle/ACK 순서의 독립 검사로 수용한다.

## store identity 유실과 실패 경계

pilot config는 archive의 exact root/store_id 필드, canonical absolute path·UUID를 검증한다. 상대/상위 경로·전체 `/`·
추가 필드·모호한 UUID를 거절하며 config load는 저장소를 만들거나 mount·소유권을 수용하지 않는다.

기존 store에는 marker가 없는데 원문이나 `.pending` 파일이 있으면 `ArchiveStoreIdentityMissing`으로 격리한다.
동일 UUID라도 marker를 자동 재생성하지 않으며 새 UUID로 기존 원문을 재등록하지 않는다. 복구에는 기존 marker와
object를 포함한 적격 custody 자료가 필요하다. 기존 content-addressed object·fsync·atomic link·중앙 intent/verify/
불변 receipt와 outbox witness를 재사용하고 원문 자동 삭제나 Unknown 해제를 추가하지 않는다.

파일 fsync·link·directory fsync의 합성 ENOSPC/OSError를 주입했다. 실패는 false 성공을 만들지 않고 private pending
파일만 정리한다. directory fsync 실패 뒤 object가 남는 경우에도 reopen/retry가 같은 inode를 보존하고 exact bytes를
재검증해야 성공한다. 이것은 실제 power loss·클러스터 disk-full·운영 backup 복구 증거가 아니다.

## 실제 환경 확인과 남은 작업

현재 owner·cluster/product namespace·node boot를 재확인했다. 실제 Longhorn class UID는
`5c270405-ca87-40d5-ba50-a9c11e683ee8`, reclaim policy는 Delete다. 현재 PVC는 DB5GiB 하나이고 namespace quota는 없다.
새 archive1GiB의 create/get 권한과 server dry-run exit0을 확인했으며 직후 GET에서 archive PVC 부재를 확인했다.
권한 보유·dry-run 성공은 승인·용량 확보·Bound·내구성·backup 수용이 아니다. private receipt의 파일 mtime은
2026-10-02T03:15:55.897725Z이며 이를 API event timestamp로 표시하지 않는다.

별도 PVC와 기존 Secret/API 변경은 신규 storage 영향이므로 사용자에게 구체 범위의 승인을 요청했다. 답변 전에는
생성·patch·restart를 하지 않는다. DB PVC·GPU·host 권한은 제외하고 archive PVC/object는 시험 후 보존한다.
Delete reclaim class이므로 일반 임시 객체 cleanup에 PVC를 넣지 않으며, PVC 삭제를 원문 보존 종료 절차로 사용하지 않는다.

로컬 초기3파일49/49와 준비 도구27/27을 확인했다. 초기 준비 도구21통과/2실패는 CAS body의 shared reference 결함이며
deepcopy로 보정했다. 첫 최종 cohort의165통과/1실패(143.29초)는 새 PostgreSQL의 Unix socket 경로가107바이트 한도를
넘은 환경 실패였다. terminal 종료와 로그를 확인한 뒤 같은 제품 소스를 짧은 새 `/tmp/gp248.dONjlf`에서 재실행했다.
최종9파일 관련166/166(173.95초·exit0·실패/오류/건너뜀0·경고2), 전체5,434 수집만(1.40초), 신규57건이다.
중복 cohort를 합산하지 않으며 이전 전수 결과를 최신으로 표시하지 않는다. 첫 mypy의 모듈 경로 중복은
`--explicit-package-bases`로 분리했고 namespace guard의 typing 오류도 최종 source 전에 보정했다.
Ruff/format831·제품 mypy439/변경 scripts 포함278·OpenAPI/두 proto·요구268/원본11hash/링크3,054개·인계9문서/537링크·
동결45 SHA를 통과했다. SQL001..062/uv.lock은 기준 bytes와 같고 보존35DB를 시작하거나 migrate하지 않았다.
offline wheel7과 source payload512 SHA exact를 검증했다. 새 설치·target image나 실제 custody 수용은 아니다.
다음 필수 작업은 승인 범위 재확인→실제 PVC/UID/PV/owner/mode→Secret/API CAS 설치→기존 실제 원문16의 intent/verify·
archive readback/witness·새 API Pod 재시작 뒤 같은 store/bytes/receipt 재검증이다. 원문 purge는 이번 범위에 없다.

이후 node-side ACK/재전송·전체 user LWS source/session/rank/Pod UID·철회/currentness, O3 독립 allocation/fence와
same-attempt 비영 usage/release·원장·Credit, 실제 지원 GPU·P2 공식 사용자 여정·P3 복구/RC를 이어간다.
첫 배포판은 미완료이며 과거 Unknown 예약·Credit을 새 source나 새 프로젝트로 우회하지 않는다.
