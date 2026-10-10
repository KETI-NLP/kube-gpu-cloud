# v0.508 — 예약을 만들기 전의 공식 사용자 배치 검사

기준 `0f619ccd88851687ec9d045f2860e4e5db0607a7`/v0.507/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/serving-placement-check-v0508-2026-10-11.json).
이 증분은 같은 사용자 Draft에서 실제 실행 입력을 준비하는 P1-O3 경로다.
실제 node 전환/LWS Pod/GPU/물리 반환/비영 정산이나 첫 배포판 완료가 아니다.

## 현재 실제 입력과 생성 순서

기존 pilot 제품4 UID/spec/Ready1, 두 node UID/boot/원래 CRI endpoint, helper를 다시 GET으로 확인했다.
기존 사용자·프로젝트·pool·native TLS API·설치 gpuctl에서 같은 Draft
`047288f2-3937-420f-b2e5-b38bdb317454`/revision1·정책 revision2·배치 등록0을 확인했다.
이전 scope 두 개는 TTL 만료 뒤 **Absent**다. 과거 Ready 증거를 현재 namespace/자격/배치 승인으로 쓰지 않는다.
scope 회수·404는 GPU 물리 반환 증거가 아니다. 이번에는 reserve/start/dispatch를 호출하지 않았다.

기존 reserve-user는 30초의 시작 창을 만든다. 기존 prepare-user는 그 뒤에 외부 참조를 GET으로 검사한다.
지금은 배치 등록·RuntimeClass가 없고, 실제 startup에는 Pod UID/full wire/source/native 입력이 더 필요하다.
이 상태에서 예약만 먼저 만들고 수작업으로 참조 오류를 조사하면 정상 시작 창을 소모한다.
따라서 기존 검증기를 재사용하는 **예약 없는 공식 검사**를 API/CLI에 연결했다.
시작 창/실행 제한을 늘리거나 Unknown 해제를 허용하지 않는다. 기존 prepare·worker·native 경로에 새로운 필수 gate를 추가하지 않는다.

## API·CLI와 기존 검증 경로

```text
GET /api/v1/user-serving-deployments/{deployment_id}/placements/{profile_id}/check?generation=1
Authorization: Bearer <operator credential>
If-Match: "1"
```

```bash
gpuctl serving placement-check DEPLOYMENT_ID PROFILE_ID --revision 1 --generation 1
```

Python client는 `check_user_serving_placement(deployment_id, profile_id, revision, generation)`다.
revision은 현재 배포 revision, generation은 현재 불변 배치 등록 세대이며 서로 대체하지 않는다.
별도 idempotency key/회계 상태/검사 receipt/새 승인 profile은 만들지 않는다.

1. 기존 ServingPlacementService 접근 경로로 현재 운영자와 프로젝트·Draft/Reserved 상태·revision을 확인한다.
   현재 등록·generation·승인자 revision/권한/기한, 실제 소유자의 submit 권한·원문·정책을 확인한다.
2. DB transaction을 닫은 뒤 기존 UserServingCatalog.registered_placement/resolve_placement를 그대로 호출한다.
   고정 transport·명세/정책 SHA·cluster/namespace/SA/node/Volcano queue 참조, 선언한 자원 정책·baseline NetworkPolicy·RuntimeClass 등을 기존 규칙으로 확인한다.
   file placement fallback이나 caller가 고르는 URL/자격/임의 manifest는 없다.
3. 새 DB transaction에서 같은 운영자/소유자 권한·현재 revision/상태·등록 세대/승인자·원문/정책·고정 transport를 재검사한다.
   외부 GET 중 변경/철회/만료·예약 경쟁은 성공으로 캐시하지 않는다.

Draft의 등록은 기존 publication 계약상 다음 Reserved revision을 가리킨다.
검사는 그 **예상 revision 하나**만 resolver에 전달한다. 실제 row/revision/attempt/Pod UID를 생성하거나 수정하지 않는다.
Reserved에서는 현재 revision을 검사하며 원래 예약의 기한/hold를 연장하거나 해제하지 않는다.

응답은 참조를 관측했다는 metadata다:

```json
{
  "placement_dependencies_observed": true,
  "reservation_created": false,
  "execution_enabled": false,
  "admission_authorized": false
}
```

검사 뒤 실제 prepare/worker/native는 각각 기존 현재성·CAS·멱등/회계·독립 권위 검사를 다시 수행한다.
검사 성공/정책/UID/NetworkPolicy 객체가 실제 CNI 차단, GPU 호환, allocation/fence, 반환이나 미래 권한을 증명하지 않는다.
같은 source/key/epoch/원문·S1·기존 usage/release·원장·Credit을 유지하며 새 회계기는 없다.

## 시험·실제 증거 구분

신규22 시험은 Draft/Reserved 무변경·재시작 후 fresh GET·16경쟁·운영자 제한·revision/generation/등록 거절,
참조 UID/transport 불일치와 조회 중 등록 교체/철회/승인자·소유자 철회/transport 변경/예약 경쟁/정책 교체/만료를 다룬다.
검사 성공 뒤 node UID를 바꾸면 기존 prepare가 다시 거절하고 현재 hold를 보존하는 시험도 포함한다.
기존 실제 로컬 loopback API/별도 CLI/Python client 시험에서 신규 명령을 실행하고, 그 뒤 원래 prepare/revoke 경로를 수행한다.
클러스터/engine 객체는 TEST fixture이며 GPU/native 권위가 아니다. 로컬 DB는 매번 새 `/tmp` PostgreSQL이다.
최종 관련 수집/실행/통과와 전체 수집만의 수, 고정 source·보호/static·문서 결과는 검증 자료에 따로 기록한다.
고정 최신 소스 관련7파일 **130 수집/실행/통과**·신규22·pytest344.77초·fail/error/skip0·경고2다.
전체531파일 **14,546 수집만/전체 실행0**이다. 새 `/tmp` PostgreSQL session fixture 종료/제거·보존35DB 접촉0이다.
source1448 전후 pins·기존1442 불변·native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private76 SHA를 보존했다.
ruff/format/mypy·OpenAPI/CRI descriptor 검증을 통과했다.

초기 집중20pass/2fail은 TEST의 다른 Draft 키 재사용/append-only 정책 UPDATE 오류였다.
교정 뒤 관련 실행에서 기존 fixture가 별도 미전송 예약으로 quota를 소비한 두 TEST 실패를 확인했다.
정확히 확인한 자기 pytest만 SIGINT로 중단했고 46pass/2fail/exit2 원문을 보존했다.
그 fixture의 **검증된 미전송** Draft를 정상 stop API로 취소한 뒤 새 회귀를 수행했다.
제품 guard·quota·Credit tenant 보호·불변 정책 이력은 완화하지 않았다. 초기/중단 통과는 최종에 합산하지 않는다.
첫 suffix-only 보호 목록1426은 C/go metadata 등을 빠뜨려 보호 검사가 거절했다.
새 최종 driver는 tracked/untracked 전체 source를 전후 pin하며 옛 파일/실패를 덮어쓰지 않는다.

실제 gp_api verify-full/password/TLS·REPEATABLE READ/READ ONLY에서 같은 Draft1/정책1·2·감사/멱등 각1,
원래 source4 revision4/불변 등록16·예약/group/workload/hold/session/fact/usage/ledger0을 확인했다.
이번 실제 경로는 설치된 기존 CLI GET/DB READ ONLY다. **신규 check endpoint는 실제 pilot에 아직 공급·실행하지 않았다.**
기존 승인된 RO host-root helper의 `/usr/bin/nvidia-smi` query로 양 node의 실제 UUID/PCI/이름/driver/compute capability를 읽었다.
workstation1은 TITAN RTX/610.43.02/7.5, spark-6bd6는 GB10/580.95.05/12.1이다. H200 전용 조건은 없다.
새 observer/host 파일 변경/사용자 프로그램/GPU allocation0·이 inventory는 native 권위나 CUDA program 호환 수용이 아니다.
보존35DB/old pilot DB 접속0·cluster/host/RBAC/source CAS/DB 쓰기/GPU 요청0이다.
host 원문119/defaults의 새로운 full readback이나 전체 외부 DB 불변을 주장하지 않는다.

## 다음 필수 개발·실제 시험

1. 같은 사용자/프로젝트/Draft/실제 이미지로 **fresh TTL의 정상 scope plan/apply·공식 owner/worker**를 준비한다.
   과거 Absent namespace/UID/자격을 복구·인수하지 않으며, 살아 있는 Unknown을 새 프로젝트로 우회하지 않는다.
   실제 scope UID/자원/자격·placement generation·RuntimeClass를 현재 원문에 결속한다.
   생성 시점은 실제 startup 입력 준비와 함께 잡아 TTL 만료 후 동일 준비를 반복하지 않는다.
2. 기존 정상 reserve/prepare/route/start·실제 group/attempt/Pod UID/full CRI wire를 source/native/permission/driver/infrastructure에 연결한다.
   완전한 startup/whole·공식 조합 공급·같은 source current CAS·승인된 workstation1 한 node checked 전환/first whole·조건부 원복을 함께 수용한다.
   이번 검사 metadata·임의 UID·합성 wire를 실제 execution/권위로 승격하지 않는다. 입력이 불완전하면 node signal하지 않는다.
3. 양 arch CNI/실제 NP→GPU·독립 raw/archive/headACK/재전송/current/철회/물리 반환→same-user LWS 기존 비영 정산/claim·멀티노드.
4. 같은 P2 offline/API·CLI·worker 사용자/장애·재시작→P3 배포·복구·운영/RPO·RTO/RC·최종 전체 회귀.

같은 승인 반복 질문/단독 helper 공급 반복/목표 축소/Unknown 강제 해제/선택 기능0·첫 배포판 미완료다.
