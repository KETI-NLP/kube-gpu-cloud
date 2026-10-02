# v0.246 fresh NRI 계획 종료와 정리 복구 검증

2026-10-02 KST. 기준 commit `dbe5637`, 제품 package 소스 `8b40338`, DB schema062다.
이번 변경은 로컬 lifecycle 정리 도구와 합성 시험의 시계이며 제품 package·SQL·lock은 변경하지 않았다.
새 실제 observer image는 v0.245이고 제품 API/worker 네 Deployment는 여전히 v0.244다.
[현재 상태](status.md) · [검증 증거](../evidence/release-pilot-fresh-capture-v0246-2026-10-02.json) ·
[수정계획](release-simplification-revision-plan.md).

## 실제 반입과 CPU 검증

현재 cluster/system namespace·workstation1 UID/boot·owner 권한·기존 helper UID/image를 재검사했다.
기존 승인 범위의 제한된 TLS 반입, containerd import, source7 객체·소켓 lease와 독립 원복을 수행했다.
새 호스트·광역 권한·컨트롤러·PVC를 추가하지 않았다. 자격과 source private key는 private 경로에서만 취급했다.

offline wheel7을 빌드했다. target Python3.12.14와 wheel manifest를 확인하고 source와 wheel/설치 payload511파일,
모듈7·CLI help25·pip check·sqlite/ssl runtime import 두 phase를 검증했다. 개발 호스트 Python3.12.10과 구분한다.
이 검사는 취약점 수용이나 지원 GPU 실행을 증명하지 않는다. 새 runtime config imageID는
`sha256:36a4ef9ad36ce532ac43366845bb4320696612fb37714ebd9582f946f0bd7bb1`이다.
gzip archive120,609,099 bytes는 기존128MiB 상한 이내이며 상한을 늘리지 않았다.

첫 TLS listener의 allow-client를 API server 주소로 잘못 지정해 import Pod가 exit1로 종료됐고 ACK가 없었다.
이 실패는 제품 수용 성공으로 세지 않는다. listener를 종료하고 해당4 known UID의 journal 정리를 완료한 뒤,
관측한 workstation1 주소만 허용해 fresh attempt로 재개했다. 같은 plan의 성공 import Pod는 exit0/restart0이며
TLS ACK를 내구 기록했다. 독립 node ref/content 검증의 manifest/index는
`sha256:f4e2712b7a26ef98ecaff955eb0906b8ec8b681f6efa70f16315b882d48e71c1`이다.
검증을 너무 일찍 호출한 Running/no-ACK 결과도 거절됐고 동일 Pod를 기다렸으며 재실행하지 않았다.

GPU0·hostPath0 CPU smoke는 실제 config imageID 일치와 exit0/restart0을 수용했다.
성공 반입4·smoke1과 실패 반입4 임시 객체를 각각 known UID로 정리했다. 노드의 새 image는 보존한다.

## fresh LWS 연결과 계획 종료 수용

기존 bounded CPU 진단에서 workstation1(amd64)과 spark-6bd6(arm64)의 두 rank가 각각 sum20을 보고했다.
새 LWS/Pod UID를 source `36538c09-0b09-4b98-8331-0a7a1e5b9255`,
epoch `e923a19c-26ad-44c6-9245-bb0c828bb665`와 연결했다. 이 진단은 public admission·Credit settlement가 false다.
관측 노드는 workstation1이며 두 노드 전체의 NRI/GPU 관측 수용은 아니다.

실제 stage는 exit0/restart0으로 수용됐다. observer session `82757bc8-19ff-4b40-adfe-989be38c3e30`은
2026-10-02T02:33:40Z에 Succeeded/exit0/restart0으로 끝났다. lifecycle의 `accepted=true`이고
`DurationElapsed`·duration30·sequence16·ready receipt와 coordinator 최종 원복 보고를 검증했다.
raw head는 `7ab5e6e9f0d4df3aeb79a59f4958d4824f09c4d4e1a60fb31bb23b1e1d8a0aaf`다.
coordinator restart2는 별도 관측값이며 observer restart0과 혼동하지 않는다.

이 성공은 bounded capture의 종료 계약 수용이다. 내구 원문의 Gap/LocalClose를 지우지 않았으며 stream 연속성,
현재성, allocation/fence·물리 반환·회계 권한으로 승격하지 않는다. 중앙 업로드·ACK 시도는 이번 증분에서0이다.
retained inspector의 fresh 원문 전체 재검증도 다음 중앙 연결 단계에 남아 있다. 과거 미수용 source는 소급 변경하지 않는다.

독립 host probe는 같은 dev26/inode3089194의 root:root0755 원복을 확인했다.
lifecycle의 socket_restore_verified/runtime_synchronized_verified=false와 독립 원복 근거를 구분한다.
source/key/journal/outbox는 노드 protected 경로에 보존하며 host_source_cleanup_verified=false다.

## 정리 조건 결합의 실제 결함과 보정

session Pod와 stage Job/child를 정리한 뒤 CPU 진단 namespace가 정상 종료에 들어갔다.
기존 공통 target 검사가 trial namespace의 deletionTimestamp를 거절해 무관한 system/RBAC 객체 정리가 막혔다.
이것은 최근 실패로 직접 재현한 수정계획 R2의 좁은 적용이다. force-delete나 새 정리 journal을 만들지 않았다.

DeleteNext만 trial namespace의 동일 UID 종료 또는 정확한404 부재를 허용한다. snapshot에는 Current/Deleting/Absent와
cleanup_only를 기록하고 작업 전후·transport 두 번 읽기의 일치를 검사한다. Create/Reconcile/Observe/Recovery와
Unknown quarantine은 기존 엄격 조건을 유지한다. cluster/system UID, node UID/boot/runtime·건강, 현재 subject/access,
exact object UID/spec, 복구 보고, stage child barrier, CAS와 불변 이력은 유지한다.403/500은 부재가 아니다.

시험 수용 뒤 같은 journal을 재개해 남은5 UID를 정리했다. source7/Job child와 diagnostic10 모두 부재다.
처음 receipt 경로를 journal 밖으로 지정한 호출은 거절됐으며 재변경 없이 journal 안에 최종 receipt를 저장했다.
02:38:47 UTC 독립 GET은 부재와 같은 inode 원복, 제품4개 Available1/Ready/restart0을 확인했다.
이 증분에서 중앙 DB는 다시 조회하지 않았고 SQL/정산/Unknown 해제는0이다.

## 로컬 시험과 다음 작업

신규 정리 회귀15건은 trial 종료/부재, 응답 유실 뒤 journal 재시작·추가 DELETE0, strict 생성/관측 transport,
replacement·권한 철회·boot/CAS·403/500·malformed2xx·cluster/system 교체 거절을 검사한다.
50ms 합성 종료 시험에서는 입력 전 signing/fsync 지연 때문에 interrupt/partial-frame 주입이 실행되지 않는 실패를 확인했다.
입력 전달 후 idle에서만 시간을 만료시키는 결정적 시계로 기존4종 실패 시험을 보정했다. 제품 종료 조건은 바꾸지 않았다.
최종10파일 관련230/230(63.35초·exit0·실패/오류/건너뜀0·경고2), 전체5,355 수집만(1.32초)을 확인했다.
보정 전 관련224통과/1실패와 canary 재검사 partial-frame 실패를 보존한다. 중복 cohort를 합산하지 않으며 전체 회귀
통과를 주장하지 않는다. 마지막 malformed2xx guard 전 집중95/95와 관련229/229를 최종230에 더하지 않는다.
Ruff/format821·변경 script mypy·OpenAPI/두 proto·요구268/원본11hash/링크3,039개,
인계9문서/531링크와 동결45 SHA를 검증했다. SQL001..062·uv.lock·제품 package는 변경하지 않았다.

다음 필수 티켓은 P1-O2의 fresh retained 원문/서명/head 검증과 기존 중앙 archive/head/ACK·응답 유실 재전송·재시작·
currentness다. 종료된 Gap 자료의 수신과 현재 source 생존을 구분한다. P1-O3는 현재 구현된 authority source API/provider의
실제 독립 allocation/fence 출처와 same-attempt reviewer 정산 가능성을 검증한다. 과거 Unknown을 새 source로 우회하지 않는다.
이어 공식 사용자 여정·지원 GPU 다중 노드·진척/ETA/drain/정산·제한 자격과 P2/P3 수용을 진행한다.
현재 GPU capacity는 workstation1/spark-6bd6 각1이며 amd64/arm64다. 이것은 유휴 GPU나 물리 반환 근거가 아니다.
지원 workload image와 각 rank의 observer 호환성·승인 범위를 먼저 대조한다. H200 전용 조건은 아니다.
첫 배포판은 미완료이며 선택 기능·웹 UI·새 회계기를 추가하지 않는다.
