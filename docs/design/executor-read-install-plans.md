# 새 실행 구역의 필수 조회 권한 계획 두 묶음

2026-11-08 · 기반 `e3784d9d` · [현재 상태](status.md) ·
[실제 누락 원인](current-executor-native-reads.md) ·
[검증](../evidence/executor-read-install-plans-2026-11-08.json).

## 기존 경로와 범위

새 scope의 `agent-execution`은 이전 scope나 관리자 권한을 상속하지 않는다.
실제 기동 전 실패에서 확인한 기존 member v3·infrastructure v4 조회 계획을 공식 renderer의
`--member-graph-only --executor-read-bundle`로 한 번에 생성한다. 개인 조립 adapter는 필요 없다.
한 입력 snapshot의 cluster/namespace/ServiceAccount UID로 두 child를 만들며 기존 정책·이름·본문 형식을 바꾸지 않는다.

출력은 `members/`와 `infrastructure/` 각각 기존 receipt/manifest/bindings 세 파일과
마지막 `executor-read-plans.json`이다. 각4개, 합계8개 Role/Binding이며 새 RBAC 종류는 없다.
RuntimeClass·infrastructure namespace/Pod/DaemonSet는 이름 한정 GET,
StatefulSet은 **자기 실행 namespace 안의 GET**이다. list/watch·Secret·exec·실행/변경 권한은 추가하지 않는다.
이 metadata 렌더 결과는 현재 권한·원래 실행/반환·회계 권한이 아니다. 실제 apply는 하지 않는다.

## 보존과 실패

기존 `runtime_evidence_directory.create_directory`를 재사용해 `/tmp` 전용 제한을 없앴다.
운영자가 선택한 절대·비심볼릭 경로의 소유자0700 부모 아래 새0700 디렉터리만 허용한다.
직접 `/tmp`의 sticky1777 부모도 기존 helper 정책으로 허용하지만 장기 보존/백업은 별도로 책임진다.
공개 부모·상대/`..`·symlink·기존/부분 경로는 거절하며 기존 디렉터리의 chmod/repair/adoption은 하지 않는다.
각 파일0600/배타 생성·fsync, child/root directory fsync와 원래 root pin 재검사를 사용한다.

두 번째 계획 생성이나 marker 쓰기/fsync가 실패하면 이미 작성한 파일을 보존하고 같은 출력 경로 재시도를 거절한다.
**marker 파일의 존재만으로 성공을 추정하지 않는다.** 마지막 fsync 실패 뒤에도 파일이 남을 수 있다.
렌더 명령의 성공 결과와 기대 hash를 보존하고 각 child는 기존 설치자의 canonical 재구성을 통과해야 한다.
한 묶음을 이미 설치한 뒤 다른 묶음이 실패해도 자동 rollback/delete하지 않는다. 설치 원래 UID/원장을 보존한다.

## 다른 운영자의 공식 실행 순서

아래 변수는 운영자가 확인한 현재 metadata와 **비공개 파일 경로**다. 비밀 값은 출력하지 않는다.
`gp_render_root`는 아직 없는 새 출력, 그 부모와 `gp_history_root`는 운영자가 준비한 소유자0700 보존 경로다.
`gp_scope_ns/gp_scope_uid/gp_executor_uid/gp_queue`는 같은 현재 Ready scope/원래 owner 계획의 값이며,
나머지는 현재 cluster·scoped RuntimeClass·infrastructure namespace·해당 노드 Pod/DaemonSet의 정확한 신원이다.
아래는 두 노드당 plugin/metrics Pod 각1개·공유 DaemonSet2개의 예다. 실제 현재 이름=UID 값으로 설정한다.

```bash
set -euo pipefail
python -m scripts.render_release_pilot_route_rbac \
  --member-graph-only --executor-read-bundle \
  --output-directory "$gp_render_root" --cluster-uid "$gp_cluster_uid" \
  --product-namespace "$gp_scope_ns" --product-namespace-uid "$gp_scope_uid" \
  --execution-namespace "$gp_scope_ns" --execution-namespace-uid "$gp_scope_uid" \
  --route-service-account agent-execution --route-service-account-uid "$gp_executor_uid" \
  --queue "$gp_queue" --runtime-class "$gp_runtime_name_uid" \
  --infrastructure-namespace "$gp_infra_namespace_name_uid" \
  --infrastructure-pod "$gp_node1_plugin_name_uid" \
  --infrastructure-pod "$gp_node1_metrics_name_uid" \
  --infrastructure-pod "$gp_node2_plugin_name_uid" \
  --infrastructure-pod "$gp_node2_metrics_name_uid" \
  --infrastructure-daemonset "$gp_plugin_daemonset_name_uid" \
  --infrastructure-daemonset "$gp_metrics_daemonset_name_uid"
```

RuntimeClass/namespace pin은 `NAME=UID`, Pod/DaemonSet pin은 `NAMESPACE/NAME=UID`다.
출력 hash·두 계획·기존 owner 자료를 보존한 뒤 설치 영향8개를 검토한다. 렌더 성공은 설치 승인/현재성 증명이 아니다.
**최초 설치에만** 아래 순서를 사용한다. 기존 관리 kubeconfig와 process별 올바른 DB 역할의 파일 경로를 사용한다.
명령은 같은 승인/TTL/owner·namespace/SA/의존 UID를 현재 재검사하고 기존 원장/UID에 기록한다.

```bash
set -euo pipefail
for gp_part in members infrastructure; do
  python -m scripts.serving_catalog_scope_access prepare \
    --owner-directory "$gp_owner_directory" \
    --route-directory "$gp_render_root/$gp_part" \
    --directory "$gp_history_root/$gp_part" \
    --kubeconfig "$gp_kubeconfig_file" --database-url-file "$gp_database_url_file"
  python -m scripts.serving_catalog_scope_access execute \
    --directory "$gp_history_root/$gp_part" \
    --kubeconfig "$gp_kubeconfig_file" --database-url-file "$gp_database_url_file"
  python -m scripts.serving_catalog_scope_access verify \
    --directory "$gp_history_root/$gp_part"
done
```

중단/응답 유실 후 최초 블록 전체를 반복하지 않는다. 원래 설치 history별 `execute`/`verify`를 사용한다.
이미 확인한 CREATE는 반복하지 않으며 미확정 CREATE의 원래 객체가 없으면 임의 재발행하지 않는다.
양 계획의 설치 확인 뒤에도 원래 native access의 현재 허용/거부·정확 GET 검사를 유지한다.
역사 verify는 현재 권한을 보증하지 않는다. scope 만료/교체의 정리는 각 원래 history에 기존 `revoke`를 사용한다.
namespace 삭제만으로 cluster binding이 철회됐다고 추정하지 않는다. 기존 UID 조건·current 재검사를 완화하지 않는다.

## 수용 수준과 남은 작업

관련10전체파일 **250수집/250실행/250통과**·신규23부분집합·실패/오류/skip/중복0·경고2다.
pytest404.54초/runner405.98초, 집중23은 합산하지 않는다. 직전469와도 더하지 않으며 전체 저장소 회귀는 아직이다.
초기 신규23은22통과/1실패로 기존 자기 namespace StatefulSet GET에도 resourceNames를 요구한 TEST 단언 오류였다.
기존 정책을 바꾸지 않고 단언을 바로잡았다. 새 `/tmp` PG 두 실행 모두 종료·제거·보존35DB 비기동·Ruff/format2/mypy1을 확인했다.
SQL68/lock·원본11·동결45·내구92·이전 audit173/57/28을 보존했다.
이번 비공개 audit34참조 SHA는 `c00121ab7f821b47205dcb3dc1200522cec3479bcc9364b8f2ada457e3c5395c`다.

실제 영향 계획의 metadata-only 조회에서 기존 인증 주체/cluster UID와 두 node UID/boot·Ready를 확인했다.
Pod metadata132행 중 workstation1 54개·Spark43개다. Spark에는 Rancher2개(Running/Ready·각restart1)와
Longhorn14개가 있고, 현재 `gpu-platform-pilot-release-v0829-r2`의 API/worker2/OIDC/DB5개는 workstation1에 Running/Ready다.
Longhorn Pod 개수는 volume 건강·복제본 충분성 증명이 아니다. Rancher 이동·노드/RKE2 전체 재시작을 요청하거나 실행하지 않았다.
실제 다음 GPU 없는 실험은 원래 SSH 제어와 정확한 kubelet 수명만 대상으로 한 영향/원복 확인이 필요하다.
관리 실행 접근 확인 전 root/sudo 경로를 재시도하거나 기존 거절을 다른 helper로 우회하지 않는다.
CLI6회 중5회 exit0·초기 Pod JSONPath 출력 형식 오류1회는 실패 suffix의 형식만 고쳐 조회했다.
이는 HTTP 요청 총수가 아니다. Secret/exec·host·RBAC/서비스·DB 변경·GPU 호출은0이다.

이번은 로컬 렌더/파일·합성 Kubernetes owner lifecycle·새 `/tmp` PostgreSQL 시험이다.
실제8객체 설치를 반복하거나 새 scope/tenant·원격 권한·host/DB 변경·GPU를 실행하지 않았다.
P2의 이 필수 조립 절차만 공식화한 것이며 같은 설치 전체 P2 수용이나 첫 배포판 완료가 아니다.
실제 다음은 관리 실행 수단 확인→GPU 없는 원래 SSH/kubelet 재시작 수명 수용이며 접근 거절을 우회하지 않는다.
이어 정상 같은-ID GPU/독립 raw·headACK/종료·차단/비영 정산·지원 P1→같은 설치 P2→비영 복원·RC/전체 회귀 P3다.
