# 같은 설치의 독립 source8 최초 수용 — v0.583

기준 `f81fade` / schema062. [같은 v0580/Ready13/a33 설치](independent-host-acceptance-v0582.md)를 재사용했다. [검증](../evidence/independent-source-first-acceptance-v0583-2026-10-12.json)은 실제 source 등록·빈 원문 custody와 로컬 회귀를 구분한다. 제품 imagev0.579/source03df041·payload708을 바꾸거나 설치/scope/capsule을 다시 만들지 않았다. 첫 배포판은 미완료다.

## 현재 대상·승인·독립 신원

current cluster-owner·node UID/boot/helper·제품4 Deployment UID/full spec/Ready·API Pod/Secret·installed TLS CLI의 같은 Ready13 scope를 먼저 확인했다. 같은 시험 issuer/key/kid/subject와 공식 audience `gpu-platform-api`의 private1h 토큰만 갱신했고 제공자를 선택하지 않았다. 원래 승인인 system namespace·hostPID·Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW 정확한 platform-parent·bounded CPU/memory/emptyDir를 재사용했다. privileged/hostNetwork/SA token/GPU 요청은0이다.

노드별 새 allocation·launch_fence·independent_deadline·physical_release **4개씩, 총8개**의 source ID/epoch/key/token/principal을 독립 생성했다. 같은 새 설치의 기존 tenant/project·API/TLS 목적지다. 노드 안에서는 exact cluster/node/boot/device·설치 manifest·제품 namespace UID의 binding을 공유하고, 노드 사이에는 binding2개를 사용한다. device inventory와 이 binding은 선언된 범위이며 native allocation/fence 증명이 아니다. 옛 source13/4·source ID/키/epoch/history를 새 DB에 복사하거나 회전·재채택하지 않았다.

## 기존 공식 material·FIRST 경로의 실제 수용

원래 helper image를 쓰는 임시 Pod2와 label-specific NetworkPolicy2를 만들었다. Ingress를 차단하고 egress는 고정 새 API Service/Pod IP의8443만 허용했다. 최초 preflight는 기존/current prefix20/16의 전체 manifest 파일·옛 source hash371/112·원래 native keys/CNI/archive·parent/boot/pin을 확인했다.

관리자 token은 **Pod emptyDir에만** 공급했다. 기존 설치의 공식 material CLI가 새 private material leaf를 독점 생성하고 기존 중앙 register/current 권한·CAS·불변 request/key·멱등 감사 경로를 호출했다. 각8개 등록과 **같은 요청의 exact replay**가 동일 결과였다. 기존 공식 FIRST CLI는 현재 등록·중앙 session 부재·원래 parent/새 leaf pin을 확인한 뒤 빈 원문/outbox를 만들었다. source4×2의 key/token/principal이 독립이고 새 source/material 파일은28×2, 공개 CA는 노드별1개다. 새 accountant/endpoint/SQL·수동 DB DML은0이다.

원래 Pod에서 현재 loader를 재개방하고, 별도 original RO helper에서도 source8을 정리 전후 읽었다. source 등록·material·원문 선언/SQLite·현재 상태/파일 SHA 결과는 세 번 모두 같다. **retained/ACK/central session0·execution/accounting/release false**다. 이것은 FIRST 수용과 현재 등록 인증이지 실제 raw/headACK·할당·fence·반환·GPU·정산 권위가 아니다.

## 실제 실패·경쟁 경계와 정리

현재 비관리자에게 원래 registration key replay를 시켜 실제 **403×8**을 확인했다. 현재 관리자의 새 key/expected revision0는 실제 **412×8**로 거절됐다. source registration/epoch/material은 바뀌지 않았다. 원래 API의 native DB verify-full/password **REPEATABLE READ, READ ONLY**는 registration history2+6·audit2+6·completed idempotency2+6·중복0을 확인했다. 현재 권한 검사는 멱등 replay보다 먼저 수행된다.

임시 Pod를 원래 UID로 먼저 DELETE하고 실제 부재 뒤에 NetworkPolicy를 원래 UID로 정리했다. original RO helper에서 source8을 다시 읽고 기존/current 설치·keys/CNI/archive·old source SHA와 empty stage를 확인했다. source/material/outbox/공개 CA·prefix·PVC·원문은 보존했다. Pod 종료/부재를 물리 GPU 반환으로 해석하지 않는다.

최종 installed TLS CLI와 current GET은 같은 제품4 원래 Pod UID/Ready/restart0·Secret·scope Ready13/원래11UID/desired를 유지한다. native DB TLS READ ONLY는 새 allocation source2/release source6·scope1/객체11만 있고 workload/group/예약/hold/session/fact/link/계량/정산/usage/ledger0이며 원래 Failed/Done command2를 유지함을 확인했다. 기존 두 pilot 및 v0457의 Unknown hold180·CreditExposureUncertain 보호·원문/계량/usage/ledger0도 유지했다. 임의 SQL/timeout 해제·새 project 예산 우회0이다.

## 로컬 회귀·증거 보존

기존 관련6파일 `test_runtime_allocation_material`, `test_runtime_release_material`, `test_runtime_allocation_source_install`, `test_allocation_outbox_existing`, `test_release_outbox_existing`, `test_node_authority_bindings` **385 수집/실행/통과**, JUnit231.881초·failure/error/skip0·경고2·동일 source/collection-JUnit literal ID exact다. 신규TEST0이며 기존 FIRST/응답 유실/경쟁·기존 outbox 재시작/노드 binding 회귀다. 전체583파일 **16,787 수집만/전수 실행0**이다. 새 /tmp PostgreSQL은 종료했고 보존35DB 접촉0이다.

초기 조정 harness의 audience·이전 evidence 이름·제품/helper image 치환·stdin/argv 전달·독립 읽기 multiline 들여쓰기 오류는 각각 해당 원격 단계 전에 거절됐다. 올바른 기존 계약/핀/전달 방식으로 보정했으며 원래 로그를 보존했다. 실제 material/FIRST 불확실 결과의 재시도/재생성·역사 원문 backfill은 없다. 로컬 전송 JSON 부분 읽기와 audit summary 경로 오류도 원격 효과가 아니다. SQL/lock63·원본11/frozen45/native70·기존source1,539·서명 이력·직전51증거/private9,437를 보존했다.

## 다음 필수 개발·시험

**이 source8의 원래 신원/material/outbox·같은 설치/Ready13/a33를 그대로 사용한다.** 다음 P1-O1/O2/O3 연결은 prospective NRI/live node/device observer·publisher를 같은 API/TLS에 연결하고, 예약 전 original live custody를 유지한 채 실제 raw/headACK·응답 유실/재전송/재시작/current를 수용하는 것이다. 없는 과거 원문을 생성하지 않는다. 이어 지원 GPU·독립 native allocation/fence/반환·기존 중앙 비영 정산·다중 노드→같은 P2 공식 사용자/제한 자격/복구→P3 fault/backup/restore/운영/RC/최종 전수다. source 재준비/회전·host 재공급·새 설치/scope/rebuild·선택 기능·동일 승인 재질의로 대체하지 않는다.
