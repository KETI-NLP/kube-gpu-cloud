# 내구 placement 승인 registry — v0.91

기반 `63070fc`. 운영 프로필의 등록·교체·철회와 준비/실행 승인을 한 묶음으로 연결한다. profile 파일 변경을 위한 API 재시작을 제거하며, cluster credential·API origin·CA·engine backend 설정은 계속 서버의 private transport catalog가 소유한다.

## 계약·데이터 모델

운영자 전용 `/api/v1/user-serving-deployments/{deployment_id}/placements` 아래에서 목록/현재 프로필/이력 조회, PUT `{profile_id}` 등록·교체, POST `{profile_id}:revoke` 철회를 제공한다. PUT body는 `{profile: ServingPlacementProfile, reason}`이며 URL/token/password를 새로 받지 않는다. If-Match는 deployment revision과 별개인 registry generation이다(최초0). 쓰기는 Idempotency-Key를 요구한다. 기존 prepare body의 profile UUID를 그대로 사용한다.

schema052는 불변 승인 이력 `user_serving_placements`와 불변 group→승인 record 연결 `user_serving_group_placements`를 추가한다. 각 profile/deployment의 generation은1씩 증가한다. 승인/철회 모두 append-only이며 현재 값은 가장 큰 generation이다. 삭제/과거 payload 변경은 DB trigger로 금지한다. 준비 전 Draft/Reserved에서 철회 후 같은 UUID 재승인은 새 generation이다. 준비된 배포에는 새 승인을 등록할 수 없으며 과거 그룹을 다시 활성화하지 않는다.

승인은 profile hash, 현재 local catalog transport hash(origin/CA/cluster UID, 선택 control binding), 승인자와 신원 revision을 함께 저장한다. runtime 참조는 운영자 조회에서만 보인다. prepare는 운영자 전용이며 일반 사용자의 start/invoke 응답은 기존 공개 view를 유지한다. `active`는 DB의 현재 승인 세대·승인자 권한·기한만 의미하고 transport 연결 가능성이나 실행 준비 완료를 보장하지 않는다. 목록은 UUID keyset, 이력은 generation keyset으로 제한한다.

## 준비·철회와 경합

등록은 Draft 또는 Reserved 상태에서만 가능하다. Draft의 다음 reserve revision 또는 현재 Reserved revision과 명세/정책 hash를 확인한다. 프로필 issued/expires는 운영자가 명시한 값을 그대로 사용하며 자동 연장하지 않는다. 외부 scope 준비는 reserve 전에 끝내야 한다. API 등록은 Kubernetes 객체 생성/인증 자료 발급을 하지 않는다.

prepare는 짧은 DB transaction에서 현재 승인 세대·승인자·기한·scope를 확인하고, transaction을 닫은 뒤 고정 transport로 참조를 조회한다. 최종 quota/Credit 교체 transaction에서 같은 승인 record와 현재 승인자/기한을 재검사하고 group 연결·audit까지 원자 commit한다. 조회 도중 교체/철회되면 이전 hold를 보존하고 실패한다. registry에 한 번이라도 존재하는 UUID는 철회·만료·다른 범위라도 private 파일 프로필로 fallback하지 않는다. 아직 등록되지 않은 기존 파일 프로필은 호환 경로다.

승인 교체는 준비 전까지만 가능하다. 승인 철회는 준비된 그룹의 새 시작/호출을 차단한다. 철회 API는 연결 그룹에 기존 stop 의도를 같은 transaction에서 기록한다. 미전송 그룹은 안전 반환, 이미 발송된 그룹은 Unknown hold를 유지한다. worker 재시작 후에도 현재 승인자 권한/만료/철회를 읽어 중지한다. cleanup은 철회된 승인을 다시 요구하지 않고 소유 UID 조건부 삭제 경로를 사용한다. 진행 중 HTTP 결과는 기존 재검사로 Withheld/Unknown 처리한다.

새 registry 승인 lease의 만료는 실행 중에도 중지 사유다. 운영자는 실행에 필요한 승인 기간을 명시해야 하며 승인 교체로 실행 deadline을 연장하지 못한다. 과거 파일 경로의 의미는 바꾸지 않는다. tenant 권한 lock→Credit lock→deployment lock 순서를 유지하고 네트워크 조회 동안 DB lock을 잡지 않는다.

## 검증과 다음 범위

새 임시 PostgreSQL에서 CAS/동시 요청/불변 이력·다른 tenant·승인자 철회·만료·조회 중 교체/철회·quota/Credit rollback·worker 재시작·진행 중 호출 결과 차단을 검증한다. 실제 Python client/CLI와 loopback API를 연결한다. 새 test scope의 CPU 여정에서는 placement 프로필을 API로 등록하고 catalog 재시작 없이 prepare한다.

이번 철회는 즉시 새 호출 차단과 기존 stop 경로다. 요청을 유예 시간 동안 기다리는 graceful drain, 자동 scope 생성/최적 배치, engine profile registry/hot reload, 지속 cluster drift observer, 독립 사용량/전체 반환/fence·Credit 정산과 GPU 모델 수용은 별도 후속이다. 일반 운영 gate를 열지 않는다. 기존35DB와 SQL001..051·동결45자료를 보존한다.

## 운영 순서와 후속 구현 기준

1. 운영자가 기존 별도 절차로 scope와 제한된 transport를 준비하고 사용자 draft를 조회한다.
2. draft의 다음 reserve revision·현재 명세/정책 hash·승인 기한을 profile에 고정한다. `placement-publish`로 generation0에 등록한다.
3. 사용자가 reserve하고 운영자가 기존 `prepare`에 profile UUID를 전달한다. 예약은30초 제한이며 profile 변경이 이를 연장하지 않는다. 기존 route/start/backend 흐름을 따른다.
4. `placements`, `placement`, `placement-history`로 현재 승인과 이력을 조회한다. `placement-revoke`는 현재 generation을 요구한다. 같은 쓰기 key 재조회는 최신 승인 상태를 반환한다.

| 다음 티켓 | 검증 기준 |
| --- | --- |
| UW-LWS-3d-drain | 새 호출 차단 후 이미 발행한 요청을 명시한 유예 시간까지만 기다림; worker 재시작·기한 경쟁에서 재전송0, 반환하지 못한 결과 Withheld/Unknown |
| UW-LWS-3e-recovery | 양 rank 각각 장애·교체, worker 재시작, 현재 dependency drift를 검출; 타 UID 삭제/자동 복구 생성0; 모든 새 scope 회수 |
| UW-LWS-4-account | 독립 사용량·양 rank 전체 반환·fence 증거를 연결; LWS404만으로 정산 금지, 중복 보고에서 원장1회, 실제 GPU 모델 수용 전 CPU 장애 시험 |
| UW-LWS-catalog-engine | engine backend의 내구 등록/CAS/철회; backend 파일 재시작 제거, 기존 호출 신원과 token 비공개 보존 |

운영 SSO·tenant bootstrap/CLI login·운영 DB/TLS·배포/backup restore/HA와 장기 실행·선택 UI는 별도 전체 제품 범위다.

## 검증 근거와 환경 경계

[검증 JSON](../evidence/serving-placement-registry-2026-09-21.json)은 각 임시 scope·bundle hash·호출/정리 상태와 최종 시험 수를 기록한다. SQL049/050/051의 seeded draft·OIDC/billing을052로 두 번 migrate하는 시험이며 실제 운영 실행 그래프 전체 upgrade의 증거로 확대하지 않는다. 일반 운영 gate는 닫혀 있고 실제 SSO 제공자는 미정이다.

개발 호스트는 san-Precision-5820-Tower이고 실행 worker는 workstation1·spark-6bd6이다. workstation2는 control-plane/etcd·cordoned다. 현재 Ready/압력 관측은 호스트 디스크 수리나 CSI 내구성 확인을 대신하지 않는다. 실제 수용은 제한된 CPU 사용자 프로그램이며 GPU 모델·Credit의 독립 물리 사용량 정산과 구분한다. frontend TLS 소켓의 연결 제한이 응답 대기에도 남던 시험 도구 문제와 재시험 여부를 결과 기록에 남긴다.
