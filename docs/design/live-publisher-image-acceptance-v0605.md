# v0.605 — 최신 live publisher 후보2 실제 공급·만료 scope 확인

기준 `999bd82` / schema062. [직전 구현·후보](live-observation-publisher-v0604.md), [검증](../evidence/live-publisher-image-acceptance-v0605-2026-10-12.json). 완료된 AMD/ARM 후보를 재빌드하지 않고 실제 같은 노드에 공급했다. actual NRI/user LWS/GPU·독립 반환·비영 정산·첫 배포판 수용은 아니다.

## 공급과 사용자 실행 범위 분리

첫 기존 통합 preflight는 사용자 namespace GET에서 거절됐다. 마지막 helper 단계명이 남아 mount 실패처럼 보였지만, 정확한 실패 URL은 `gpu-platform-p-9a97c3d7-b64558a20b06` namespace였다. 진단 wrapper의 최초 syntax 오류는 실행 전 거절됐으며 검사/host 효과0이다. 공식 API pinned TLS로 같은 Draft1 유지·scope **Absent/revision152**·만료 `2026-10-12T13:42:52.153424Z`·namespace 부재·`UserServingPlacementInactive`를 확인했다. API404나 scope 회수를 GPU 반환/fence/Unknown 해제로 해석하지 않는다.

이미지 공급은 이 만료한 user namespace/queue를 사용하지 않는다. 공급-only 검사는 원래 Rancher subject/CA/cluster·system/trial namespace·node UID/boot/IP·helper RO root mount·제품4 UID/spec/Ready·Secret/API·DB Pod를 유지했다. user namespace/queue 검사를 공급 범위에서 제외한 것은 **사용자 실행 승인/Ready 검사를 완화한 것이 아니다**. 이를 admission preflight로 사용하지 않는다. 만료한 Ready13 metadata·과거 placement를 재사용해 reserve/native 시작하지 않았다.

## 실제 공급·정리

기존 승인된 `10.1.92.1:18766` TLS·AMD `10.1.92.11/32`/ARM `10.1.92.13/32`·ConfigMap/Secret/전용 NetworkPolicy/import Pod를 사용했다. 원래 credential materializer/renderer·server dry-run4×2·local CAS journal·정확한 containerd import·ref/content verifier·no-hostPath/nonroot/no-token/dropALL/RO/GPU0 CPU smoke를 재사용했다. 원래 foreground TLS server2는 terminal0다. 다른 receiver/host package/daemon/RBAC/GPU/user scope/managed DB 쓰기를 추가하지 않았다.

양 노드 import Pod는 원래 UID·정확한 marker/image·terminal0·TLS bytes/SHA ACK·ref와 platform content ready를 수용했다. 실제 CPU smoke2도 원래 UID/marker/imageID/exit0를 수용했다. 이번 **임시10 UID만** current 권한/UID/RV·같은 journal cursor로 정리하고 API 부재/receipt를 확정했다. 이미지/archive/원문/키/PVC·보존 pilot을 유지했다. 삭제된 UID는 복구할 수 없고 manifest로 새 객체를 만들 수 있다. Pod/객체 종료는 GPU 반환이 아니다.

비동기 delete reply와 실제 부재는 분리해 재관찰했다. AMD premature receipt는 CleanupIncomplete로 거절됐으며, cursor 완료 뒤 남은 호출은 NothingToDelete로 효과 없이 거절됐다. ARM 이미 absence를 기록한 뒤의 추가 호출도 거절됐고, snapshot 확인 뒤 receipt를 기록했다. 후속 import 정리는 매회 authoritative journal 완료를 읽는 loop로 끝냈다. 재CREATE·임의 DELETE·Unknown SQL 해제0이다. 정리 뒤 같은 helper UID/node boot의 독립 ref/content 검사2가 다시 성공했다.

## 중앙·source·검증 수준

기존 제품4/image586·원래 Deployment/Pod/Secret/PVC/DB UID·restart0/Ready1을 유지했다. 최종 native TLS `gp_api`/verify-full·REPEATABLE READ **READ ONLY** 검사에서 allocation2/release6 source revision2·중앙 관측/실행/usage/settlement/원장0을 확인했다. native source8의 원래 host 파일 hash/current·빈 retained ACK/session도 읽었다. 이 current는 native frame/물리 allocation/fence/반환 증거가 아니다. 기존 Unknown/Credit/slot 변경·보존35DB 접촉0이다.

첫 installed CLI scope GET은 이전 로컬 token 만료로 Unauthenticated가 돼 **DB를 열기 전에** 거절됐다. 같은 issuer/key/subject의 로컬 token2만 갱신했다. 첫 refreshed reader의 결과는 기존 실패 log leaf와의 exclusive 충돌로 기록되지 않아 성공을 가정하지 않았다. 실패를 보존하고 조합된 실제 코드의 새 log leaf로 readonly 검사를 다시 실행·기록했다. raw credential 출력/커밋·클러스터 credential/권한/Secret/issuer 변경0·SQL DML0이다.

제품/TEST source1563 불변·이번 pytest 수집/실행/통과0이다. 직전 동일 소스 관련529 통과/전체596파일17,291 **수집만**의 hash를 보존하며 새 시험 통과·전수 통과로 표시하지 않는다. SQL001..062/uv.lock·원본11/frozen45/native70·서명 이력·직전 tracked 증거73·역사 private 원문/키를 보존했다. 문서 링크·OpenAPI/CRI descriptor·diff·비밀/증거 참조 검증은 연결 JSON을 따른다.

## 다음 필수 개발·시험

P1-O1/O2/O3: **이미 공급한 이 최신 후보2**를 사용한다. 현재 공식 API에는 기존 scope ID 계획을 변경/TTL 연장하는 경로가 없고 같은 ID 재계획은 Exists, 만료/Absent의 Apply도 허용하지 않는다. 임의 SQL·기존 TTL 수정·expired metadata 사용을 하지 않는다. 같은 프로젝트의 현재 group/예산/권한·회수 완료를 검토해 **기존 공식 scope plan/apply·policy·Draft/placement 경로로 유효한 검증 수명**을 준비한다. 새 프로젝트로 Unknown을 우회하지 않고 기존 raw/source/key/epoch·구 scope 이력을 보존한다.

변경될 namespace/UID/객체·권한·native source 선언·credential 목적지와 영향은 기존 승인 범위/현재 CAS에 대조한다. live publisher4×2의 actual current/UID journal을 v603 direct-parent 순서에 연결하고 준비가 끝난 뒤 한 fresh original 수명에서 actual member/paired published-live Ready/whole/GPU/독립 반환·기존 비영 정산을 수용한다. 기존 공급/standalone 수명 준비 수용 반복·닫힌 FD 재채택0이다. 실제 raw/ACK 유실·재전송·재시작/current·다중 노드 → 같은 설치 P2 공식 API/CLI/worker/자격/복구 → P3 운영/장애/backup/restore/RC·고정소스 전수 실행이며 **첫 배포판 미완료**다.
