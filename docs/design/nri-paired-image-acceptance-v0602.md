# v0.602 — 준비한 NRI 후보2의 실제 pilot 공급

기준 `91f9089` / schema062. [직전 신원/prefix 보정과 후보](nri-live-identity-prefix-v0601.md), [검증](../evidence/nri-paired-image-acceptance-v0602-2026-10-12.json), [현재 상태](status.md). 후보를 재빌드하지 않고 실제 AMD·ARM 노드에 공급했다. goal active·첫 배포판 미완료다.

## 승인·환경·실제 영향

같은 Rancher `user-25cp2`·cluster UID/CA·system/trial namespace UID·노드 UID/boot/IP·기존 제품4/Secret/API·DB Pod 상태를 GET으로 대조했다. 기존 승인된 임시 ConfigMap/Secret/label 전용 NetworkPolicy/import Pod·`10.1.92.1:18766` TLS 전송·정확한 containerd image import·ref/content 검증·CPU smoke·원래 UID 조건부 정리만 수행했다. import Pod는 root/dropALL/ROroot/no-token·기존 ctr RO/containerd socket mount이며 host root/daemon/kubelet/권한/GPU를 변경하지 않는다. AMD/ARM은 객체 이름·포트를 공유하므로 AMD 정리와 서버 terminal 확인 뒤 ARM을 진행했다.

원래 materializer와 TLS/bearer generator·renderer·dry-run/lifecycle/CAS journal·node import verifier·no-hostPath smoke를 재사용했다. credentials는 보호된 `/tmp` 및 승인된 system namespace Secret으로만 전달·비밀 출력0이다. transfer 서버2는 같은 original foreground Popen에서 terminal0를 확인했다. operator/user token2는 같은 승인된 issuer/key/subject의 로컬 갱신만 했으며 issuer/권한/Secret 변경0이다.

## 실제 수용·정리

양 노드 각각 server dry-run4 → actual import 객체4 → TLS exact bytes/SHA·AckCommitted → 원래 import Pod terminal0/marker → exact ref와 platform content ready를 수용했다. GPU0/no-hostPath/no-token/nonroot/RO/dropALL smoke Pod2는 각각 terminal0/원래 UID/marker/정확한 imageID로 수용했다. AMD config `51064495cc04bdad282cbca72a54893f34fbbf2d4277da9129e566e47100f75d`, ARM config `844ca957da9c43f4cb50f65bdda9786597827cd2cbc8519a57d3db57e04b4e70`이며 tag는 `docker.io/library/gpu-platform-nri-observer:local-v0601-{amd64,arm64}`다. 단순 태그 표시나 fixture를 실제 수용으로 사용하지 않았다.

이번 smoke2·import8 **임시 객체10만** 원래 UID·현재 권한·동일 journal cursor로 정리하고 API 부재를 확인했다. ARM 비동기 DELETE reply/부재의 분리 때문에 같은 cursor의 추가 관찰이 필요했으며 재CREATE/임의 SQL·Unknown 해제0이다. 삭제된 원래 UID는 복구할 수 없고 manifest로 새 객체를 만들 수 있다. 이미지와 archive/원문/키/PVC는 보존한다. 원래 existing helper UID/boot를 다시 대조해 정리 뒤 exact ref/content ready2를 독립 읽기로 확인했다. API404/CPU 종료·정리는 GPU 물리 반환·fence 증거가 아니다.

helper 최초 repo import 경로 누락은 준비/영속 효과 전에 거절했다. 최종 보호 상태 reader는 역사 proof map 누락으로 **중앙 TLS READ ONLY 검사 성공 뒤** 멈췄고, 그 결과를 보존·재사용해 나머지 native source8 읽기만 이어갔다. 준비·import·DB 검사를 재발행하거나 실패를 전체 성공으로 덮지 않았다.

## 기존 상태·시험 수준

제품4/image586·원래 Deployment/Pod/Secret/PVC/DB UID·Ready13 scope를 유지했다. 현재 managed DB `gp_api`/verify-full/native TLS의 REPEATABLE READ **READ ONLY**로 allocation2/release6 source revision2·관측/실행/사용량/정산/원장0을 대조했고 DML0이다. source8의 원래 host 파일 hash/current/빈 retained ACK/session을 독립 helper에서 재검사했다. 이전 Unknown/Credit/slot·두 기존 pilot에는 쓰지 않았다. 실제 NRI socket/원문/headACK·사용자 reserve/LWS/GPU·native allocation/fence/반환/비영 정산은 아직0이다.

이번 제품/TEST 소스 변경0·source1556 동일·pytest 수집/실행/통과0이다. 직전 같은 소스 related319 통과/전체593파일17,176 수집만을 hash로 보존하며 새 통과나 전수 통과로 표시하지 않는다. 문서/증거/비밀·design/OpenAPI/CRI descriptor/diff 검증을 수행한다. SQL001..062/uv.lock·원본11/frozen45/native70·서명 이력·직전 tracked 증거70·역사 private 원문/키를 보존했고 35DB 접촉0이다.

## 다음 필수 개발·시험

P1-O1/O2/O3: **이미 공급한 이 이미지2와 기존 host/source8/Ready13/같은 Draft를 재사용**한다. v600 순서에 기존 실제 source/publisher의 v601 Synchronize prefix/headACK 현재 검사·node-observer-v2 lifecycle·같은 original native protocol adapter를 연결한다. 준비 뒤 한 fresh 원래 수명에서 reserve→actual Submitted/scheduled member→paired publisher/observer Ready→checked whole/Create/Start/GPU→독립 반환·기존 비영 정산까지 유지한다. raw/ACK 응답 유실·재전송·재시작/current·다중 노드→same P2 사용자/자격/복구→P3 장애/backup/restore/RC·고정소스 전수 실행이다. 이번 공급/빌드/권한/root/source 등록·standalone custody 준비 반복0·닫힌 owner/FD 재채택0·첫 배포판 미완료다.
