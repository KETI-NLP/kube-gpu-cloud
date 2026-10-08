# v0.457 — 기존 pilot을 보존한 독립 신규 설치 기초 수용

## 승인과 종료 기준

기준 `261f8c6a210668e7a75e7e3956681da3c1176f8d`/schema062다.
사용자가 **기존 pilot을 보존한 독립 신규 설치 수용으로 기준 변경**을 승인했다.
v456의 대안 제안은 이번부터 승인된 경로다. 과거 문서의 “다음 작업”은 당시 이력이다.
same-install은 새로운 설치 내부에서 실제 P1 추론→전체 P2 설치/사용자 여정→P3 운영/복구/RC를 연결한다.
선택 UI/부가 기능을 추가하거나 실제 필수 GPU·비영 중앙 정산·멀티노드·복구 수용을 빼지 않는다.
기존 Unknown 복구 성공도, 기존 DB에 새 tenant/project를 추가한 Credit 우회도 아니다.
원래 적격 원문이 확보되면 기존 Unknown은 별도 정상 경로로 처리하되 새 설치의 선행조건으로 반복하지 않는다.
첫 배포판은 아직 미완료이며 검증되지 않은 완성 날짜/완료율을 제시하지 않는다.

## 대상·영향·보존

[검증 JSON](../evidence/runtime-independent-install-v0457-2026-10-08.json)의 실제 UID/원문 해시를 따른다.
동일 Rancher subject/cluster UID·workstation1/spark node UID/boot/Ready·기존 helper를 전후 재검사했다.
native cluster CA는 기존 route Secret/catalog 및 kube-root-ca와 대조한다. Rancher proxy CA와 혼동하지 않는다.
현재 Kubernetes Service/단일 ready EndpointSlice UID/IPv4/port와 Longhorn StorageClass UID를 고정했다.

새 제품 namespace `gpu-platform-pilot-release-v0457`, 시험 namespace `gpu-platform-pilot-trial-v0457`다.
시험 namespace는 default-deny·workload/GPU0이다. 제품 namespace에는 새 PostgreSQL/DB5Gi PVC와 archive1Gi PVC,
독립 DB/API/OIDC TLS·분리5역할·새 offline bootstrap 신원/tenant/Credit graph·API/worker3개/NetworkPolicy를 생성했다.
API·worker는 기존 확인된 로컬 image455/configID와 제품 소스454를 재사용하며 ImagePullPolicy Never다.
신규 namespace/ServiceAccount 생성은 있으나 Role/Binding/RBAC grant·host/GPU/kernel/native·source/daemon 변경은 없다.
이미 승인된 host 조합을 다시 묻지 않았고 이번에는 host 실행/설치 자체가0이다.

기존 제품/system namespace·DB/PVC·worker·Secret·Unknown·source/key/outbox/S1는 변경하지 않는다.
기존 선택8자원의 UID·전체 Deployment/DB/PVC spec·Secret data 해시가 같다.
기존 gp_api/native TLS의 repeatable-read/read-only 중앙 공통 집계는
2026-10-08 10:54:28→11:15:36 UTC에 같다. Unknown 예약/hold1·usage/ledger0·기존 guard409다.
이는 공통 집계/선택 spec 대조이며 전체 DB 행이나 모든 외부 파일 불변의 전역 증명이 아니다.
보존35DB는 시작/접속/migrate하지 않았다. SQL001..062/uv.lock·원본11/동결45/native62/history·v456 private14 해시를 보존했다.
제품 package bytes는 변하지 않았고 고정1,369 source 중 이번 renderer/test2만 변경됐다.

## 공식 설치 도구 보정

`scripts/release_pilot_kubernetes_bundle.py`의 기존 renderer를 재사용한다. 별도 설치 제품/실행 driver/회계기를 만들지 않는다.

- bounded canonical `--release-version`을 입력받아 release·kid·labels/selectors를 바인딩한다. 전역 상수를 수정하지 않아 병렬 렌더 간 혼입이 없다.
- 기존 default244는 역사적 label/layout 계약을 유지한다. 현재 독립 설치는 명시455를 사용한다.
- 새 bundle의 migration/check에는 runtime 전 route SA와 projected token/CA init을 준비한다.
  migration은 DB 적용 후 각 runtime role 설정까지 load하므로 catalog/scope token도 필요하다.
- one-shot Job에는 영구 refresh sidecar를 넣지 않아 terminal 성공할 수 있다. long-running API/worker refresh는 유지한다.
- Secret payload·bootstrap/Credit·DB TLS 입력·중앙 usage/release/원장/감사 코드는 변경하지 않는다. projected token은 권위/새 RBAC grant가 아니다.

## 실제 실행·실패와 복구 이력

private `/tmp/gp457.terkdhpc`의 설치 조정은 공식 렌더와 표준 kubectl만 호출한다.
current target/subject/namespace UID·can-i→server dry-run→내구 CreateIntent→create→원래 UID/readback→immutable Created다.
파일0700/0600·단일 flock·이벤트 hash chain과 세 bundle의 원문/receipt를 유지한다.
응답 유실은 원래 session/body annotation·원래 intent·exact readback으로만 복구하고 foreign/preexisting 대상은 거절한다.
Kubernetes가 명시 `VolumeMount.readOnly=false`만 생략하는 실제 차이는 해당 path의 default false로 대조했다.
readOnly=true·automount/security·다른 신원/배열/필드는 엄격 대조한다. 범용 false 생략 허용이나 권한 완화가 아니다.

최초 migration Job UID `20c5be9b-0799-48ff-a3c6-9759dc34cffc`는 원래 Pod에서 exit2다.
오류는 sanitized `ValueError: pilot migration failed`이며 해당 Job의 role load 경로에 projected token이 빠졌다.
새 DB read-only 부분 상태는 migration62/역할5였다. 실패 로그/UID/부분 상태를 먼저 보존했다.
기존 Job/Secret/PVC를 patch/delete하거나 timeout으로 재발행하지 않았다.
공식 보정을 별도 `gpu-platform-migrate-recovery1` Job에 적용해 동일 새 DB의 기존 checksum/멱등 migration과 role 검사를 완료했다.
그 뒤 DB-owner offline bootstrap→check가 각각 원래 Job/Pod에서 exit0이다. 모든5역할 schema062다.
Job TTL은 기존3600초다. 원래 terminal/log/UID 이력은 그 전에 보존했으며 live Job의 영구 보존은 주장하지 않는다.

API/worker3개는 Ready·확인된 image/configID이며 API의12 installed module SHA가 현재 package와 같다.
API CA/exact leaf/SNI·live/ready200·native DB verify-full/password·RO transaction을 확인했다.
새 중앙 workloads/groups/reservations/holds/authority sources/usage/ledger는0·Credit enabled다.
실제 installed `gpuctl`로 운영자·사용자의 OIDC `whoami`가 각각 exit0이고 bootstrap tenant/user가 일치한다.
RO root를 유지하며 컨테이너 `/dev/shm`의0600 토큰 파일만 사용하고 finally 제거했다. 토큰은 stdin이며 argv/env/archive/host/공개 문서에 쓰지 않았다.
검증 조정의 잘못된 콘솔명/RO root의 tempdir 거절도 실패 로그로 남겼다. 제품 결함/성공과 혼동하지 않는다.
scope worker는 초기 container exit1/restart1·동일 Pod 현재 Ready다. 원래 previous 로그를 별도 보존하며 순수 무실패 기동으로 보고하지 않는다.

## 시험 수준과 미완료

신규12개: 현재 release/new private identity·DB selector·Secret/bootstrap 불변·비정상 version7·legacy 불변·병렬 렌더·migration/check projected Job2다.
관련4파일 최종 **143 수집/실행/통과**, fail/error/skip0·original terminal/JUnit·새 `/tmp` PostgreSQL이다.
중간25/141/142pass·제한 socket 예비128pass/1fail/14error는 최종에 합산하지 않는다.
전체482파일 **12,908은 수집만/전체 실행0**, installed prefix pytest0다. 설치/CLI 실제 수용 수와 pytest도 합산하지 않는다.
Ruff/format2·mypy renderer1 통과다. 전체 static/전체 최종 RC 시험 성공을 주장하지 않는다.

현재는 기존 캐시 기반 offline 설치 기초/실제 인증 읽기 수용이다.
완전 신규 호스트의 외부망 차단 전체 설치·외부 managed DB/HA·backup/restore/RPO/RTO·전체 API/CLI/worker 프로그램 여정은 아니다.
시험 issuer는 제공자 선택이 아니며 제공자 독립 OIDC 계약을 유지한다.
Pod Ready/404/종료/Unknown0/fixture/ACK를 allocation/fence/물리 반환·재실행 허가로 해석하지 않는다.
프로그램 실행/actual source 양성·GPU 반환·비영 중앙 정산·claim lifecycle·멀티노드/진척/ETA/중지/drain은 이번0이다.

다음 P1-O3는 새 설치의 original/current authority와 official pre-pin·독립 source 등록/원문/ACK를 연결하고
root/member/GPU 철회·재시작·VMM/DMA·부분/전체 반환→사용자 LWS의 기존 중앙 비영 정산/claim·멀티노드를 실제 수용하는 것이다.
그 뒤 같은 새 설치의 전체 P2 사용자 여정/실패·재시작→P3 운영/복구/고정 RC·최종 전체 회귀를 마친다.
새 source를 이전 실행의 과거 증거로 사용하거나 Unknown/예산/slot을 SQL·timeout으로 해제하지 않는다.
