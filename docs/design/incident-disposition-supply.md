# 사고 처리 코드의 실제 중앙 공급과 복원 검증

2026-11-04 · 제품 `217f799b` / schema068.
[최종 사고 계약](incident-disposition.md) · [검증](../evidence/incident-disposition-supply-2026-11-04.json).

최종 사고 처리 API/client/CLI를 기존 pilot에 공급했다. 같은 설치의 실제 DB를 새 `/tmp` PostgreSQL에
격리 복원해 업그레이드·재시작을 검증한 뒤, 원래 DB에도 공식 migrate CLI로 067→068을 적용했다.
사고 심사나 회계 해제는 아직 수행하지 않았다. 별도 플랫폼 관리자 신원이 필요하며,
이는 Rancher·Linux 계정이나 더 높은 kubeconfig 요청이 아니다.

## 실제 배포와 현재성 조회

고정 제품972파일·7wheel·의존31개를 offline 빌드했다. 이미지 설정 ID는
`sha256:c95a56ad9f4688dca587a32fec7fb2c411471261f444311b979c0a7af1c35855`이며,
기존 base/14 layer prefix·143 image tag·빌드 도구161개 SHA를 유지했다.
기존 승인 TLS 전달과 containerd import 뒤 CPU smoke를 수행하고 자기 임시5객체를 UID 조건으로 정리했다.

원래 Secret과 Deployment4개의 UID를 유지했다. 중앙3개를 정지하고 runtime DB session0과 백업 시점의
동일 상태를 대조한 후, 같은 Secret의 release/schema 설정만 CAS로 변경했다. 원래 migrate 템플릿의
일반 Pod 한 개에서 공식 CLI를 실행하고 그 UID만 정리했다. 중앙3개는 새 이미지로 Ready이며
사용자 worker는 기존0을 유지한다. 비 release 자격·source·node boot·GPU·Unknown 보류는 변경하지 않았다.

기존 운영자 자격의 신원·principal·사고·driver 조회가 성공했다. 새 최종 조건 조회의 최초503은
API catalog 계정의 고정 namespace/node GET403에서 비롯됐다. SelfSubjectReview로 같은
`gpu-platform-route` ServiceAccount의 이름과 UID를 대조하고 아래 최소 GET 권한만 추가했다.
그 뒤 API 자체 자격의 GET4개는200이고 공식 `serving incident-resolution` 조회도 성공했다.
현재 source/driver 조건과 원래 실행의 영구 재실행 차단을 확인했지만 최종 승인으로 취급하지 않는다.

## 최소 신원 조회 권한의 설치 계약

[전용 renderer](../../scripts/render_incident_identity_reads.py)는 고정 incident/cluster·제품 namespace·
catalog ServiceAccount·원래 실행 namespace·node의 이름/UID로 ClusterRole/Binding2개를 생성한다.

- core `namespaces`: `kube-system`과 원래 실행 namespace 이름에만 `get`.
- core `nodes`: 원래 실행 node 이름에만 `get`.
- Binding 대상은 지정 제품 namespace의 같은 ServiceAccount 한 개뿐이다.

Secret·Pod 실행·장치·node 수정·RBAC 수정 권한은 포함하지 않는다. UID 변경은 다른 역할 이름을 만들며
기존 binding을 채택하지 않는다. 다만 **Kubernetes RBAC의 resourceNames는 UID를 강제하지 않는다.**
설치자는 현재 cluster/namespace/ServiceAccount/node UID와 원래 증거의 boot를 대조한 뒤 서버 dry-run,
부재 확인, create-only 설치를 수행해야 한다. 현재성 조회에 계속 필요하므로 이번 두 객체는 보존한다.
교체·철회 때에는 기록한 객체 UID를 조건으로 사용한다. 렌더링 자체는 설치나 fence·회계 승인이 아니다.

```bash
python -m scripts.render_incident_identity_reads \
  --spec /private/incident-identity-scope.json \
  --output-directory /tmp/new-incident-identity-render
```

입력은 owner-private JSON이다. 정확한 필드는 `contract`, `incident_id`, `cluster_uid`,
`product_namespace`, `service_account`, `execution_namespace`, `nodes`다.
`contract`는 `gpu-platform-incident-identity-reads/v1`, 신원은 `{name, uid}`이고 UUID는 canonical 문자열이다.
node는 중복 없는1..16개다. 시스템 namespace를 제품/실행 namespace로 지정하거나 wildcard·추가 권한 필드·
중복 UID를 넣을 수 없다. 새 owner0700 `/tmp` 출력에 manifest와 receipt0600을 덮어쓰기 없이 만든다.
필요한 manifest·설치 intent/객체 UID·결과는 영속 운영 기록으로 보존한다.
이번 actual 입력과 적용 기록도 개발 호스트 backup 볼륨의 비공개 증거 디렉터리에 보존했다.

## DB 복원과 시험

원래 DB를 verify-full TLS/read-only·일관 MVCC snapshot으로 백업했다. 덤프1,449,268바이트와 snapshot을
backup 볼륨에 보존했으며, 새 `/tmp` fixture에서만 격리 복원·분리 역할5개·공식 migrate·멱등 재실행·
재시작을 검증했다. 원래 DB의 실제 업그레이드 전후에도 역사 객체150개와 원장/Credit 상태가 같다.
복원 fixture는 정지 상태다. 이는 운영 복원 활성화나 P3의 최종 RPO/RTO 수용은 아니다.

복원 시험 중 PostgreSQL이 `pg_internal.init.<pid>`를 열거 뒤 삭제하는 경쟁을 확인했다.
[용량 집계](../../scripts/isolated_restore_drill.py)는 그 파일의 `FileNotFoundError`만 허용하고,
남은 파일 크기·용량 초과 판정·permission/I/O 오류 거절은 유지한다.
해당 운영 도구 수정은 고정 제품 wheel에 대한 변경과 구분한다.

설치 제품 관련11전체파일189개와 소스 도구 관련6전체파일95개가 각각 실행·통과했다.
공유23 ID를 제외하면 **15전체파일의 고유261개 통과**, 최종 실패/오류/skip0이다.
신규21개는 파일 경쟁4개와 최소 RBAC renderer17개다. 예비 실패·중단·수정 전 통과는 가산하지 않았다.
전체 **35,591개는 수집만/전수 실행0**이며 직전35,570 ID를 보존했다. TEST의 GPU/cluster 대체와
이번 실제 중앙·DB/metadata 조회를 구분한다. SQL001..068·uv.lock·원본11/동결45/원래92·보존35DB를 유지했다.

## 미완료 조건과 다음 개발 시험

실제 관리자·역할·OIDC 결속 변경은0이고 현재 사고의 독립 심사자는 아직 연결하지 않았다.
기여자와 다른 정식 플랫폼 관리자가 현재 조건을 확인하고 공식 최종 사고 결정을 수행해야 한다.
TEST 계정이나 이름만 다른 자동 생성 계정으로 독립 심사를 대신하지 않는다.
원래 예약 GPU2·Unknown hold180·slot0·과거 사용량 불확실성을 유지하며 정상 정산이나 물리 반환 성공을 주장하지 않는다.

다음은 **실제 독립 관리자 연결·원래 사고의 공식 원자 종결 → 같은 GPU의 정상 실행/비영 정산 →
지원 다중노드 P1 → 같은 설치 P2 → 장애·복원/P3와 고정 RC 전수 회귀**다.
완료한 중앙 공급·node 설치·source 회전·Before/reboot/reset/driver 진단을 반복 gate로 삼지 않는다.
이번 공급 증분은 progress였다. 후속 [연속3회 차단 감사](../evidence/incident-reviewer-blocked-2026-11-04.json)에서
별도 정식 플랫폼 관리자 신원이 여전히 없어 목표를 입력 대기(blocked)로 전환했다. 전체 완료 범위는 그대로다.
이후 11월5일 사용자의 개발 계정 생성 승인으로 [계정1개 등록](principal-registration.md)을 진행했다.
기존 issuer의 새 subject 서명·결속 요청은 자동 검토가 실행 전에 거절해 신규 계정은 아직 비관리자·미결속이다.
