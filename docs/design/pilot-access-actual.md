# 같은 설치의 API-only 접근 공급·중앙 연결·실제 사용자 제한 여정

2026-10-22 / v0.829 후속 / 기준 `9929ebf` / 실제 schema064·image source `f1f40f3`.
[현재 상태](status.md) · [검증](../evidence/pilot-access-actual-2026-10-22.json) · [초기 공급 계약](pilot-access-supply.md) · [직전 실제 DB 전환](pilot-live064-upgrade.md).

후속 [reader 세대 재공급](pilot-reader-generation.md)·[검증](../evidence/pilot-reader-generation-2026-10-22.json)에서 원래 키/부모 Secret/이력을 보존한 token/new epoch 공급·새 Secret/API CAS·중앙 검증/활성화와 API 교체 후 이 기존 Revoked lease의 신규 발급403을 수용했다. 아래는 최초 공급 당시 기록이다. 동일 옛 MAC 재시작 거절·실제 native LWS/client-go/GPU 수용은 여전히 남는다.

## 완료한 것과 미수용한 것

같은 `gpu-platform-pilot-release-v0580`에 **전용 immutable 접근 Secret1개 CREATE·원래 API1개 CAS·공식 native verify**를 실제 적용했다. 동일 plan/history apply 재생은 같은 Secret UID와 event head를 반환했다. 별도21개 RO 명령으로 Ready4·원래 worker3 UID/spec·공유 Secret UID/data·reader5 UID/정확 RBAC·원래 DB Pod/container/restart/PVC 보존을 확인했다. 새 접근 키는 공유 Secret/worker에 넣지 않았다.

실제 TLS API와 공식 `gpuctl`로 원래 operator/user 로그인, issuer/reader 조회·비관리자 거절, issuer 활성화/같은 idempotency-key 재생, 원래 reader의 중앙 verify/activate를 수행했다. 같은 원래 LWS/attempt에 사용자 요청→관리자 승인→소유자 session/단기 자격→중앙 기록 조회→명시 철회와 이후 신규 발급403을 확인했다. 수동 DB 편집·새 tenant/agent/source·대체 실행0이다.

**현재 native 객체 조회는 성공하지 않았다.** 실제 응답은 `503 ProviderUpstreamUnavailable`이며 독립 GET에서 원래 이름 LWS가 없다. 중앙 기록 조회의 `Recorded`/과거 receipt는 `live_observation=false`, 실제 LWS UID chain 증거가 아니다. 그룹의 현재 상태는 `ApiAbsent`, `reservation_released=false`다. 그룹 상태명과 별개의 Unknown 예약/hold는 보존한다. 이를 물리 반환/fence·재실행 허가·GPU 정산 수용으로 해석하지 않는다. 완전한 P2 사용자 여정/첫 배포판은 미완료다.

## 필요한 로컬 구현: 원본 Secret 사본 없는 공식 준비

기존 `prepare --source-secret`는 DB/TLS/bootstrap이 포함된 공유 Secret의 private snapshot을 먼저 저장해야 했다. source 운영 스크립트1파일에 **`prepare-live`**를 추가하고 새 TEST1파일/15사례를 연결했다. 제품 package·SQL·API·image·회계 경로는 바꾸지 않았다. 기존 offline prepare는 호환 유지한다.

명시 target의 형식/UID를 I/O 전에 검사하고 기존 pinned-FD `AccessGuard.current`로 현재 주체/cluster/namespace/node/boot와 GET 권한을 대조한다. 공유 Secret과 원래 Deployment4개는 메모리에서만 읽어 기존 `prepare_plan`으로 검증한다. 이를 두 번 수행해 data/UID/spec·접근 파일/target drift를 거절한 뒤 접근 전용 plan만 새0700/0600 출력에 발행한다. source DB DSN·TLS key·bootstrap 원문 파일은 만들지 않는다. 상태 기록만 바꾼 resourceVersion은 불필요한 drift로 취급하지 않으며 실제 CAS는 기존 적용 시점 현재 RV를 사용한다. 출력은 snapshot isolation/중앙 활성화/물리 증거가 아니다.

```bash
python -m scripts.run_pilot_access_supply prepare-live \
  --target /tmp/private/target.json --kubeconfig /tmp/private/kubeconfig \
  --access-inputs /tmp/private/access-inputs.json --directory /tmp/private/new-plan

python -m scripts.run_pilot_access_supply inspect \
  --plan /tmp/private/new-plan/plan.private.json --expected-sha256 PLAN_SHA256 \
  --access-inputs /tmp/private/access-inputs.json --kubeconfig /tmp/private/kubeconfig
```

같은 pins에서 `apply`, 이후 별도 `verify`를 수행한다. 이 source 운영 CLI는 image에 추가된 console entrypoint라고 표시하지 않는다. 불명 CREATE/CAS는 원래 plan/history부터 읽고 새 출력/이름/issuer로 채택·우회하지 않는다. 이미 공급한 이 설치에 최초 준비/키 생성을 다시 실행하지 않는다.

## 실제 환경·자격·효과

현재 cluster/주체·제품 UID/Ready·schema064·미구성 접근 설정과 전용 Secret 부재를 확인했다. 원래 reader SA/RBAC5개와 namespace·고정 native endpoint/CA를 대조했다. 기존10분 probe token은 제거됐으므로 재사용하지 않았다. 원래 SA에 TokenRequest1회/3600초를 발급했고 **reader ID·epoch·원래 group/LWS/namespace·SA UID는 유지**했다. 최초 cluster 접근 issuer는 별도 CSPRNG32bytes key/new issuer ID·epoch를 준비했다. 이는 allocation/fence 출처나 기존 issuer 회전이 아니다. 원래 pilot OIDC 서명자/두 주체·API CA는 hash 대조 후 재사용했으며 키·token 원문을 출력/커밋하지 않았다.

fresh token의 공식 native probe는 SSR2·SSAR68(각 round 허용5/거절29)·namespace GET4·bounded LIST2를 통과했다. 목록은 StatefulSet0/Pod0이다. 설치를 위한 새 자격 현재성 확인이며 이미 완료한 reader RBAC 공급을 반복 생성하지 않았다. 실제 금지 resource 요청/모든 가능한 권한·LWS root graph 수용은 아니다.

접근 Secret UID는 `18529736-aa54-425c-883f-ec567e4e9906`, 공급 plan hash는 `fe4e7c58746f4087aef84618a8cafc6758959dbef78b1b8213d4b14aad0d0558`, 동일 apply/replay head는 `dd994031e4ac5f977b96b0e4f9ab50545aed69067f3c3fdfeeb14eea9fa5f627`다. 새 API Pod UID `dd3fbc3f-8e0b-43a0-a860-0b3bf86f2278`의 원래 Deployment/ReplicaSet chain·동일 image85c34049·컨테이너/init restart0·Ready를 확인했다. 첫 verify는 상세 코드를 숨긴 exit2였으며, 이후 동일 Pod Running/Ready 관찰·공식 함수 검증과 별도 공식 CLI verify exit0를 얻었다. 최초 실패의 원인을 근거 없이 확정하거나 CREATE/CAS를 다시 보내지 않았다.

issuer는 revision0→1, 동일 key 재생 응답/revision 동일이었다. reader는 `Unavailable→Checking→Verified→Active`를 기존 중앙 transaction/CAS/감사 경로로 연결했다. **reader 검증은300초**, native token은 `2026-10-22T13:33:44+00:00`까지인3600초다. 수용 시점 Active를 영구 활성/장기 자격 회전 수용이라고 표시하지 않는다. 만료 뒤에는 기존 경로가 거절해야 하며 현재 proof 재검증·명시 재활성화가 필요하다. immutable Secret의 token/epoch 교체·장기 운영 재공급은 아직 미수용이다. 무한 bearer나 TLS/현재성 검사 완화로 대신하지 않는다.

## 같은 원래 사용자·lease의 실제 결과와 실패 기록

원래 사용자·tenant/project/group/attempt로 lease `871b592e-27ac-4f36-9f06-e980dd8019c7` 하나만 만들었다. 공식 CLI request/approve/session-provision/objects가 통과했고 소유자 단기 MAC 자격은 메모리에서 발급했다. objects는 원래 LWS receipt의 제한된 **중앙 기록**만 반환했다. 비소유자 자격 발급403·비관리자 issuer/provider 조회403을 확인했다. native snapshot은503으로 닫혔고, 동일 lease를 공식 CLI로 Revoked/revision3으로 철회했다. 별도 fresh 로그인에서 소유자는 `AccessLeaseUnavailable`403·비소유자는 `Forbidden`403·credentials_available=false를 확인했다.

개인 검증 어댑터3회 중단은 보존한다. 첫 오류는 실제 거절 예외의 `status`를 `status_code`로 잘못 읽은 AttributeError였다. 같은 lease에서 이어갔으며 새 요청을 만들지 않았다. 이어 철회 후 Credit 응답 전체의 변동 `as_of` 비교가 실패했고, 사후 읽기에서 그룹 상태를 `Unknown`이라고 예상한 assertion도 실패했다. 실제 `ApiAbsent`/예약 미해제와 금융 상태를 독립 검증했다. 이 오류들은 제품 회계/상태를 수정해서 지우지 않았고 pytest 실패와 합산하지 않는다. 철회 후 옛 MAC token 거절 검사는 별도 성공 receipt로 봉인되지 않아 광범위한 수용으로 주장하지 않는다. 이후 신규 발급403은 직접 확인한 증거다.

기존 SSH/verify-full TLS READ ONLY와 기존 `_table_state/_ledger/_credit` 비교기를 재사용해 **18개 금융/예약/quota 테이블 지문과 원장/Credit/잔액 재계산**이 원래062 백업과 같음을 확인했다. 새 dump·원문 자격 파일 복제·SQL 쓰기0다. 접근 issuer/provider/lease·멱등/감사 자료의 의도한 변경과 회계 보존을 구별한다. 임시 OIDC credential 파일7개는 사용 후 제거했고 직접 소유한 tunnel만 종료했다. 파일 제거를 서버 토큰 철회로 표시하지 않는다. reader token/key·접근 Secret/원래 이력은 필요한 private 자료로 보존한다.

## 최종 관련 시험·정적 검토·보존

9파일 **429수집/429 call/429통과**(신규15·기존414)·1287phase·JUnit101.921초·실패/오류/skip0·경고2·원래 pytest/driver exit0다. source3979 전후 동일·새 `/tmp/g107t.iROMjWIG` fixture pidfile0이다. TEST simulator·LOCAL TLS/새 DB와 위 실제 pilot 증거를 구별한다. 후보15통과는 합산하지 않는다. 첫 전체 관련 명령은 존재하지 않는 시험 파일명 때문에 수집0/exit4였고 별도 출력에서 정확한9파일로 다시 실행했다. 전체 프로젝트 수집/실행0이다.

신규15사례는 현재 두 번 읽기/원본 민감 파일 미출력·source/API/worker/target/access/권한 drift 거절·상태 RV 변경 허용·잘못된 target의 I/O 전 거절·read 실패/출력 미생성/기존 출력 보존·공식 CLI 인자를 포함한다. 기존 공급의 실패/경쟁/실제 child 중단/재시작·불명 CREATE/동일 CAS·reader exact-RBAC/probe/restart 회귀도 함께 통과했다. ruff/format·source script scoped mypy(module/standalone) exit0이며 package/SQL/lock 변경·wheel/image 재build/import0이다. 직전875 payload image를 유지했다.

private 감사 `/tmp/gp-access-actual.QsHxsExS/audit-result.json`, SHA256 `ceabc47a04020d24d5bed2cbf3eb7f53fd20d14113464a7f991e6bac26c8b899`,358참조다. SQL001..064·uv.lock·원본11/동결45·도구161·직전 감사840/승인된 백업 child를 보존했다. DB35 시작/접속/migrate/신호·새 RBAC/host/GPU/workload·Unknown/Credit/slot 강제 해제0이다. 실제 Secret/API 및 중앙 접근 metadata 변경은 명시한 효과다.

## 다음 필수 개발·시험

완료 image/DB064/초기 공급/issuer 초기 생성을 반복하지 않는다. 원래 LWS의 부재를 가짜 객체·새 tenant/source로 채우지 않는다. P1 원래 source-S1/내구 원문/headACK·독립 allocation/fence/물리 증거·원래 복구 또는 구체 물리 위험 분리 경계를 대조해 **실제 적격 LWS UID chain·GPU 실행/비영 중앙 정산·지원 다중노드**로 이어가야 한다.

P2에는 실제 LWS/StatefulSet/Pod 요약 성공·CA/주소/UID 교체 거절·실제 client-go/고정 origin 도달·철회 후 제품 재시작/동일 자격 거절이 남는다. 독립 구현 가능한 **bounded reader proof/native token·epoch 회전의 공식 재공급/실패·재시작**도 필요하다. 현재 초기-only immutable Secret operator를 임의 수정/재생성으로 회전 경로처럼 쓰지 않는다. P3 고정 규모/동시/in-flight 장애·외부 key/epoch 회수/custody/RPO-RTO·최종 안정 전체 회귀와 첫 배포판/RC는 미완료다.
