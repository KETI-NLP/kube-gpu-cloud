# v0.507 — 실제 사용자 이미지·정책·초안 입력 연결

기준 `eff460dc61b1abcc8254d2762b104dfb61dbb7b4`/v0.506/schema062.
[상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/user-serving-offline-inputs-v0507-2026-10-11.json).
이 증분은 P1-O3의 **실제 실행 입력 준비**다. node 전환·LWS Pod·GPU·반환·비영 정산 수용은 아니다.
이미 승인된 workstation1 config-dir RW/6caps/원래 pidfd 전환·조건부 원복은 재질문하지 않았다.
필수 목표 P1→P2→P3/RC·첫 배포판 종료 조건을 축소하지 않는다.

## 현재 입력의 실제 차이

제품4 UID/spec/Ready1·양 node UID/boot·helper·기존 CRI endpoint를 다시 GET으로 확인했다.
실제 GPU metadata는 workstation1 **TITAN RTX/amd64/1개**, spark-6bd6 **GB10/arm64/1개**다.
이 metadata는 GPU 실행·native 권위·두 아키텍처의 CUDA/driver 호환 수용이 아니다. H200 전용 조건은 없다.
원래 API catalog의 cluster transport1은 유지되지만 placement/engine 설정은 각0·RuntimeClass는 부재다.
정상 gpuctl로 기존 사용자·프로젝트·pool을 조회했을 때 정책 revision1은 시험용 registry와 amd64만 허용했다.
따라서 UID나 원문을 fixture로 채워 shared node를 먼저 전환하지 않고, 실제 이미지/사용자 초안을 연결했다.

## 기존 검증기의 오프라인 이미지 준비

[prepare_user_serving_images.py](../../scripts/prepare_user_serving_images.py)는 다운로드·추출·DB·cluster·GPU 접속 없이
기존 UserServingDraft/PolicySnapshot/serving_plan/SandboxImageApproval의 전체 manifest/config/layer/diffID/tree 검증을 재사용한다.
사용자가 선언한 image architecture/ref와 archive가 정확히 일치해야 한다. 다른 ref/arch, 추가·누락 archive를 거절한다.
2개의 같은 architecture 노드를 쓰는 명세에는 선언한 한 image만 필요하며 임의로 다른 architecture를 추가하지 않는다.

private 문서 원문·literal argv/worker argv를 수정하지 않고 그대로 보존한다. shell 확장이나 이미지 config 재작성은 없다.
원래 retained FD와 inode/owner/mode/size/mtime/ctime·nofollow 경로를 전후 대조한다.
새 owner700 `/tmp` 출력·파일600·O_EXCL/fsync·정규 OCI copy만 허용하고 출력 copy를 기존 verifier로 다시 대조한다.
복사 중 byte/inode/mode·이미 쓴 문서 변경, I/O 실패는 완료하지 않으며 partial 출력은 보존한다.
같은 출력의 16경쟁 중 하나만 생성한다. 재시작/기존/partial 출력은 인수·덮어쓰기·자동 재시도하지 않는다.
manifest는 마지막에 기록하지만 그 존재만으로 fsync 완료/현재성/운영 권위를 추정하지 않는다.
CLI는 private argv/env/path나 검증 traceback을 출력하지 않고 비실행 summary만 반환한다.

```bash
python scripts/prepare_user_serving_images.py \
  --draft /tmp/private-input/draft.json --policy /tmp/private-input/policy.json \
  --image amd64=/tmp/private-input/amd64.tar --image arm64=/tmp/private-input/arm64.tar \
  --output /tmp/new-user-images
```

`OfflineImagesVerifiedNotAdmitted`와 execution/reservation/current-policy/native-authority=false를 명시한다.
이는 전송할 원문/해시 자료일 뿐 실제 placement·원래 Pod/member·native root·source/current 권한을 대체하지 않는다.
새 source/key/runtime execution profile/회계/SQL은 없다. offline manifest contract는 실행 권한 계약이 아니다.

## 실제 원문과 정상 사용자 경로

공식 공개 Python registry에서 multi-arch index를 SHA로 고정·같은 digest 재GET으로 원문 대조했다.
그 index가 가리키는 amd64/arm64 manifest/config/layer 원문을 각각 새 private OCI tar로만 수집했다.
두 archive는 기존 전체 verifier로 검증했으며 설치·추출·실행·GPU 호환 수용은 하지 않았다.
과거 고정 amd64 단일 manifest를 multi-arch index로 오인한 첫 실패/원문은 보존·새 pinned index로 읽기만 진행했다.

그 원문으로 기존 사용자 프로젝트의 **CUDA allocation roundtrip probe** 명세를 구성했다.
이 사용자 프로그램은 inference engine/물리 반환 producer가 아니며 아직 실행하지 않았다.
private buffer 길이 교정 전 첫 명세·artifact는 보존하고, 교정된 새 원문만 API에 제출했다. 제품 guard 완화는 없다.

기존 pilot issuer/key/subject·native TLS API·설치된 gpuctl를 재사용했다. enterprise OIDC 제공자 수용으로 표시하지 않는다.
정책 publication은 기존 CAS **1→2**로 docker.io와 실제 두 architecture를 연결했다.
원래 adapter/GPU class/network/저장소·Secret 허용/자원·60초 상한은 유지했고 만료는 3일로 제한했다.
registry 허용만으로 모든 digest의 native 실행을 승인하지 않는다. 실제 image/placement/current/native 심사는 남는다.
기존 사용자 소유의 실제 Draft UID는 `047288f2-3937-420f-b2e5-b38bdb317454`, revision1이다.
policy/draft 같은 키 replay·사용자 policy Forbidden·stale CAS RevisionMismatch·다른 내용 같은 키 IdempotencyConflict를 실제 확인했다.
서버 plan/policy SHA는 offline artifact와 같고 원문 조회도 동일한 정상 계약을 통과했다.
초안은 다음 실제 입력으로 보존했다. reserve/start/worker dispatch는 호출하지 않았다.

기존 독립 DB의 gp_api 역할·verify-full TLS/password·REPEATABLE READ/READ ONLY로 감사했다.
old policy revision1/원래 source4 revision4·불변 등록16은 유지, 새 policy/draft 감사·멱등 row는 각각1이다.
Draft/원문 각1·serving reservation/group/workload/예약/hold/authority session/fact/usage/ledger 각0이다.
제품4/node/boot/helper/기존 endpoint 유지·host/Pod/RBAC/source CAS/GPU 요청0이다.
old pilot DB·보존35DB에는 접속하지 않았다. 전체 외부 DB 불변이나 node 원문119의 새로운 full readback을 주장하지 않는다.

## 시험과 수용 경계

신규35 시험은 전체 raw copy·2arch/단일arch·정책 만료/권한 필터·잘못된 명세·중복 JSON·잘못된 OCI/ref/arch·
symlink/hardlink/shared mode·복사 중 변경·I/O 실패·16경쟁·재시작·CLI 비밀 출력 방지다.
합성 OCI layer는 실제 allocation/fence/physical-return 권위가 아니다.
첫 집중 시험32pass/1fail은 duplicate JSON의 기존 ProtocolError를 TEST가 다른 예외로 기대한 오류다.
기존 parser/제품 guard는 유지하고 TEST 기대만 교정한 집중35pass는 최종 관련 회귀에 합산하지 않는다.
일반 sandbox 관련 실행121pass/1fail/108error는 PG startup/원래 kernel peer 검사 실패였다.
원문을 보존·새 `/tmp` fixture에서 native process 권한으로 관련 회귀를 다시 실행했다. 실패한 실행을 성공 수에 합산하지 않는다.
최종 고정 source 관련7파일 **230 수집/실행/통과**·신규35·pytest451.54초·fail/error/skip0·경고2다.
전체530파일 **14,524 수집만/전수 실행0**이며 전체 통과가 아니다.
새 `/tmp` PostgreSQL session fixture를 종료·제거했다. 실제 보존35DB 접촉/시작/migrate0이다.
source1447·기존1445 전부 불변·신규 script/test 각1·native70/SQL·lock63/원본11/frozen45/서명 이력/직전 private72 SHA를 보존했다.
ruff/format/mypy와 문서·OpenAPI/CRI descriptor 검증을 별도로 기록한다.

## 다음 필수 구현·실제 시험

1. 이 **동일 사용자 Draft/실제 이미지**를 정상 scope/placement/RuntimeClass/LWS 생성에 연결한다.
   실제 API가 만든 attempt/group·실제 Pod UID/boot/permission·원래 CRI full wire·native/driver/infrastructure/source를 결속한다.
   완전한 startup 없이 signal하지 않는다. raw fixture/임의 UID/메타데이터-only pass-through를 최종 사용자 수용으로 대체하지 않는다.
2. 개발 v506과 설치 v504 차이를 기존 whole/wheel/v6 공급·같은 source current CAS·한 node checked 전환과 함께 수용한다.
   same-process original/fresh held FD→first whole·비소유 full packet·공백/실패 조건부 원복. 단독 helper 공급 반복은 하지 않는다.
3. 양 arch CNI/실제 NP→지원 GPU·독립 raw/archive/headACK/재전송/current/철회/물리 반환→same-user LWS 기존 비영 정산/claim·멀티노드.
4. 같은 설치의 P2 offline/API·CLI·worker 사용자 여정/장애·재시작→P3 배포·복구·운영/RC·최종 전체 회귀.

API404/Pod/timeout/fixture/ACK만으로 반환·fence·재실행 차단을 추정하지 않는다.
Unknown 예약/Credit/slot 강제 해제·임의 SQL 정리·중복 회계기는 없다. 첫 배포판은 미완료다.
